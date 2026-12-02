"""Independent streaming HTML audit of the exact exploratory pilot inputs."""
from collections import Counter
from hashlib import sha256
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
import re

from .corpus_qa import read, require, sha


METHOD = 'pilot-item1a-stream-audit-v1'
SCOPE = 'exploratory CRSP pilot only'
JPM = '0000019617-16-000902'
DEERE = '0001047469-17-007719'
BLOCKS = frozenset('p div section article header footer li ul ol tr table h1 h2 h3 h4 h5 h6 br hr'.split())
VOID = frozenset('area base br col embed hr img input link meta param source track wbr'.split())
INVISIBLE = {'head', 'script', 'style', 'hidden'}
ITEM = re.compile(r'^item\s*1\s*([ab])\b\s*[.:]?\s*(.*)$', re.I)
TITLES = {'a': {'risk factors'}, 'b': {'unresolved staff comments', 'unresolved sec staff comments'}}
FURNITURE = (
    ('standalone_page_number', r'[0-9]{1,3}'),
    ('navigation_label', r'(?:financial )?table of contents|index to financial statements'),
    ('running_part_header', r'parts? i(?: and ii)?'),
    ('running_item_header', r'item 1[a-c](?:, *(?:1[a-c]|[234]))*'),
    ('company_page_footer', r'(?:bank of america(?: (?:19|20)[0-9]{2})? [0-9]{1,3}|[0-9]{1,3} bank of america(?: (?:19|20)[0-9]{2})?)'),
    ('running_section_header', r'risk factors & unresolved staff comments'),
)


def whitespace(text):
    return ' '.join(text.split())


class Tape(HTMLParser):
    """Stream source events without lxml, a DOM or saved extractor boundaries."""

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.blocks = []
        self.pieces = []
        self.refs = []
        self.hidden = []

    def flush(self):
        text = whitespace(''.join(self.pieces))
        if text:
            self.blocks.append((text, self.refs))
        self.pieces, self.refs = [], []

    def handle_starttag(self, tag, attrs):
        tag = tag.rsplit(':', 1)[-1]
        attributes = dict(attrs)
        style = re.sub(r'\s+', '', (attributes.get('style') or '').lower())
        suppressed = tag in INVISIBLE or 'hidden' in attributes or any(
            v in style for v in ('display:none', 'visibility:hidden'))
        if self.hidden or suppressed:
            if tag not in VOID:
                self.hidden.append(tag)
        elif tag in BLOCKS:
            self.flush()

    def handle_endtag(self, tag):
        tag = tag.rsplit(':', 1)[-1]
        if self.hidden:
            if tag in self.hidden:
                while self.hidden.pop() != tag:
                    pass
        elif tag in BLOCKS:
            self.flush()
        elif tag in {'td', 'th'}:
            self.pieces.append(' ')

    def handle_data(self, data):
        if not self.hidden:
            # Source line breaks within text nodes are whitespace, as in HTML layout.
            self.pieces.append(re.sub(r'\s+', ' ', data))

    def handle_entityref(self, name):
        self.handle_data(unescape('&' + name + ';'))

    def handle_charref(self, name):
        if self.hidden:
            return
        decoded = unescape('&#' + name + ';')
        value = int(name[1:], 16) if name.lower().startswith('x') else int(name)
        if 128 <= value <= 159:
            self.refs.append((value, decoded))
        self.handle_data(decoded)


def extract_blocks(raw):
    parser = Tape()
    try:
        text = raw.decode('utf-8-sig')
    except UnicodeDecodeError:
        text = raw.decode('windows-1252')
    parser.feed(text)
    parser.close()
    parser.flush()
    return parser.blocks


def choose_span(blocks):
    # Adjacent Item 1A/1B heading events must enclose sustained prose, unlike TOC
    # links. The saved extractor's line offsets and character threshold play no part.
    headings = []
    for i, (text, _) in enumerate(blocks):
        m = ITEM.fullmatch(text)
        if not m:
            continue
        item, title = m[1].lower(), m[2].lower().rstrip('.')
        j = i
        if not title and i+1 < len(blocks):
            title, j = blocks[i+1][0].lower().rstrip('.'), i+1
        if title in TITLES[item]:
            headings.append((item, i, j))
    plausible = []
    for left, right in zip(headings, headings[1:]):
        if (left[0], right[0]) == ('a', 'b'):
            substantial = {t for t, _ in blocks[left[2]+1:right[1]] if len(t.split()) >= 20}
            if len(substantial) >= 5:
                plausible.append((left[1], left[2], right[1]))
    if len(plausible) != 1:
        raise ValueError(f'stream_boundary_ambiguous:{len(plausible)}')
    return plausible[0]


def furniture_reason(text, counts):
    for label, pattern in FURNITURE:
        if re.fullmatch(pattern, text, re.I):
            return label
    if text == 'TARGET CORPORATION' and counts[text] > 1:
        return 'repeated_company_footer'
    if re.fullmatch(r'[0-9]{4} (?:annual report|form 10-k)', text, re.I) and counts[text] > 1:
        return 'repeated_report_footer'
    if text == 'RISK FACTORS' and counts[text] > 2:
        return 'repeated_section_header'
    return None


def compare(raw, exact_text, mapping, accession):
    blocks = extract_blocks(raw)
    start, heading_end, end = choose_span(blocks)
    # Verify both body anchors and the exclusive next heading separately.
    start_heading = whitespace(' '.join(t for t, _ in blocks[start:heading_end+1]))
    primary_heading = whitespace(' '.join(r['text'] for r in mapping['retained_lines']
                                          if r['line_index'] <= mapping['boundary']['heading_end_line']))
    require(start_heading == primary_heading, 'body_start_heading_differs')
    require(blocks[end][0] == whitespace(mapping['following_heading']), 'following_item_1b_differs')
    counts = Counter(t for t, _ in blocks[start:end])
    kept, removed = [], []
    for i in range(start, end):
        text, references = blocks[i]
        reason = furniture_reason(text, counts) if i > heading_end else None
        if reason:
            removed.append((reason, text))
        else:
            kept.append((text, references))
    expected_removals = [(r['reason'], whitespace(r['text'])) for r in mapping['removed_lines']]
    require(removed == expected_removals, 'page_furniture_sequence_differs')
    require(kept[-1][0] == whitespace(mapping['last_retained_line']), 'last_disclosure_block_differs')
    independently_retained = whitespace(' '.join(t for t, _ in kept))
    expected = whitespace(exact_text)
    if independently_retained != expected:
        offset = next((i for i, (a, b) in enumerate(zip(independently_retained, expected)) if a != b),
                      min(len(independently_retained), len(expected)))
        raise ValueError(f'retained_disclosure_differs_at_character:{offset}')

    targeted = {}
    if accession == JPM:
        expected_pages = [str(i) for i in range(8, 18)]
        require(start_heading == 'Item 1A: RISK FACTORS' and
                blocks[end][0] == 'ITEM 1B: UNRESOLVED SEC STAFF COMMENTS' and
                mapping['boundary']['start_line'] == 239 and mapping['boundary']['end_line'] == 365 and
                [t for reason, t in removed if reason == 'standalone_page_number'] == expected_pages and
                [t for reason, t in removed if reason == 'running_part_header'] == ['Part I']*5 and
                len(removed) == 15, 'jpm_2016_targeted_boundary_or_removals_differ')
        targeted['jpm_2016'] = {'original_start_line': 239, 'original_end_exclusive': 365,
                                'pages': expected_pages, 'part_i_headers': 5}
    if accession == DEERE:
        expected_refs = [
            ('changes in–or uncertainty surrounding–U.S. trade policy', [(150, '–')]*2),
            ('net interest rate margin—the difference', [(151, '—')]),
            ('divestitures—such as its acquisition of Wirtgen—or', [(151, '—')]*2),
        ]
        observed = [(text, refs) for text, refs in kept if refs]
        require(len(observed) == len(expected_refs) and all(
            phrase in text and decoded == refs for (phrase, decoded), (text, refs) in zip(expected_refs, observed)),
            'deere_2017_retained_dash_conversion_differs')
        targeted['deere_2017'] = {'decimal_150_en_dashes': 2, 'decimal_151_em_dashes': 3}
    return {'stream_start': start, 'stream_item_1b': end, 'retained_sha256': sha256(expected.encode()).hexdigest(),
            'removals': dict(Counter(label for label, _ in removed)), 'targeted': targeted}


def audit(candidates, ledger, prior_qa):
    rows = []
    live = {r['accession'] for r in candidates}
    for r in ledger:
        keys = ('accession', 'ticker', 'candidate_sha256', 'source_map_sha256', 'source_sha256', 'review_label')
        row = {k: r[k] for k in keys if k in r}
        if r['accession'] not in live:
            row.update(status='policy_excluded', reasons=r['policy_exclusions'])
        else:
            try:
                evidence = compare(Path(r['source_path']).read_bytes(),
                                   Path(r['candidate_path']).read_text(encoding='utf-8'),
                                   read(r['source_map_path']), r['accession'])
                row.update(status='pilot_automated_pass', evidence=evidence)
            except ValueError as error:
                row.update(status='pilot_automated_excluded', reasons=[str(error)])
        rows.append(row)
    return dict(method=METHOD, scope=SCOPE, method_sha256=sha(__file__),
                original_qa_sha256=prior_qa, human_admission=False, availability_approved=False,
                financial_use_eligible=False, rows=rows)


def accepted(path, candidates, ledger, prior_qa):
    manifest = read(path)
    require(manifest['method'] == METHOD and manifest['scope'] == SCOPE and
            manifest['method_sha256'] == sha(__file__) and manifest['original_qa_sha256'] == prior_qa and
            all(manifest[k] is False for k in ('human_admission', 'availability_approved', 'financial_use_eligible')),
            'Invalid exploratory automated QA contract')
    indexed = {r['accession']: r for r in ledger}
    reviews = manifest['rows']
    require(len(reviews) == len(indexed) and {r['accession'] for r in reviews} == indexed.keys(),
            'Automated QA coverage differs from the saved ledger')
    by_accession = {r['accession']: r for r in candidates}
    keep = []
    for r in reviews:
        old = indexed[r['accession']]
        for k in ('ticker', 'candidate_sha256', 'source_map_sha256', 'source_sha256', 'review_label'):
            require(r.get(k) == old.get(k), 'Automated QA must preserve original text, provenance and review labels')
        live = r['accession'] in by_accession
        if r['status'] == 'pilot_automated_pass':
            require(live and 'evidence' in r, 'Excluded or unverified filing in automated QA')
            if r['accession'] in {JPM, DEERE}:
                target = 'jpm_2016' if r['accession'] == JPM else 'deere_2017'
                require(target in r['evidence']['targeted'], 'Missing targeted automated check')
            keep.append(by_accession[r['accession']])
        else:
            require(r['status'] == ('pilot_automated_excluded' if live else 'policy_excluded')
                    and r['reasons'], 'Missing automated exclusion reason')
    require(keep, 'No candidates passed automated pilot QA')
    return keep, manifest
