"""Write a versioned AI/human QA packet without admitting extraction candidates."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', default='data/history/corpus_v1')
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    root, output = Path(args.root), Path(args.output)
    if output.exists():
        raise FileExistsError('Preserve QA evidence; choose a new output version')
    manifest_bytes = (root/'manifest.json').read_bytes()
    manifest = json.loads(manifest_bytes)
    rows, exceptions, groups = [], [], defaultdict(list)
    for key, outcome in sorted(manifest['outcomes'].items()):
        source = manifest['sources'][key]
        assert hashlib.sha256((root/source['path']).read_bytes()).hexdigest() == source['sha256'], key
        row = dict(key=key, ticker=outcome['ticker'], status=outcome['status'],
                   source_path=source['path'], source_sha256=source['sha256'],
                   source_url=source['source_url'], human_review='pending')
        if 'text' not in outcome:
            row['reason'] = outcome['reason']
            exceptions.append(row.copy())
        else:
            for field in ('text', 'source_map'):
                assert hashlib.sha256((root/outcome[field]['path']).read_bytes()).hexdigest() == outcome[field]['sha256'], key
            text = (root/outcome['text']['path']).read_text(encoding='utf-8')
            mapping = json.loads((root/outcome['source_map']['path']).read_text(encoding='utf-8'))
            assert all(text[x['output_start']:x['output_end']] == x['text'] for x in mapping['retained_lines']), key
            row.update(words=outcome['words'], text_path=outcome['text']['path'],
                       source_map_path=outcome['source_map']['path'],
                       start_context=mapping['start_context'], following_context=mapping['following_context'],
                       last_retained_line=mapping['last_retained_line'], cleaning_counts=mapping['cleaning_counts'],
                       removed_samples=mapping['removed_lines'][:8],
                       rejected_candidates=mapping['rejected_candidates'],
                       text_start=text[:1000], text_end=text[-1000:])
            groups[row['ticker']].append(row)
            if any(x['text'] == '16 Bank of America 2016' for x in mapping['retained_lines']):
                exceptions.append({**row, 'reason': 'AI-observed retained footer: 16 Bank of America 2016; inspect cleanup in a new extraction version'})
        rows.append(row)
    samples = []
    for ticker, entries in sorted(groups.items()):
        # Deterministic accession-era coverage plus shortest/longest candidate per issuer.
        selected = {0, len(entries)//2, len(entries)-1,
                    min(range(len(entries)), key=lambda i: entries[i]['words']),
                    max(range(len(entries)), key=lambda i: entries[i]['words'])}
        samples.extend(entries[i] for i in sorted(selected))
    packet = dict(scope='Machine-prepared QA queue; all human review pending; no admission',
                  manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest(),
                  status=manifest['status'], outcomes=len(rows),
                  counts=dict(Counter(x['status'] for x in rows)),
                  source_hashes_checked=len(rows), human_reviewed=0,
                  exceptions=exceptions, representative_samples=samples)
    output.mkdir(parents=True)
    (output/'qa_packet.json').write_text(json.dumps(packet, indent=2, ensure_ascii=True)+'\n', encoding='utf-8')
    (output/'candidate_ledger.json').write_text(json.dumps(rows, indent=2, ensure_ascii=True)+'\n', encoding='utf-8')
    print(json.dumps({k:v for k,v in packet.items() if k not in ('exceptions','representative_samples')}, indent=2))
    print('Exceptions:', len(exceptions), 'Samples:', len(samples))


if __name__ == '__main__':
    main()
