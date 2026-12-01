"""Provisional historical Item 1A embeddings. Run from the repository root."""
import os

for variable in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[variable] = '2'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'
os.environ['HF_HUB_OFFLINE'] = '1'

import argparse
from collections import Counter
import hashlib
import importlib.metadata
import json
from pathlib import Path
import time

import numpy as np
from secstab.core import normalize, sha256, shared_chunks
from secstab.corpus_qa import read, require
from benchmark_pilot_model_power_capped import canonical_pooling, validate_coverage
from complete_pilot_document_power_capped import atomic_json, power_sample, validate_vector
from prepare_document_model_cache import file_digest


QA = Path('data/history/sampling_qa_2026-11-22_v3')
MODELS = Path('configs/models.pilot_2026-11-03.lock.json')
OUTPUT = Path('runs/provisional_history_2026-12-01_v1')
PILOT_CHUNKS = Path('runs/gpu_benchmark_2026-11-14_v1/chunks')
DIMENSIONS = {'e5': 768, 'bge': 768, 'qwen': 1024}
POOLING = {'e5': 'mean', 'bge': 'cls', 'qwen': 'lasttoken'}
JNJ_EXHIBITS = {'0000200406-15-000004', '0000200406-16-000071'}
PILOT_DOCUMENTS = {'e5': 'pilot_document_100w_2026-11-14_v1',
                   'bge': 'pilot_bge_document_100w_2026-11-14_v2',
                   'qwen': 'pilot_qwen_document_100w_2026-11-14_v1'}


def verified_inputs():
    receipt = read(QA / 'receipt.json')
    evidence = {Path(k): v for k, v in receipt['evidence_files'].items()}
    evidence.update({QA / k: v for k, v in receipt['output_hashes'].items()})
    evidence[Path(receipt['policy_path'])] = receipt['policy_sha256']
    for path, expected in evidence.items():
        require(sha256(path) == expected, f'Changed QA evidence: {path}')
    ledger = read(QA / 'candidate_ledger.json')
    excluded = [row for row in ledger if row['policy_exclusions']]
    require(len(ledger) == len({r['accession'] for r in ledger}) == 143, 'Ledger size or duplicate accession')
    require(Counter(r['ticker'] for r in excluded) == {'XOM': 12, 'JNJ': 2}, 'Exclusion counts changed')
    require({r['accession'] for r in excluded if r['ticker'] == 'JNJ'} == JNJ_EXHIBITS, 'JNJ exhibits changed')
    rows = sorted((r for r in ledger if not r['policy_exclusions']), key=lambda r: (r['filing_date'], r['accession']))
    require(Counter(r['review_label'] for r in rows) ==
            {'individually_reviewed_scoped': 6, 'automated_only': 123}, 'In-scope review counts changed')
    require(not receipt['summary']['quarantined_method_classes'], 'QA reports a quarantine')
    for row in rows:
        require(row['automated_checks'] == 'passed' and not row['errors'], 'Candidate failed automated checks')
        require(not row['text_qa_included'] and not row['financial_use_eligible'], 'Candidate scope changed')
        for key in ('candidate', 'source_map', 'source'):
            require(sha256(Path(row[f'{key}_path'])) == row[f'{key}_sha256'],
                    f"Changed {key} for {row['accession']}")
    return rows, sha256(QA / 'receipt.json')


def verified_models(specs, selected):
    paths = []
    receipts = {}
    for spec in specs:
        key = spec['key']
        kind = 'checkpoint' if key == 'e5' else 'document'
        path = Path(f'runs/verified_{key}_{kind}_cache_2026-11-14_v1')
        receipt = read(path / 'verification_receipt.json')
        require(receipt['status'] == 'verified' and receipt['model'] == spec, f'Unverified {key} revision')
        for row in receipt['files']:
            if key == selected or Path(row['path']).suffix != '.safetensors':
                require(file_digest(path / row['path'], row['expected']) == row['expected'],
                        f"Changed model file {key}/{row['path']}")
        receipts[key] = sha256(path / 'verification_receipt.json')
        paths.append(path)
    return paths, receipts


def chunks(text, specs, tokenizers, budget, cache):
    key = hashlib.sha256(json.dumps(dict(text=hashlib.sha256(text.encode()).hexdigest(),
        models=specs, budget=budget, chunker=sha256(Path('src/secstab/core.py'))),
        sort_keys=True).encode()).hexdigest()
    target = cache / (key + '.json')
    old_target = PILOT_CHUNKS / target.name

    def count(tokenizer, inputs):
        return tokenizer(inputs, add_special_tokens=True, truncation=False)['input_ids']

    def fits(part):
        return all(len(count(tok, spec['prefix'] + part)) <= min(budget, spec['max_length'])
                   for spec, tok in zip(specs, tokenizers))

    saved = read(target) if target.exists() else read(old_target) if old_target.exists() else None
    spans = saved['spans'] if saved else shared_chunks(text, fits)
    counts = {spec['key']: [len(ids) for ids in count(tok, [spec['prefix'] + text[a:b] for a, b in spans])]
              for spec, tok in zip(specs, tokenizers)}
    result = dict(key=key, spans=spans, token_counts=counts)
    validate_coverage(saved or result, text, key)
    require(all(0 < n <= min(budget, spec['max_length'])
                for spec in specs for n in counts[spec['key']]), 'Token budget exceeded')
    require(not saved or counts == saved['token_counts'], 'Cached token counts changed')
    if not target.exists():
        atomic_json(target, result)
    return result, sha256(target)


def vector_digest(array):
    return hashlib.sha256(array.tobytes()).hexdigest()


def load_checkpoint(path, expected, dimension):
    with np.load(path, allow_pickle=False) as payload:
        record = json.loads(str(payload['record'].item()))
        vectors, vector = payload['chunks'], payload['document']
    require(all(record[k] == v for k, v in expected.items()), f'Checkpoint contract differs: {path}')
    require(vectors.shape == (record['chunks'], dimension) and vectors.dtype == np.float32
            and vector.shape == (1, dimension) and vector.dtype == np.float64, f'Bad shape or dtype: {path}')
    require(vector_digest(vectors) == record['chunk_digest'] and vector_digest(vector) == record['document_digest'],
            f'Changed checkpoint arrays: {path}')
    require(np.isfinite(vectors).all() and np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5)
            and np.array_equal(vector, normalize(vectors.astype(np.float64).mean(axis=0, keepdims=True))),
            f'Invalid normalization or aggregate: {path}')
    return record, vector


def save_checkpoint(path, record, vectors):
    vector = normalize(vectors.astype(np.float64).mean(axis=0, keepdims=True))
    record.update(chunk_digest=vector_digest(vectors), document_digest=vector_digest(vector))
    temporary = path.with_suffix('.tmp')
    with temporary.open('wb') as stream:
        np.savez(stream, chunks=vectors, document=vector, record=json.dumps(record))
    load_checkpoint(temporary, record, vector.shape[1])
    temporary.replace(path)


def reusable_pilot(accession, spec, budget, plan, verification_hash):
    if accession != '0001193125-26-323660' or budget != 192:
        return None
    key = spec['key']
    folder = Path('runs') / PILOT_DOCUMENTS[key]
    manifest_path = folder / 'manifest.json'
    if not manifest_path.exists():
        return None
    manifest = read(manifest_path)
    contract = manifest['contract']
    expected = dict(model=spec, budget=192, batch_size=1, cpu_threads=2, dtype='float32',
                    chunk_cache_key=plan['key'], chunk_count=len(plan['spans']))
    if manifest['status'] != 'document_complete' or any(contract.get(k) != v for k, v in expected.items()):
        return None
    if contract.get('model_verification_sha256', contract.get('verification_sha256')) != verification_hash:
        return None
    counts = plan['token_counts'][key]
    require(len(manifest['batches']) == len(counts), 'Pilot batch count differs')
    arrays = []
    for index, (row, count) in enumerate(zip(manifest['batches'], counts)):
        require(row['index'] == index and row['tokens'] == count and row['file'] == f'batch_{index:04d}.npy',
                'Pilot batch identity differs')
        path = folder / row['file']
        validate_vector(path, row['sha256'], DIMENSIONS[key])
        arrays.append(np.load(path, allow_pickle=False))
    validate_vector(folder / 'document.npy', manifest['document_sha256'], DIMENSIONS[key])
    return np.concatenate(arrays), str(manifest_path), sha256(manifest_path)


def execute(args):
    start = time.perf_counter()
    rows, qa_hash = verified_inputs()
    if args.verify:
        print(f'Provisional input verification passed: {len(rows)} candidates, 387 input hashes; QA {qa_hash}')
        return
    power_sample()
    specs = read(MODELS)['models']
    selected = next(s for s in specs if s['key'] == args.model)
    paths, receipts = verified_models(specs, args.model)
    model_path = paths[specs.index(selected)]
    dimension = DIMENSIONS[args.model]
    pooling = canonical_pooling(read(model_path / '1_Pooling/config.json'))
    require(pooling == (dimension, (POOLING[args.model],), True), 'Pinned pooling differs')
    out = OUTPUT / f'{args.model}_{args.budget}'
    require(args.resume or not out.exists(), 'Preserve existing arm; use --resume')
    out.mkdir(parents=True, exist_ok=True)
    cache = OUTPUT / 'chunks'
    cache.mkdir(exist_ok=True)
    manifest = dict(scope='provisional historical Item 1A', qa_receipt_sha256=qa_hash, specs=specs,
                    cache_receipts=receipts, model=args.model, budget=args.budget,
                    chunker_sha256=sha256(Path('src/secstab/core.py')), runner_sha256=sha256(Path(__file__)),
                    batch_size=1, dtype='float32', cpu_threads=2, enforced_w=100,
                    packages={name: importlib.metadata.version(name) for name in
                              ('torch', 'transformers', 'sentence-transformers', 'numpy', 'tokenizers')})
    manifest_path = out / 'manifest.json'
    if manifest_path.exists():
        require(read(manifest_path) == manifest, 'Arm manifest changed')
    else:
        atomic_json(manifest_path, manifest)
    contract = sha256(manifest_path)
    from transformers import AutoTokenizer
    tokenizers = [AutoTokenizer.from_pretrained(str(path), local_files_only=True) for path in paths]
    model = None
    encoded = reused = total_chunks = 0
    for row in rows[:args.limit]:
        begin = time.perf_counter()
        accession = row['accession']
        target = out / f'{accession}.npz'
        text = Path(row['candidate_path']).read_text(encoding='utf-8')
        chunk_plan, chunk_hash = chunks(text, specs, tokenizers, args.budget, cache)
        counts = chunk_plan['token_counts'][args.model]
        expected = dict(contract=contract, accession=accession, ticker=row['ticker'],
                        candidate_sha256=row['candidate_sha256'], review_label=row['review_label'],
                        chunk_plan_sha256=chunk_hash, chunks=len(counts))
        if target.exists():
            load_checkpoint(target, expected, dimension)
            reused += 1
        else:
            pilot = reusable_pilot(accession, selected, args.budget, chunk_plan, receipts[args.model])
            if pilot is not None:
                vectors, source, source_hash = pilot
                save_checkpoint(target, dict(expected, reused_pilot_manifest=source,
                    reused_pilot_manifest_sha256=source_hash, inference_seconds=0,
                    document_seconds=time.perf_counter()-begin, peak_allocated_bytes=0,
                    peak_reserved_bytes=0), vectors)
                total_chunks += len(counts)
                reused += 1
                print(f'{args.model}/{args.budget} {encoded+reused}/{len(rows)} {accession} '
                      f'{len(counts)} verified pilot chunks reused', flush=True)
                continue
            if model is None:
                import torch
                from sentence_transformers import SentenceTransformer
                torch.set_num_threads(2)
                torch.set_num_interop_threads(2)
                torch.manual_seed(0)
                torch.backends.cuda.matmul.allow_tf32 = False
                torch.backends.cudnn.allow_tf32 = False
                require(torch.cuda.is_available(), 'CUDA unavailable')
                power_sample()
                model = SentenceTransformer(str(model_path), device='cuda', local_files_only=True,
                                            model_kwargs={'dtype': torch.float32})
                model.eval()
                require(all(p.dtype == torch.float32 for p in model.parameters()), 'Model dtype differs')
                require(canonical_pooling(model[1].get_config_dict()) == pooling, 'Runtime pooling differs')
                model.default_prompt_name = None
                model.max_seq_length = args.budget
                torch.cuda.reset_peak_memory_stats()
            before = power_sample()
            inputs = [selected['prefix'] + text[a:b] for a, b in chunk_plan['spans']]
            inference_start = time.perf_counter()
            vectors = model.encode(inputs, batch_size=1, normalize_embeddings=True, convert_to_numpy=True,
                                   prompt='', show_progress_bar=False)
            # encode sorts inputs by length internally and restores submitted order.
            torch.cuda.synchronize()
            inference_seconds = time.perf_counter() - inference_start
            after = power_sample()
            save_checkpoint(target, dict(expected, inference_seconds=inference_seconds,
                document_seconds=time.perf_counter()-begin, power_before=before, power_after=after,
                peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                peak_reserved_bytes=torch.cuda.max_memory_reserved()), vectors)
            encoded += 1
        total_chunks += len(counts)
        print(f'{args.model}/{args.budget} {encoded+reused}/{len(rows)} {accession} '
              f'{len(counts)} chunks in {time.perf_counter()-begin:.2f}s', flush=True)
    session = dict(status='complete' if encoded+reused == len(rows) else 'partial',
                   encoded=encoded, reused=reused, verified_chunks=total_chunks,
                   seconds=time.perf_counter()-start)
    with (out / 'sessions.jsonl').open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(session) + '\n')
    print(json.dumps(session), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true')
    parser.add_argument('--model', choices=DIMENSIONS)
    parser.add_argument('--budget', type=int, choices=(192, 320))
    parser.add_argument('--limit', type=int, default=129)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    if args.verify:
        execute(args)
        return
    if not args.model or not args.budget or not 1 <= args.limit <= 129:
        parser.error('Inference requires --model, --budget and a valid document limit')
    lock = Path('runs/power_capped_inference.lock')
    with lock.open('x', encoding='utf-8') as stream:
        stream.write(str(os.getpid()))
    try:
        execute(args)
    finally:
        lock.unlink()


if __name__ == '__main__':
    main()
