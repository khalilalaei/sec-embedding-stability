"""Re-extract a completed historical source batch offline into a new version."""
import argparse
import json
from pathlib import Path
import time
from secstab.history_corpus import run
from secstab.history_inventory import sha
from secstab.history_audit import safe_path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', default='data/history/corpus_v1')
    p.add_argument('--output', required=True)
    p.add_argument('--inputs', required=True)
    a = p.parse_args()
    source, output, inputs = Path(a.source).resolve(), Path(a.output), Path(a.inputs)
    if output.exists() or inputs.exists():
        raise FileExistsError('Choose new output/input versions; preserve prior evidence')
    manifest_path = source/'manifest.json'
    manifest_hash = sha(manifest_path)
    m = json.loads(manifest_path.read_text(encoding='utf-8'))
    if m['status'] != 'source_batch_finished_review_pending':
        raise ValueError('Require completed source collection')
    cache = []
    for key, s in m['sources'].items():
        if sha(safe_path(source, s['path'])) != s['sha256']:
            raise ValueError('Source changed: '+key)
        for field in ('text', 'source_map'):
            artifact = m['outcomes'][key].get(field)
            if artifact and sha(safe_path(source, artifact['path'])) != artifact['sha256']:
                raise ValueError('Previous evidence changed: '+key)
        cik, accession = key.split('/')
        cache.append(dict(cik=cik, document_id=accession, source_url=s['source_url'],
                          raw_path=s['path'], raw_sha256=s['sha256']))
    inputs.mkdir(parents=True)
    index = inputs/'source_cache.json'
    index.write_text(json.dumps(cache, indent=2)+'\n', encoding='utf-8')
    start = time.perf_counter()
    run(argparse.Namespace(output=str(output), resume=False,
        inventory='data/history/inventory_v1', headers='data/history/headers_v1',
        cache_corpus=str(index), cache_root=str(source), cache_only=True, limit=None),
        fetcher=lambda *args: (_ for _ in ()).throw(AssertionError('Network forbidden')))
    if sha(manifest_path) != manifest_hash:
        raise ValueError('Original manifest changed')
    receipt = dict(source_manifest_sha256=manifest_hash, source_manifest=str(manifest_path),
                   output_manifest_sha256=sha(output/'manifest.json'), seconds=time.perf_counter()-start,
                   sources_verified=len(cache), network_requests=0, admitted_sections=0)
    (inputs/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
