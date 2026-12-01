"""Compare versioned QA evidence using the original 52-sample selection."""
import argparse
from collections import Counter
import json
from pathlib import Path
from secstab.history_inventory import sha
from secstab.extraction import visible_document, heading_at


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', required=True)
    a = p.parse_args()
    output = Path(a.output)
    if output.exists():
        raise FileExistsError('Preserve prior QA receipts')
    old, new = Path('data/history/corpus_v1'), Path('data/history/corpus_v2')
    m1, m2 = [json.loads((r/'manifest.json').read_text(encoding='utf-8')) for r in (old, new)]
    packet = json.loads(Path('data/history/qa_complete_v1/qa_packet.json').read_text(encoding='utf-8'))
    sample_keys = {x['key'] for x in packet['representative_samples']}
    rows, samples, exceptions = [], [], []
    for key, v in sorted(m2['outcomes'].items()):
        s = m2['sources'][key]
        if sha(new/s['path']) != s['sha256'] or s['sha256'] != m1['sources'][key]['sha256']:
            raise ValueError('Source lineage differs: '+key)
        row = dict(key=key, ticker=v['ticker'], source_url=s['source_url'], source_sha256=s['sha256'],
                   status=v['status'], human_review='pending', admitted=False)
        if 'text' not in v:
            _, lines, fragments, _ = visible_document((new/s['path']).read_bytes())
            starts = [i for i in range(len(lines)) if heading_at(lines, i, 'A') is not None]
            boundaries = []
            for start in starts:
                end = next((i for i in range(start+1, len(lines)) if heading_at(lines, i, 'B') is not None), None)
                if end is not None:
                    boundaries.append(dict(start_line=start, end_line=end,
                        section_text=[x['text'] for x in lines[start:end]],
                        following_heading=lines[end]['text'],
                        first_fragment=next((f for f in fragments if f['end']>lines[start]['visible_start']), None)))
            row.update(reason=v['reason'], source_boundaries=boundaries)
            exceptions.append(row)
        else:
            for field in ('text','source_map'):
                if sha(new/v[field]['path']) != v[field]['sha256']:
                    raise ValueError('Artifact changed: '+key)
            t = (new/v['text']['path']).read_text(encoding='utf-8')
            mp = json.loads((new/v['source_map']['path']).read_text(encoding='utf-8'))
            if not all(t[x['output_start']:x['output_end']]==x['text'] for x in mp['retained_lines']):
                raise ValueError('Output offsets differ: '+key)
            previous = m1['outcomes'][key]
            old_text = (old/previous['text']['path']).read_text(encoding='utf-8') if 'text' in previous else ''
            row.update(words=v['words'], previous_words=previous.get('words'),
                text_changed=previous.get('text',{}).get('sha256')!=v['text']['sha256'],
                c1_before=sum(128<=ord(c)<=159 for c in old_text),
                c1_after=sum(128<=ord(c)<=159 for c in t), replacement_characters=t.count('\ufffd'),
                cleaning=mp['cleaning_counts'], boundary=mp['boundary'],
                start_heading=mp['start_heading'], following_heading=mp['following_heading'],
                last_line=mp['last_retained_line'][-220:],
                start_fragment=mp['source_fragments'][0], end_fragment=mp['source_fragments'][-1],
                source_map_path=str(new/v['source_map']['path']),
                retained_suspect_footers=[x['text'] for x in mp['retained_lines'] if
                    x['text']=='Item 1B, 2, 3, 4' or
                    (len(x['text'])<50 and 'Bank of America' in x['text'] and any(c.isdigit() for c in x['text']))])
            if key in sample_keys:
                samples.append(row.copy())
        rows.append(row)
    result = dict(scope='AI-assisted parser-visible boundary/cleanup QA; not independent human review or full semantic audit',
        v1_manifest_sha256=sha(old/'manifest.json'), v2_manifest_sha256=sha(new/'manifest.json'),
        human_reviewed=0, admitted_sections=0, samples=len(samples),
        counts=dict(Counter(x['status'] for x in rows)),
        changed_existing_texts=sum(x.get('text_changed',False) and x.get('previous_words') is not None for x in rows),
        recovered_candidates=sum(x.get('text_changed',False) and x.get('previous_words') is None for x in rows),
        c1_before=sum(x.get('c1_before',0) for x in rows), c1_after=sum(x.get('c1_after',0) for x in rows),
        remaining_exceptions=exceptions, sample_evidence=samples, corpus_comparison=rows)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=True)+'\n', encoding='utf-8')
    print(json.dumps({k:v for k,v in result.items() if k not in ('remaining_exceptions','sample_evidence','corpus_comparison')},indent=2))


if __name__ == '__main__':
    main()
