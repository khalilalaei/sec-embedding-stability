"""Hash-checked recovery overlay for expanded filing boundary exceptions."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

from collect_expanded_filing_sources import HISTORY, SESSION, read, require
from secstab.extraction import artifact_reason, render_section, visible_document
from secstab.history_headers import atomic_json


VERSION = 'item1a-expansion-boundary-review-v1'
RISK = r'risk factors(?: related to our business and operations)?'
STAFF = r'unresolved (?:sec )?staff comments'
STEM = r'item\s*1\s*\.?\s*{}\s*[.:,/\u2013\u2014-]?\s*'
ABSENT = re.compile(r'^(?:not required|not applicable)\.?$|'
                    r'not required to (?:provide|include)|'
                    r'do not have to provide the information required by this item|'
                    r'\bitem 1a\b.{0,60}\bomitted\b', re.I)

# Source-reviewed exceptions to Item 1B as exit. These anchors are exact visible lines.
ALTERNATE_EXIT = {
    '0000004187/0001628280-15-002303': (182, 242, 'Item 2.', 'Properties.'),
    '0000004447/0001564590-15-001040': (907, 929, 'Item 3. Legal Proceedings', None),
    '0000009346/0000009346-15-000006': (431, 460, 'Item 2. PROPERTIES', None),
}
AIG = '0000005272/0000005272-15-000002'


def heading_end(lines, i, item):
    stem = STEM.format(item)
    title = RISK if item == 'A' else STAFF
    if re.fullmatch(stem + title + r'[.:]?', lines[i], flags=re.I):
        return i
    if i+1 < len(lines) and re.fullmatch(stem, lines[i], flags=re.I) and re.fullmatch(
            title + r'[.:]?', lines[i+1], flags=re.I):
        return i+1
    return None


def select(lines, key):
    events = [(i, end, item) for i, value in enumerate(lines) if value.lower().startswith('item')
              for item in ('A', 'B') if (end := heading_end(lines, i, item)) is not None]
    if key in ALTERNATE_EXIT:
        start, end, following, continuation = ALTERNATE_EXIT[key]
        require(len(lines) > end+1 and lines[end] == following and
                (continuation is None or lines[end+1] == continuation) and
                heading_end(lines, start, 'A') == start and not any(
                    start < i < end and kind == 'B' for i, _, kind in events), 'Reviewed anchors changed')
        return 'next_numbered_item_without_item_1b', (start, start, end)
    if key == AIG:
        require(len(lines) > 1041 and lines[903].lower() == lines[904].lower() == 'item 1a / risk factors' and
                lines[1041].lower() == 'item 1b / unresolved staff comments' and
                (1041, 1041, 'B') in events, 'Reviewed AIG anchors changed')
        return 'slash_headings_with_repeated_running_header', (904, 904, 1041)
    spans = [(start, last, end) for (start, last, kind), (end, _, next_kind) in zip(events, events[1:])
             if (kind, next_kind) == ('A', 'B')]
    long = [span for span in spans if sum(len(line)+1 for line in lines[span[1]+1:span[2]]) >= 5000]
    if len(long) == 1:
        return 'heading_punctuation_or_layout', long[0]
    if len(long) > 1:
        return 'multiple_substantive_spans', None
    bodies = (' '.join(lines[last+1:end]) for _, last, end in spans)
    if any(len(body) < 1200 and ABSENT.search(body) for body in bodies):
        return 'explicit_item_1a_omission', None
    if not any(kind == 'A' for _, _, kind in events):
        return 'no_item_1a_heading', None
    if spans:
        return 'short_or_contents_only', None
    return 'no_verified_following_heading', None


def cleanup(key, value, counts):
    if key == AIG and value.lower() == 'item 1a / risk factors' and counts[value] > 1:
        return 'repeated_aig_risk_page_header'
    if key == '0000009346/0000009346-15-000006' and value == '- 19 -':
        return 'reviewed_dashed_page_number'
    return artifact_reason(value, counts)


def recover(raw, key):
    tape, visible, fragments, excluded = visible_document(raw)
    lines = [row['text'] for row in visible]
    pattern, span = select(lines, key)
    if span is None:
        return pattern, None
    start, heading, end = span
    bounds = dict(start_line=start, heading_end_line=heading, end_line=end,
                  candidate_characters=sum(len(line)+1 for line in lines[start:end]))
    text, mapping = render_section(tape, visible, fragments, excluded, bounds, [], version=VERSION,
                                   cleanup=lambda value, counts: cleanup(key, value, counts))
    indexes = sorted(row['line_index'] for field in ('retained_lines', 'removed_lines') for row in mapping[field])
    require(indexes == list(range(start, end)), 'Recovery span partition differs')
    require(all(text[r['output_start']:r['output_end']] == r['text'] for r in mapping['retained_lines']),
            'Recovery text offsets differ')
    if len(text) < 5000:
        return 'short_after_documented_cleanup', None
    if re.search(r'[\ufffd\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]', text):
        return 'invalid_retained_character', None
    return pattern, (text, mapping)


def run(source, output, queue=None, first=None):
    source, output = source.resolve(), output.resolve()
    require(output.is_relative_to(HISTORY) and not output.exists(), 'Use a fresh local review output')
    src_manifest = source/'manifest.json'
    raw_manifest = src_manifest.read_bytes()
    state = json.loads(raw_manifest)
    keys = None
    if first is not None:
        require(queue is not None and SESSION.digest(queue/'filings.json') == state['queue_sha256'],
                'First-batch review requires matching queue')
        keys = {r['cik']+'/'+r['accession'] for r in read(queue/'filings.json')[:first]}
    output.mkdir(parents=True)
    (output/'input_manifest.json').write_bytes(raw_manifest)
    entries = {}
    for key, item in state['items'].items():
        if ((keys is not None and key not in keys) or item.get('status') != 'candidate_flagged'
                or item.get('stage') != 'extraction'):
            continue
        original = item['source']
        path = source/original['path']
        require(SESSION.digest(path) == original['sha256'], 'Reviewed primary HTML changed')
        raw = path.read_bytes()
        if item['reason'].startswith('Expected one unambiguous long Item 1A -> Item 1B span'):
            pattern, result = recover(raw, key)
        else:
            pattern, result = 'other_original_QA_failure', None
        row = entries[key] = dict(pattern=pattern, original_reason=item['reason'], source=original,
                                 status='exception_pending_review')
        if result is None:
            continue
        text, mapping = result
        require(recover(raw, key) == (pattern, result), 'Recovery reconstruction differs')
        p = output/'candidates'/key
        p.mkdir(parents=True)
        (p/'item1a.txt').write_text(text, encoding='utf-8', newline='\n')
        atomic_json(p/'source_map.json', mapping)
        row.update(status='extracted_pending_review', boundary=mapping['boundary'],
                   text_sha256=SESSION.digest(p/'item1a.txt'), map_sha256=SESSION.digest(p/'source_map.json'))
    receipt = dict(source_manifest=source.relative_to(HISTORY).as_posix(),
                   source_manifest_sha256=sha256(raw_manifest).hexdigest(), queue_sha256=state['queue_sha256'],
                   first_queue_filings=first,
                   scope='Machine candidates only. Section exceptions require targeted source review.',
                   items=entries, patterns=dict(Counter(row['pattern'] for row in entries.values())),
                   counts=dict(Counter(row['status'] for row in entries.values())))
    atomic_json(output/'manifest.json', receipt)
    print(receipt['counts'], receipt['patterns'], flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--queue', type=Path)
    parser.add_argument('--first', type=int)
    options = parser.parse_args()
    run(options.source, options.output, options.queue, options.first)
