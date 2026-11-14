"""Prepare separate hash-verified pinned BGE/Qwen caches; no inference."""
import argparse
import hashlib
from pathlib import Path
import shutil
import time

from secstab.cli import read, write, now


def file_digest(path, expected):
    digest = hashlib.sha256() if len(expected) == 64 else hashlib.sha1()
    if len(expected) != 64:
        digest.update(b'blob '+str(path.stat().st_size).encode()+b'\0')
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(8*1024*1024), b''):
            digest.update(block)
    return digest.hexdigest()


def main():
    from huggingface_hub import HfApi, hf_hub_download
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', required=True, choices=['bge', 'qwen'])
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    start = time.perf_counter()
    model = next(m for m in read('configs/models.pilot_2026-11-03.lock.json')['models'] if m['key'] == args.model)
    target = Path(args.output)
    receipt_path = target/'verification_receipt.json'
    if receipt_path.exists():
        receipt = read(receipt_path)
        if receipt['model'] != model:
            raise ValueError('Cache contract differs')
        if receipt.get('status') == 'verified':
            for row in receipt['files']:
                if file_digest(target/row['path'], row['expected']) != row['expected']:
                    raise ValueError('Previously verified cache changed')
            print('Existing verified cache valid; no downloads', flush=True)
            return
    info = HfApi().model_info(model['model_id'], revision=model['revision'], files_metadata=True)
    if info.sha != model['revision']:
        raise ValueError('Hub revision differs')
    remote = {entry.rfilename: entry for entry in info.siblings}
    # Native SentenceTransformer files only, no alternate ONNX/OpenVINO/bin weights.
    names = [name for name in remote if ('/' not in name and
             (name.endswith('.json') or name.endswith('.safetensors') or name in ('vocab.txt', 'merges.txt'))) or
             (name.split('/')[0] in ('1_Pooling', '2_Normalize') and name.endswith('.json'))]
    for required in ('modules.json', 'config.json', 'tokenizer_config.json', '1_Pooling/config.json'):
        if required not in names:
            raise ValueError('Missing required model file: '+required)
    if not any(name.endswith('.safetensors') for name in names):
        raise ValueError('No safe weights')
    target.mkdir(parents=True, exist_ok=True)
    original = Path.home()/'.cache/huggingface/hub'/('models--'+model['model_id'].replace('/', '--'))/'snapshots'/model['revision']
    receipt = dict(model=model, at=now(), status='preparing', files=[])
    for name in sorted(names):
        entry = remote[name]
        expected = entry.lfs.sha256 if entry.lfs else entry.blob_id
        destination = target/name
        source = original/name
        if destination.exists():
            if file_digest(destination, expected) != expected:
                raise ValueError('Preserve invalid preparation artifact: '+name)
            action = 'verified_preparation_reuse'
        elif source.exists() and file_digest(source, expected) == expected:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            action = 'verified_original_copy'
        else:
            print('Downloading pinned', name, flush=True)
            hf_hub_download(model['model_id'], name, revision=model['revision'], local_dir=target)
            action = 'downloaded_separately'
        if file_digest(destination, expected) != expected:
            raise ValueError('Downloaded hash differs: '+name)
        if name.endswith('.json'):
            read(destination)
        receipt['files'].append(dict(path=name, expected=expected, action=action))
        write(receipt_path, receipt)
        print(action, name, flush=True)
    receipt.update(status='verified', preparation_seconds=time.perf_counter()-start)
    write(receipt_path, receipt)


if __name__ == '__main__':
    main()
