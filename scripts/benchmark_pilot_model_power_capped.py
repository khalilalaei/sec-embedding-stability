"""One MSFT pilot section for BGE or Qwen; offline, sequential, 100 W only."""
import os
for name in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[name] = '2'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'
os.environ['HF_HUB_OFFLINE'] = '1'

import argparse
import hashlib
import json
from pathlib import Path
import time

import numpy as np
from secstab.cli import corpus, now, read, write
from secstab.core import sha256
from complete_pilot_document_power_capped import atomic_json, power_sample, validate_vector
from prepare_document_model_cache import file_digest


DIMENSIONS = {'bge': 768, 'qwen': 1024}
POOLING = {'bge': 'cls_token', 'qwen': 'lasttoken'}


def canonical_pooling(config):
    """Compare legacy checkpoint flags with installed library's renamed schema."""
    legacy_modes = {'cls_token': 'cls', 'mean_tokens': 'mean', 'max_tokens': 'max',
                    'mean_sqrt_len_tokens': 'mean_sqrt_len_tokens',
                    'weightedmean_tokens': 'weightedmean', 'lasttoken': 'lasttoken'}
    if 'pooling_mode' in config:
        modes = config['pooling_mode']
        modes = (modes,) if isinstance(modes, str) else tuple(modes)
    else:
        modes = tuple(value for key, value in legacy_modes.items() if config.get('pooling_mode_'+key, False))
    return (config.get('embedding_dimension', config.get('word_embedding_dimension')),
            modes, config.get('include_prompt', True))


def validate_coverage(cache, text, key):
    spans = cache['spans']
    if cache['key'] != key or not spans or spans[0][0] != 0 or spans[-1][1] != len(text):
        raise ValueError('Coverage/key differs')
    if any(not (0 <= a < b <= len(text)) for a, b in spans) or any(x[1] != y[0] for x, y in zip(spans, spans[1:])):
        raise ValueError('Noncontiguous chunk coverage')


def validate_batches(out, batches, counts, dimension):
    if len(batches) > len(counts):
        raise ValueError('Too many batches')
    for index, row in enumerate(batches):
        if row['index'] != index or row['tokens'] != counts[index] or row['file'] != f'batch_{index:04d}.npy':
            raise ValueError('Batch order/count differs')
        validate_vector(out/row['file'], row['sha256'], dimension)
        if np.load(out/row['file'], allow_pickle=False).dtype != np.float32:
            raise ValueError('Chunk is not float32')
    registered = {row['file'] for row in batches}
    if {p.name for p in out.glob('batch_*.npy')} != registered:
        raise ValueError('Unregistered batch requires inspection')


def aggregate(out, batches, dimension):
    vectors = np.concatenate([np.load(out/row['file'], allow_pickle=False) for row in batches])
    if vectors.shape != (len(batches), dimension) or not np.isfinite(vectors).all():
        raise ValueError('Invalid chunk matrix')
    mean = vectors.astype(np.float64).mean(axis=0, keepdims=True)
    norm = np.linalg.norm(mean)
    if not np.isfinite(norm) or norm <= 0:
        raise ValueError('Invalid aggregate')
    return mean/norm


def file_hashes(paths):
    return {str(p): sha256(p) for root in paths for p in root.rglob('*') if p.is_file()}


def execute(args):
    start_total = time.perf_counter()
    out = Path(args.output)
    power_sample()  # Fail before model or tokenizer loading, including resume.
    models = read('configs/models.pilot_2026-11-03.lock.json')['models']
    model_spec = next(m for m in models if m['key'] == args.model)
    records, ids, texts = corpus('data/corpus_extracted_v1.json')
    if records[0]['ticker'] != 'MSFT' or ids[0] != '0001193125-26-323660':
        raise ValueError('Only the same MSFT pilot document is authorized')
    old_paths = [Path('runs/gpu_benchmark_2026-11-14_v1'), Path('runs/pilot_document_100w_2026-11-14_v1')]
    before = file_hashes(old_paths)
    original = read(old_paths[0]/'manifest.json')
    if original['models'] != models or original['pilot_corpus_sha256'] != sha256(Path('data/corpus_extracted_v1.json')):
        raise ValueError('Prior benchmark contract changed')
    if original['jobs']:
        raise ValueError('Inspect completed prior jobs before running')
    key = hashlib.sha256(json.dumps(dict(text=hashlib.sha256(texts[0].encode()).hexdigest(), models=models,
        budget=192, chunker=sha256(Path('src/secstab/core.py'))), sort_keys=True).encode()).hexdigest()
    cache_path = old_paths[0]/'chunks'/f'{key}.json'
    cache = read(cache_path)
    validate_coverage(cache, texts[0], key)
    if read(old_paths[1]/'manifest.json')['contract']['chunk_cache_key'] != key:
        raise ValueError('MSFT spans differ from E5 document run')
    model_path = Path(f'runs/verified_{args.model}_document_cache_2026-11-14_v1')
    verification = read(model_path/'verification_receipt.json')
    if verification['status'] != 'verified' or verification['model'] != model_spec:
        raise ValueError('Model not verified')
    for row in verification['files']:
        if file_digest(model_path/row['path'], row['expected']) != row['expected']:
            raise ValueError('Model file changed: '+row['path'])
    pooling = read(model_path/'1_Pooling/config.json')
    active = [k for k, v in pooling.items() if k.startswith('pooling_mode_') and v]
    if active != ['pooling_mode_'+POOLING[args.model]] or pooling['word_embedding_dimension'] != DIMENSIONS[args.model]:
        raise ValueError('Pinned pooling/dimension differs')
    if pooling.get('include_prompt', True) is not True:
        raise ValueError('Pooling excludes prefix')
    from transformers import AutoTokenizer
    tokenizer = AutoTokenizer.from_pretrained(str(model_path), local_files_only=True)
    inputs = [model_spec['prefix']+texts[0][a:b] for a, b in cache['spans']]
    counts = [len(tokenizer(text, add_special_tokens=True, truncation=False)['input_ids']) for text in inputs]
    if counts != cache['token_counts'][args.model] or max(counts) > 192:
        raise ValueError('Exact token count/truncation differs')
    dimension = DIMENSIONS[args.model]
    contract = dict(model=model_spec, document=records[0], chunk_cache_key=key, chunk_cache_sha256=sha256(cache_path),
        chunk_count=len(inputs), budget=192, dtype='float32', batch_size=1, cpu_threads=2, dimension=dimension,
        pooling=pooling, modules=read(model_path/'modules.json'), chunk_normalization='L2',
        document_aggregation='equal mean of normalized chunks in float64, then L2 normalize',
        verification_sha256=sha256(model_path/'verification_receipt.json'), script_sha256=sha256(Path(__file__)),
        helper_sha256=sha256(Path('scripts/complete_pilot_document_power_capped.py')),
        scope='one existing descriptive pilot section; no admission or financial evaluation')
    manifest_path = out/'manifest.json'
    manifest = read(manifest_path) if manifest_path.exists() else dict(contract=contract, batches=[], sessions=[], status='started')
    if manifest['contract'] != contract:
        raise ValueError('Resume contract differs')
    validate_batches(out, manifest['batches'], counts, dimension)
    if manifest['status'] == 'document_complete':
        if len(manifest['batches']) != len(inputs):
            raise ValueError('Incomplete document')
        validate_vector(out/'document.npy', manifest['document_sha256'], dimension)
        if not np.array_equal(np.load(out/'document.npy', allow_pickle=False), aggregate(out, manifest['batches'], dimension)):
            raise ValueError('Document aggregation differs')
        print('RESUME VALIDATED: all batches and aggregate; no model load or inference', flush=True)
        return
    atomic_json(manifest_path, manifest)
    write(out/'provenance.json', dict(contract=contract, prior_file_hashes=before))
    telemetry_seconds = 0.0
    saving_seconds = 0.0
    def sample(stage):
        nonlocal telemetry_seconds
        begin = time.perf_counter()
        row = power_sample()
        row['stage'] = stage
        with (out/'telemetry.jsonl').open('a', encoding='utf-8') as handle:
            handle.write(json.dumps(row)+'\n')
        telemetry_seconds += time.perf_counter()-begin
    session = dict(started_at=now(), first_batch=len(manifest['batches']))
    # An interruption after the last saved batch needs only CPU finalization.
    if len(manifest['batches']) < len(inputs):
        import torch
        from sentence_transformers import SentenceTransformer
        torch.set_num_threads(2)
        torch.set_num_interop_threads(2)
        torch.manual_seed(0)
        torch.backends.cuda.matmul.allow_tf32 = False
        torch.backends.cudnn.allow_tf32 = False
        if not torch.cuda.is_available():
            raise RuntimeError('CUDA unavailable')
        sample('before_model_load')
        begin = time.perf_counter()
        model = SentenceTransformer(str(model_path), device='cuda', local_files_only=True,
                                    model_kwargs={'dtype': torch.float32})
        model.eval()
        if any(p.dtype != torch.float32 for p in model.parameters()):
            raise ValueError('Not float32')
        if model.get_embedding_dimension() != dimension:
            raise ValueError('Runtime dimension differs')
        runtime_pooling = model[1].get_config_dict()
        if canonical_pooling(runtime_pooling) != canonical_pooling(pooling):
            raise ValueError('Runtime pooling differs')
        session['runtime_pooling'] = runtime_pooling
        model.default_prompt_name = None
        model.max_seq_length = 192
        torch.cuda.synchronize()
        session['model_load_seconds'] = time.perf_counter()-begin
        sample('before_warmup')
        begin = time.perf_counter()
        model.encode(inputs[:1], batch_size=1, normalize_embeddings=True, convert_to_numpy=True, prompt='', show_progress_bar=False)
        torch.cuda.synchronize()
        session['warmup_seconds'] = time.perf_counter()-begin
        torch.cuda.reset_peak_memory_stats()
        loop_start = time.perf_counter()
        for index in range(len(manifest['batches']), len(inputs)):
            sample(f'before_batch_{index}')
            begin = time.perf_counter()
            vector = model.encode(inputs[index:index+1], batch_size=1, normalize_embeddings=True,
                                  convert_to_numpy=True, prompt='', show_progress_bar=False)
            torch.cuda.synchronize()
            seconds = time.perf_counter()-begin
            sample(f'after_batch_{index}')
            begin = time.perf_counter()
            target = out/f'batch_{index:04d}.npy'
            with target.open('xb') as handle:
                np.save(handle, vector)
            digest = sha256(target)
            validate_vector(target, digest, dimension)
            if vector.dtype != np.float32:
                raise ValueError('Not float32 output')
            manifest['batches'].append(dict(index=index, file=target.name, sha256=digest, tokens=counts[index], inference_seconds=seconds))
            atomic_json(manifest_path, manifest)
            saving_seconds += time.perf_counter()-begin
            print('SAVED', args.model, index+1, '/', len(inputs), flush=True)
        session.update(checkpoint_loop_seconds=time.perf_counter()-loop_start,
            peak_allocated_bytes=torch.cuda.max_memory_allocated(), peak_reserved_bytes=torch.cuda.max_memory_reserved(),
            torch=torch.__version__, cuda=torch.version.cuda, device=torch.cuda.get_device_name(0))
    begin = time.perf_counter()
    validate_batches(out, manifest['batches'], counts, dimension)
    vector = aggregate(out, manifest['batches'], dimension)
    session['aggregation_and_batch_validation_seconds'] = time.perf_counter()-begin
    begin = time.perf_counter()
    target = out/'document.npy'
    if target.exists():
        if not np.array_equal(np.load(target, allow_pickle=False), vector):
            raise ValueError('Unregistered document differs')
    else:
        with target.open('xb') as handle:
            np.save(handle, vector)
    manifest['document_sha256'] = sha256(target)
    validate_vector(target, manifest['document_sha256'], dimension)
    saving_seconds += time.perf_counter()-begin
    if before != file_hashes(old_paths):
        raise ValueError('Prior outputs changed')
    session.update(completed_at=now(), telemetry_seconds=telemetry_seconds, saving_and_checkpoint_seconds=saving_seconds,
        inference_seconds=sum(row['inference_seconds'] for row in manifest['batches'][session['first_batch']:]),
        runner_seconds=time.perf_counter()-start_total)
    manifest['sessions'].append(session)
    manifest.update(status='document_complete', original_outputs_unchanged=True,
        inference_seconds=sum(row['inference_seconds'] for row in manifest['batches']),
        validation=dict(full_contiguous_coverage=True, exact_token_counts=True, no_truncation=True,
            chunk_dimensions=dimension, finite_normalized_chunks=True, normalized_document=True,
            model_parameters_float32=True, chunk_dtype='float32', document_dtype='float64'))
    atomic_json(manifest_path, manifest)
    print(json.dumps(session, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', required=True, choices=['bge', 'qwen'])
    parser.add_argument('--output', required=True)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    out = Path(args.output)
    if out.exists() and not args.resume:
        raise FileExistsError('Preserve existing output; inspect then use --resume')
    out.mkdir(parents=True, exist_ok=True)
    lock = Path('runs/power_capped_inference.lock')
    with lock.open('x', encoding='utf-8') as handle:
        handle.write(str(os.getpid()))
    try:
        execute(args)
    finally:
        lock.unlink()


if __name__ == '__main__':
    main()
