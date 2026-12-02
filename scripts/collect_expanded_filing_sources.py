"""Build a provisional formation-to-filing queue and collect matched Item 1A candidates."""
import argparse
from bisect import bisect_left
from collections import Counter, defaultdict
from copy import deepcopy
import csv
from datetime import datetime
import html
import os
from pathlib import Path
import re
from shutil import copyfile
from urllib.error import HTTPError, URLError

from review_ranked_expansion_batch import prior_inventories
from summarize_ranked_expansion_coverage import NEW_YORK, timely_candidate
from validate_wrds_expansion_frame import ROOT, SESSION, read, require, write_csv
from secstab.cli import fetch_url
from secstab.corpus_qa import inspect_primary
from secstab.extraction import extract
from secstab.history_headers import atomic_json, parse_header


HISTORY = ROOT/'data/history'


def plan(batches, shortlist, output):
    batches, shortlist, output = batches.resolve(), shortlist.resolve(), output.resolve()
    require(output.resolve().is_relative_to(HISTORY) and not output.exists(), 'Use a fresh local filing queue')
    receipt = read(shortlist/'receipt.json')
    candidates_path = shortlist/'provisional_shortlist.csv'
    require(SESSION.digest(candidates_path) == receipt['output_sha256'][candidates_path.name], 'Shortlist changed')
    with candidates_path.open(encoding='utf-8', newline='') as stream:
        candidates = list(csv.DictReader(stream))
    require(len(candidates) == 100, 'Expected the provisional first 100')
    inventories, origins = prior_inventories(batches)
    supported = {}
    for name, digest in receipt['batch_receipt_sha256'].items():
        directory = batches/name
        require(SESSION.digest(directory/'receipt.json') == digest, 'Rank receipt changed')
        rel = directory/'dated_identity_evidence.json'
        require(SESSION.digest(rel) == read(directory/'receipt.json')['evidence_sha256'], 'Identity evidence changed')
        supported.update(read(rel))
    overrides = shortlist/'supported_date_overrides.json'
    if overrides.exists():
        require(SESSION.digest(overrides)==receipt['output_sha256'][overrides.name],'Date overrides changed')
        for cik, dates in read(overrides).items():
            supported[cik]['supported_dates'] = dates
    policy = read(ROOT/'configs/corpus_qa.sampling_v1.json')
    uses, filings, exclusions = [], {}, []
    for row in candidates:
        cik = row['cik']
        require(cik not in {'0000034088','0002115436'}, 'Excluded XOM identity')
        annual = []
        for r in inventories[cik]:
            cutoff = timely_candidate(r)
            if r['accession'] in policy['excluded_accessions'] or cutoff is None:
                exclusions.append(dict(rank=row['rank'], cik=cik, accession=r['accession'],
                                       reason='policy_exclusion' if cutoff else 'missing_source_or_clock_metadata'))
                continue
            annual.append((cutoff, r['accepted_at_api'], r['accession'], r))
        annual.sort(key=lambda x:x[:3])
        labels = [r[0] for r in annual]
        for formation in supported[cik]['supported_dates']:
            i = bisect_left(labels, formation)-1
            if i < 0:
                exclusions.append(dict(rank=row['rank'], cik=cik, accession='', reason='no_prior_original:'+formation))
                continue
            record = annual[i][3]
            key = cik+'/'+record['accession']
            filings.setdefault(key, dict(record, rank=int(row['rank']), inventory=origins[cik],
                                         first_formation=formation))
            uses.append(dict(rank=int(row['rank']), cik=cik, formation=formation, accession=record['accession']))
    # The checkpoint samples one earliest-needed filing from each of the first three issuers.
    groups = defaultdict(list)
    for record in filings.values():
        groups[record['rank']].append(record)
    document_queue = [x for group in zip_longest_groups(groups) for x in group]
    output.mkdir(parents=True)
    atomic_json(output/'filings.json', document_queue)
    atomic_json(output/'exclusions.json', exclusions)
    write_csv(output/'conditional_formation_filing.csv', uses)
    summary = dict(scope='provisional source collection only; public availability unapproved',
                   issuers=len(candidates), formations=len(uses), filings_needed=len(filings),
                   pre_period=sum(r['filing_date']<'2016-01-01' for r in filings.values()), exclusions=len(exclusions),
                   shortlist_sha256=SESSION.digest(candidates_path), queue_sha256=SESSION.digest(output/'filings.json'))
    atomic_json(output/'receipt.json', summary)
    print(summary, flush=True)


def zip_longest_groups(groups):
    ordered = [groups[k] for k in sorted(groups)]
    for i in range(max(map(len, ordered))):
        yield [g[i] for g in ordered if i < len(g)]


def acquire(output, kind, record, cached, ua):
    key = record['cik']+'/'+record['accession']
    url = record['filing_header_url'] if kind == 'header' else record['source_url']
    old_root, entry = cached
    rel = f'{kind}/{key}.html'
    path = output/rel
    require(not path.exists(), 'Unreceipted source preserved: '+rel)
    if entry:
        source = old_root/(entry.get('path') or 'headers/'+key+'.html')
        require(entry.get('source_url',entry.get('url')) == url and
                SESSION.digest(source) == entry['sha256'], 'Cached source identity/hash differs')
        raw, origin = source.read_bytes(), 'verified_cache'
    else:
        raw, origin = fetch_url(url, ua), 'SEC_download'
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.part')
    temp.write_bytes(raw)
    temp.replace(path)
    return dict(path=rel, sha256=SESSION.digest(path), url=url, origin=origin)


def header_evidence(raw, record):
    proof = parse_header(raw, record)
    html_text = html.unescape(raw.decode('utf-8-sig',errors='replace'))
    docs = re.findall(r'<DOCUMENT>.*?</DOCUMENT>', html_text, re.S|re.I)
    names = [name for block in docs if re.findall(r'<TYPE>\s*([^\s<]+)',block,re.I)==['10-K']
             for name in re.findall(r'<FILENAME>\s*([^\s<]+)',block,re.I)]
    require(record['primary_document'] in names, 'Primary 10-K filename absent from matched header')
    api = datetime.fromisoformat(record['accepted_at_api'].replace('Z','+00:00'))
    require(api.tzinfo is not None, 'API acceptance timestamp has no timezone')
    proof['ny_clock_matches_api'] = api.astimezone(NEW_YORK).strftime('%Y%m%d%H%M%S') == proof['acceptance_clock_unzoned']
    require(proof['ny_clock_matches_api'], 'Acceptance-clock discrepancy under New York interpretation')
    return proof


def collect(queue, output, limit, resume, reuse=None):
    require(output.resolve().is_relative_to(HISTORY) and 1 <= limit <= 25, 'Use local storage and a limit of 1–25')
    if (output/'PAUSE').exists():
        raise SystemExit('Paused between batches; existing source and checkpoint evidence preserved')
    ua = os.getenv('SEC_USER_AGENT','')
    require('@' in ua and not any(ord(c)<32 for c in ua), 'SEC contact required')
    digest = SESSION.digest(queue/'filings.json')
    require(digest == read(queue/'receipt.json')['queue_sha256'], 'Filing queue changed')
    inventory = read(queue/'filings.json')
    m = output/'manifest.json'
    if resume:
        state = read(m)
        require(state['queue_sha256'] == digest, 'Cannot resume a different queue')
        for row in state['items'].values():
            for kind in ('header','source','text','map'):
                if kind in row:
                    require(SESSION.digest(output/row[kind]['path']) == row[kind]['sha256'], 'Saved bytes changed')
    else:
        output.mkdir(parents=True, exist_ok=False)
        state = dict(queue_sha256=digest, items={}, failures=[], scope='machine candidates only, no admissions')
        atomic_json(m,state)
    old_source = HISTORY/'corpus_v2'
    sources = read(old_source/'manifest.json')['sources']
    old_header = HISTORY/'headers_v1'
    headers = read(old_header/'manifest.json')['source_files']
    prior = read(reuse/'manifest.json')['items'] if reuse else {}
    pending = [r for r in inventory if not state['items'].get(r['cik']+'/'+r['accession'],{}).get('status')]
    for r in pending[:limit]:
        key = r['cik']+'/'+r['accession']
        item = state['items'].setdefault(key, {})
        print('Filing',r['rank'],key,flush=True)
        stage = 'header'
        try:
            if not item.get('header'):
                cache = (reuse,prior[key]['header']) if 'header' in prior.get(key,{}) else (old_header,headers.get('headers/'+key+'.html'))
                item['header'] = acquire(output,'header',r,cache,ua)
                atomic_json(m,state)
            item['acceptance'] = header_evidence((output/item['header']['path']).read_bytes(),r)
            stage = 'primary_html'
            if not item.get('source'):
                cache = (reuse,prior[key]['source']) if 'source' in prior.get(key,{}) else (old_source,sources.get(key))
                item['source'] = acquire(output,'source',r,cache,ua)
                atomic_json(m,state)
            stage = 'extraction'
            raw = (output/item['source']['path']).read_bytes()
            text, mapping = extract(raw)
            inspect_primary(raw,text,mapping)
            folder = output/'candidates'/key
            folder.mkdir(parents=True,exist_ok=False)
            (folder/'item1a.txt').write_text(text,encoding='utf-8',newline='\n')
            atomic_json(folder/'source_map.json',mapping)
            for kind,name in [('text','item1a.txt'),('map','source_map.json')]:
                p = folder/name
                item[kind] = dict(path=p.relative_to(output).as_posix(),sha256=SESSION.digest(p))
            item.update(status='extracted_pending_review',boundary=mapping['boundary'])
        except HTTPError as error:
            state['failures'].append(dict(key=key,stage=stage,http=error.code))
            if error.code not in (404,410):
                atomic_json(m,state)
                checkpoint(output, inventory, state)
                raise
            item.update(status='source_unavailable',stage=stage,reason=f'HTTP {error.code}')
        except (URLError, TimeoutError) as error:
            state['failures'].append(dict(key=key,stage=stage,error_type=type(error).__name__))
            atomic_json(m,state)
            checkpoint(output, inventory, state)
            raise
        except ValueError as error:
            item.update(status='candidate_flagged',stage=stage,reason=str(error))
        atomic_json(m,state)
    checkpoint(output, inventory, state)


def checkpoint(output, inventory, state):
    summary = dict(needed=len(inventory), headers=sum('header' in r for r in state['items'].values()),
                   downloaded=sum(r.get('source',{}).get('origin')=='SEC_download' for r in state['items'].values()),
                   reused=sum(r.get('source',{}).get('origin')=='verified_cache' for r in state['items'].values()),
                   **Counter(r['status'] for r in state['items'].values() if 'status' in r))
    summary['pending'] = len(inventory)-sum('status' in r for r in state['items'].values())
    summary['network_failures'] = len(state['failures'])
    atomic_json(output/'progress.json',summary)
    print(summary,flush=True)


def seed(queue, output, prior_queue, prior_output):
    """Carry verified terminal work into a revised queue without mutating its predecessor."""
    output = output.resolve()
    require(output.is_relative_to(HISTORY) and not output.exists(), 'Use a fresh source output')
    old_digest = SESSION.digest(prior_queue/'filings.json')
    new_digest = SESSION.digest(queue/'filings.json')
    prior = read(prior_output/'manifest.json')
    require(old_digest == prior['queue_sha256'] == read(prior_queue/'receipt.json')['queue_sha256'],
            'Prior queue or source manifest differs')
    require(new_digest == read(queue/'receipt.json')['queue_sha256'], 'Revised queue differs')
    records = read(queue/'filings.json')
    by_key = {r['cik']+'/'+r['accession']:r for r in read(prior_queue/'filings.json')}
    fields = ('primary_document','source_url','filing_header_url','filing_date','report_date','accepted_at_api')
    items = {}
    output.mkdir(parents=True)
    for record in records:
        key = record['cik']+'/'+record['accession']
        previous = prior['items'].get(key)
        if not previous or not previous.get('status'):
            continue
        require(all(record.get(f) == by_key[key].get(f) for f in fields), 'Carried filing metadata changed: '+key)
        item = deepcopy(previous)
        for kind in ('header','source','text','map'):
            if kind not in item:
                continue
            entry = item[kind]
            destination = output/entry['path']
            require(destination.resolve().is_relative_to(output), 'Carried file outside output')
            destination.parent.mkdir(parents=True, exist_ok=True)
            copyfile(prior_output/entry['path'], destination)
            require(SESSION.digest(destination) == entry['sha256'], 'Carried file hash differs: '+key)
            if kind in ('header','source'):
                entry['origin'] = 'verified_cache'
        items[key] = item
    state = dict(queue_sha256=new_digest, items=items,
                 failures=[failure for failure in prior['failures'] if failure['key'] in items],
                 scope=prior['scope'], prior_queue_sha256=old_digest,
                 prior_manifest_sha256=SESSION.digest(prior_output/'manifest.json'))
    atomic_json(output/'manifest.json', state)
    checkpoint(output, records, state)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_subparsers(dest='mode',required=True)
    p = modes.add_parser('plan')
    p.add_argument('--batches',type=Path,required=True)
    p.add_argument('--shortlist',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    c = modes.add_parser('collect')
    c.add_argument('--queue',type=Path,required=True)
    c.add_argument('--output',type=Path,required=True)
    c.add_argument('--limit',type=int,default=3)
    c.add_argument('--resume',action='store_true')
    c.add_argument('--reuse',type=Path)
    s = modes.add_parser('seed')
    for option in ('queue','output','prior-queue','prior-output'):
        s.add_argument('--'+option, type=Path, required=True)
    args = cli.parse_args()
    if args.mode=='plan':
        plan(args.batches,args.shortlist,args.output)
    elif args.mode=='collect':
        collect(args.queue,args.output,args.limit,args.resume,args.reuse)
    else:
        seed(args.queue,args.output,args.prior_queue,args.prior_output)
