"""Complete one existing pilot document, reusing verified checkpoint batches."""
import os

# Set before importing numeric libraries; no tokenizer worker pool.
for name in ('OMP_NUM_THREADS', 'MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[name] = '2'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'
os.environ['HF_HUB_OFFLINE'] = '1'

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time
import shutil

from secstab.cli import corpus, now, read, write
from secstab.core import sha256


def power_sample():
    result = subprocess.run(['nvidia-smi', '--query-gpu=index,enforced.power.limit,power.draw,temperature.gpu,memory.used,memory.total',
                             '--format=csv,noheader,nounits'], capture_output=True, text=True, check=True)
    rows = [line.split(',') for line in result.stdout.strip().splitlines()]
    if len(rows) != 1 or len(rows[0]) != 6:
        raise RuntimeError('Require exactly one GPU with readable telemetry')
    values = list(map(float, rows[0]))
    row = dict(zip(('gpu', 'enforced_w', 'power_w', 'temperature_c', 'memory_mib', 'total_memory_mib'), values))
    row['at'] = now()
    if row['enforced_w'] != 100.0:
        raise RuntimeError('STOP: enforced GPU power limit is not 100 W: ' + result.stdout.strip())
    return row


def atomic_json(path, value):
    path = Path(path)
    temporary = path.with_suffix('.tmp')
    write(temporary, value)
    temporary.replace(path)


def validate_vector(path, digest, dimension=None):
    import numpy as np
    if sha256(path) != digest:
        raise ValueError('Checkpoint vector hash changed')
    vector = np.load(path, allow_pickle=False)
    if vector.ndim != 2 or vector.shape[0] != 1 or (dimension and vector.shape[1] != dimension):
        raise ValueError('Invalid vector dimensions')
    if not np.isfinite(vector).all() or not np.allclose(np.linalg.norm(vector, axis=1), 1, atol=1e-5):
        raise ValueError('Invalid vector values/norm')
    return vector.shape[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    out = Path(args.output)
    if out.exists() and not args.resume:
        raise FileExistsError('Preserve existing output; use --resume')
    out.mkdir(parents=True, exist_ok=True)
    # Exclusive cross-run lock; an interrupted process leaves a visible lock for inspection.
    lock = Path('runs/power_capped_inference.lock')
    with lock.open('x', encoding='utf-8') as handle:
        handle.write(str(os.getpid()))
    try:
        execute(out)
    finally:
        lock.unlink()


def execute(out):
    execution_start = time.perf_counter()
    import numpy as np
    import torch
    from transformers import AutoTokenizer
    from sentence_transformers import SentenceTransformer
    torch.set_num_threads(2)
    torch.set_num_interop_threads(2)
    torch.manual_seed(0)
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    original = Path('runs/gpu_benchmark_2026-11-14_v1')
    before = {str(p): sha256(p) for p in original.rglob('*') if p.is_file()}
    old = read(original/'manifest.json')
    models = read('configs/models.pilot_2026-11-03.lock.json')['models']
    if old['models'] != models or old['pilot_corpus_sha256'] != sha256(Path('data/corpus_extracted_v1.json')):
        raise ValueError('Interrupted run contract differs')
    records, ids, texts = corpus('data/corpus_extracted_v1.json')
    if read(original/'pilot_selection.json') != records:
        raise ValueError('Interrupted pilot selection differs')
    if old['jobs']:
        raise ValueError('Completed legacy jobs require explicit inspection before this checkpoint')
    tokenizers = [AutoTokenizer.from_pretrained(m['model_id'], revision=m['revision'], local_files_only=True) for m in models]
    caches = {}
    for budget in (192, 320):
        for index, text in enumerate(texts):
            key = hashlib.sha256(json.dumps(dict(text=hashlib.sha256(text.encode()).hexdigest(), models=models,
                budget=budget, chunker=sha256(Path('src/secstab/core.py'))), sort_keys=True).encode()).hexdigest()
            c = read(original/'chunks'/f'{key}.json')
            spans = c['spans']
            if c['key'] != key or not spans or spans[0][0] != 0 or spans[-1][1] != len(text):
                raise ValueError('Invalid cached coverage/key')
            if any(not (0 <= a < b <= len(text)) for a, b in spans) or any(a[1] != b[0] for a, b in zip(spans, spans[1:])):
                raise ValueError('Noncontiguous cached spans')
            for m, tokenizer in zip(models, tokenizers):
                counts = [len(tokenizer(m['prefix']+text[a:b], add_special_tokens=True, truncation=False)['input_ids']) for a, b in spans]
                if counts != c['token_counts'][m['key']] or max(counts) > min(budget, m['max_length']):
                    raise ValueError('Cached token counts/truncation differs')
            caches[index, budget] = c
    audit = dict(at=now(), original_file_hashes=before, validated_caches=len(caches), validated_pilot_records=len(records),
                 completed_legacy_jobs=len(old['jobs']), original_status=old['status'])
    if not (out/'prior_output_audit.json').exists():
        write(out/'prior_output_audit.json', audit)
    # Only the first existing pilot document, E5/192. Preserve every prior run.
    m = models[0]
    model_path = Path('runs/verified_e5_checkpoint_cache_2026-11-14_v1')
    verified = read(model_path/'verification_receipt.json')
    if verified.get('status') != 'verified' or verified['model'] != m:
        raise ValueError('Model cache verification incomplete')
    for row in verified['files']:
        data = (model_path/row['path']).read_bytes()
        digest = (hashlib.sha256(data).hexdigest() if len(row['expected']) == 64 else
                  hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest())
        if digest != row['expected']:
            raise ValueError('Verified model cache changed')
    c = caches[0, 192]
    inputs = [m['prefix']+texts[0][a:b] for a, b in c['spans']]
    contract = dict(model=m, budget=192, batch_size=1, cpu_threads=2, dtype='float32',
                    chunk_count=len(inputs), document_id=ids[0], chunk_cache_key=c['key'],
                    scope='one complete descriptive pilot document; no admission or financial evaluation',
                    script_sha256=sha256(Path(__file__)), model_verification_sha256=sha256(model_path/'verification_receipt.json'))
    manifest_path = out/'manifest.json'
    manifest = read(manifest_path) if manifest_path.exists() else dict(contract=contract, batches=[], status='started', started_at=now())
    if manifest['contract'] != contract:
        raise ValueError('Resume contract differs')
    seed_path = Path('runs/gpu_power_capped_100w_2026-11-14_v2')
    seed = read(seed_path/'manifest.json')
    for key in ('model', 'budget', 'batch_size', 'cpu_threads', 'dtype', 'document_id',
                'chunk_cache_key', 'model_verification_sha256'):
        if seed['contract'][key] != contract[key]:
            raise ValueError('Prior batch contract differs: '+key)
    if seed['status'] != 'engineering_checkpoint_complete' or len(seed['batches']) != 16:
        raise ValueError('Prior checkpoint incomplete')
    seed_hashes = {str(p): sha256(p) for p in seed_path.rglob('*') if p.is_file()}
    for index, row in enumerate(seed['batches']):
        if row['index'] != index or row['tokens'] != c['token_counts'][m['key']][index]:
            raise ValueError('Prior checkpoint chunk order/token count differs')
        if validate_vector(seed_path/row['file'], row['sha256'], 768) != 768:
            raise ValueError('Prior E5 dimension differs')
    if len(manifest['batches']) < len(seed['batches']):
        for row in seed['batches'][len(manifest['batches']):]:
            target = out/row['file']
            if target.exists():
                raise FileExistsError('Unregistered seed artifact: '+str(target))
            shutil.copyfile(seed_path/row['file'], target)
            manifest['batches'].append(dict(row, reused_from=str(seed_path/row['file'])))
            atomic_json(manifest_path, manifest)
    dimension = None
    for index, row in enumerate(manifest['batches']):
        if row['index'] != index:
            raise ValueError('Checkpoint order differs')
        dimension = validate_vector(out/row['file'], row['sha256'], dimension)
    if len(manifest['batches']) > len(inputs):
        raise ValueError('Too many checkpoint batches')
    if manifest['status'] == 'document_complete':
        if len(manifest['batches']) != len(inputs):
            raise ValueError('Incomplete document marked complete')
        validate_vector(out/'document.npy', manifest['document_sha256'], 768)
        expected = aggregate_vectors(out, manifest['batches'])
        if not np.array_equal(np.load(out/'document.npy', allow_pickle=False), expected):
            raise ValueError('Document aggregation differs')
        print('Validated complete document and all batches; no model load or inference repeated', flush=True)
        return
    atomic_json(manifest_path, manifest)
    def sample(stage):
        row = power_sample()
        row['stage'] = stage
        with (out/'telemetry.jsonl').open('a', encoding='utf-8') as handle:
            handle.write(json.dumps(row)+'\n')
        return row
    sample('before_model_load')
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA unavailable')
    start = time.perf_counter()
    model = SentenceTransformer(str(model_path), device='cuda',
                                local_files_only=True, model_kwargs={'torch_dtype': torch.float32})
    model.eval()
    if any(p.dtype != torch.float32 for p in model.parameters()):
        raise ValueError('Model is not float32')
    model.default_prompt_name = None
    model.max_seq_length = 192
    torch.cuda.synchronize()
    manifest['model_load_seconds'] = time.perf_counter()-start
    sample('before_warmup')
    start = time.perf_counter()
    model.encode(inputs[:1], batch_size=1, normalize_embeddings=True, convert_to_numpy=True, prompt='', show_progress_bar=False)
    torch.cuda.synchronize()
    manifest['warmup_seconds'] = time.perf_counter()-start
    torch.cuda.reset_peak_memory_stats()
    session_start = time.perf_counter()
    for index in range(len(manifest['batches']), len(inputs)):
        sample(f'before_batch_{index}')  # fail closed before every GPU encode
        start = time.perf_counter()
        vector = model.encode(inputs[index:index+1], batch_size=1, normalize_embeddings=True, convert_to_numpy=True, prompt='', show_progress_bar=False)
        torch.cuda.synchronize()
        seconds = time.perf_counter()-start
        sample(f'after_batch_{index}')
        target = out/f'batch_{index:04d}.npy'
        if target.exists():
            raise FileExistsError('Unregistered artifact needs inspection: '+str(target))
        with target.open('xb') as handle:
            np.save(handle, vector)
        digest = sha256(target)
        dimension = validate_vector(target, digest, dimension)
        row = dict(index=index, file=target.name, sha256=digest, inference_seconds=seconds,
                   tokens=c['token_counts'][m['key']][index], chunks_per_second=1/seconds)
        manifest['batches'].append(row)
        atomic_json(manifest_path, manifest)
        print('SAVED', index+1, '/', len(inputs), round(1/seconds, 2), 'power-capped chunks/sec', flush=True)
    vector = aggregate_vectors(out, manifest['batches'])
    target = out/'document.npy'
    if target.exists():
        if not np.array_equal(np.load(target, allow_pickle=False), vector):
            raise ValueError('Existing document aggregation differs')
    else:
        with target.open('xb') as handle:
            np.save(handle, vector)
    manifest['document_sha256'] = sha256(target)
    validate_vector(target, manifest['document_sha256'], 768)
    manifest.update(status='document_complete', completed_at=now(),
                    checkpoint_loop_seconds=time.perf_counter()-session_start,
                    peak_allocated_bytes=torch.cuda.max_memory_allocated(), peak_reserved_bytes=torch.cuda.max_memory_reserved(),
                    torch=torch.__version__, cuda=torch.version.cuda, device=torch.cuda.get_device_name(0))
    seconds = sum(x['inference_seconds'] for x in manifest['batches'])
    manifest['power_capped_chunks_per_second'] = len(inputs)/seconds
    manifest['inference_seconds'] = seconds
    manifest['reused_chunks'] = sum('reused_from' in row for row in manifest['batches'])
    manifest['new_inference_seconds'] = sum(row['inference_seconds'] for row in manifest['batches'] if 'reused_from' not in row)
    manifest['runner_seconds'] = time.perf_counter()-execution_start
    manifest['seed_outputs_unchanged'] = seed_hashes == {str(p): sha256(p) for p in seed_path.rglob('*') if p.is_file()}
    if not manifest['seed_outputs_unchanged']:
        raise ValueError('Prior checkpoint changed')
    manifest['original_outputs_unchanged'] = before == {str(p): sha256(p) for p in original.rglob('*') if p.is_file()}
    if not manifest['original_outputs_unchanged']:
        raise ValueError('Original outputs changed during checkpoint')
    atomic_json(manifest_path, manifest)
    print(json.dumps({k:v for k,v in manifest.items() if k not in ('batches', 'contract')}, indent=2))


def aggregate_vectors(out, batches):
    import numpy as np
    vectors = np.concatenate([np.load(out/row['file'], allow_pickle=False) for row in batches])
    if vectors.dtype != np.float32 or vectors.shape != (len(batches), 768):
        raise ValueError('Expected float32 E5 chunk matrix')
    mean = vectors.mean(axis=0, keepdims=True)
    norm = np.linalg.norm(mean)
    if not np.isfinite(norm) or norm <= 0:
        raise ValueError('Invalid aggregate norm')
    return mean/norm


if __name__ == '__main__':
    main()
