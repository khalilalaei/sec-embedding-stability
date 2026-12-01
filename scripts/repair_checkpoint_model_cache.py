"""Verify pinned E5 files against Hub metadata; preserve old cache, build new copy."""
import hashlib
import json
from pathlib import Path
import shutil

from huggingface_hub import HfApi, hf_hub_download
from secstab.cli import read, write, now


def main():
    model = read('configs/models.pilot_2026-11-03.lock.json')['models'][0]
    old = Path.home()/'.cache/huggingface/hub/models--intfloat--e5-base-v2/snapshots'/model['revision']
    target = Path('runs/verified_e5_checkpoint_cache_2026-11-14_v1')
    if target.exists():
        raise FileExistsError('Preserve prior verification')
    info = HfApi().model_info(model['model_id'], revision=model['revision'], files_metadata=True)
    if info.sha != model['revision']:
        raise ValueError('Hub revision differs')
    remote = {entry.rfilename: entry for entry in info.siblings}
    files = [p for p in old.rglob('*') if p.is_file()]
    target.mkdir(parents=True)
    receipt = dict(model=model, at=now(), files=[])
    for source in files:
        name = source.relative_to(old).as_posix()
        entry = remote[name]
        data = source.read_bytes()
        def digest(data):
            return hashlib.sha256(data).hexdigest() if entry.lfs else hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        expected = entry.lfs.sha256 if entry.lfs else entry.blob_id
        previous = digest(data)
        destination = target/name
        if previous == expected:
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            action = 'verified_copy'
        else:
            hf_hub_download(model['model_id'], name, revision=model['revision'], local_dir=target, force_download=True)
            action = 'downloaded_to_separate_cache'
        if digest(destination.read_bytes()) != expected:
            raise ValueError('Remote content integrity failure: '+name)
        if name.endswith('.json'):
            json.loads(destination.read_text(encoding='utf-8'))
        receipt['files'].append(dict(path=name, expected=expected, previous=previous, action=action))
        write(target/'verification_receipt.json', receipt)
        print(action, name, flush=True)
    receipt['status'] = 'verified'
    write(target/'verification_receipt.json', receipt)


if __name__ == '__main__':
    main()
