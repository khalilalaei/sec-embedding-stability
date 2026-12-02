"""Resolve supported earlier ranks without creating time coverage from a ticker."""
import argparse
from collections import Counter
import csv
from pathlib import Path
import re

from review_ranked_expansion_batch import prior_inventories, source_ledger
from summarize_ranked_expansion_coverage import timely_candidate
from validate_wrds_expansion_frame import MARKET, ROOT, SESSION, read, read_formations, require, write_csv


ALCOA_SOURCES = [
    'https://www.sec.gov/Archives/edgar/data/4281/000119312516470162/d216801d10k.htm',
    'https://www.sec.gov/Archives/edgar/data/4281/000119312516733851/d264965dex991.htm',
    'https://www.ice.com/publicdocs/liffe/corporate_actions/2016/CA-2016-655-Lo.pdf',
    'https://www.sec.gov/Archives/edgar/data/4281/000000428119000031/form10k_4q18.htm',
]
WORDS = {'corporation':'corp','incorporated':'inc','company':'co','limited':'ltd'}
# Exact provider labels adjudicated against the same-CIK SEC registrant and
# a single dated, exactly CUSIP-matched primary issue. No fuzzy name matching.
ALIASES = {
    '0000007431': ('ARMSTRONG WORLD INDS INC NEW','ARMSTRONG WORLD INDUSTRIES INC'),
    '0000007623': ('ARTS WAY MANUFACTURING INC','ARTS WAY MANUFACTURING CO INC'),
    '0000012659': ('BLOCK H & R INC','H&R BLOCK INC'),
    '0000018255': ('CATO CORP NEW','CATO CORP'),
    '0000019584': ('CHEMED CORP NEW','CHEMED CORP'),
    '0000019871': ('CHICAGO RIVET & MACH CO','CHICAGO RIVET & MACHINE CO'),
}
NEEDS = {
    'sec_issuer_name_corroboration_pending': 'Contemporaneous issuer name or legal continuity evidence for unmatched intervals.',
    'unresolved_cusip_on_formation_date': 'Dated same-class issue identifier or corporate-action evidence on the disputed span.',
    'eligible_history_outside_dated_primary_path': 'An earlier dated primary link with issuer and class corroboration.',
    'first_formation_pre_period_filing_unverified': 'An original prior 10-K and clock evidence or an explicitly justified later start.',
}


def name(text):
    plain = re.sub(r'\s*/[A-Z]{2}/?\s*$', '', text, flags=re.I).replace('&',' and ')
    return tuple(WORDS.get(word, word) for word in re.findall('[a-z0-9]+',plain.lower()))


def matched_labels(intervals, metadata):
    former = [(name(r['name']),r['from'][:10],r['to'][:10]) for r in metadata.get('formerNames',[])
              if r.get('from') and r.get('to')]
    latest = max((hi for _,_,hi in former),default='0000-00-00')
    return [dict(start=r['start'],end=r['end'], issuer=r['issuer'], match=(
                 (name(r['issuer'])==name(metadata['name']) and r['start']>=latest)
                 or any(name(r['issuer'])==n and lo<=r['start'] and r['end']<=hi for n,lo,hi in former)))
            for r in intervals]


def alcoa_bridge(identity, frame, links, calendar):
    permno, = {r['permno'] for r in identity['intervals']}
    prior = [r for r in links if r['lpermno']==permno and r['linkprim']=='P' and r['linktype']=='LC'
             and r['linkenddt']=='2016-10-31']
    earlier = sorted((r for r in frame if r['permno']==permno and r['issuernm']=='ALCOA INC'
                      and r['secinfoenddt'] in ('2016-10-05','2016-10-31')),
                     key=lambda r:r['secinfoenddt'])
    require(len(prior)==1 and prior[0]['candidate_cik'] in ('','\\N') and prior[0]['liid']=='01' and
            prior[0]['linkdt']<='2016-01-01' and
            [r['cusip'] for r in earlier]==['01381710','01381750'] and
            len({r['permco'] for r in earlier}|{r['permco'] for r in identity['intervals']})==1,
            'Unexpected earlier Alcoa issue evidence')
    days = [str(d) for d in calendar if any(r['secinfostartdt']<=str(d)<=r['secinfoenddt'] for r in earlier)]
    require(len(days)==10, 'Earlier Alcoa formation coverage differs')
    return days,[dict(start=max(r['secinfostartdt'],'2016-01-01'),end=r['secinfoenddt'],
                      issuer=r['issuernm'],status='corroborated_predecessor_primary_issue') for r in earlier]


def run(batches, base, output):
    batches, base, output = batches.resolve(),base.resolve(),output.resolve()
    require(output.is_relative_to(MARKET) and not output.exists(),'Use a fresh ignored output')
    receipt = read(base/'receipt.json')
    path = base/'ordered_review.csv'
    require(SESSION.digest(path)==receipt['output_sha256'][path.name],'Ordered review changed')
    with path.open(encoding='utf-8',newline='') as stream:
        rows = list(csv.DictReader(stream))
    identities = {}
    for directory,digest in receipt['batch_receipt_sha256'].items():
        p = batches/directory/'receipt.json'
        require(SESSION.digest(p)==digest,'Batch receipt changed')
        i = p.with_name('dated_identity_evidence.json')
        require(SESSION.digest(i)==read(p)['evidence_sha256'],'Dated identity evidence changed')
        identities.update(read(i))
    _,frame,links,_ = source_ledger()
    inventories,_ = prior_inventories(batches)
    calendar = read_formations(MARKET/'wrds_2026-11-19_v2/130_080_market.csv')
    decisions, overrides = {}, {}
    for row in rows:
        if int(row['rank'])>receipt['last_provisional_rank'] or row['status']!='unresolved':
            continue
        c = row['cik']
        reasons = set(row['reasons'].split(';'))
        identity = identities[c]
        directory = ROOT/row['evidence_inventory']
        parent = f'raw/{c}/CIK{c}.json'
        expected = read(directory/'manifest.json')['source_files'][parent]['sha256']
        require(SESSION.digest(directory/parent)==expected,'SEC issuer metadata changed')
        metadata = read(directory/parent)
        require(str(metadata['cik']).zfill(10)==c,'SEC issuer CIK mismatch')
        matches = matched_labels(identity['intervals'], metadata)
        decision = dict(rank=int(row['rank']),sec_metadata_sha256=expected, intervals=matches,
                        before=sorted(reasons))
        if c=='0000004281':
            days,spans = alcoa_bridge(identity,frame,links,calendar)
            prior_10ks = [d for f in inventories[c] if (d := timely_candidate(f))]
            require(prior_10ks and min(prior_10ks)<days[0], 'No usable pre-period Alcoa filing metadata')
            overrides[c] = sorted(set(identity['supported_dates']+days))
            decision.update(earlier_intervals=spans,sources=ALCOA_SOURCES)
            reasons.discard('eligible_history_outside_dated_primary_path')
            row.update(identity_supported_formation_dates=len(overrides[c]),
                       first_projected_covered_date=overrides[c][0],
                       projected_covered_formation_dates=len(overrides[c]))
        if matches and all(r['match'] for r in matches):
            reasons.discard('sec_issuer_name_corroboration_pending')
        alias = ALIASES.get(c)
        if alias and reasons=={'sec_issuer_name_corroboration_pending'}:
            intervals = identity['intervals']
            if ({r['issuer'] for r in intervals}=={alias[0]} and name(metadata['name'])==name(alias[1]) and
                    all(r['exact_cusip'] for r in intervals) and
                    len({(r['permno'],r['permco'],r['primary_issue']) for r in intervals})==1):
                reasons.clear()
                decision['accepted_exact_provider_alias'] = list(alias)
        row.update(reasons=';'.join(sorted(reasons)),status='unresolved' if reasons else 'passed_metadata_feasibility')
        decision.update(after=sorted(reasons),disposition=row['status'],
                        remaining_evidence_required=[NEEDS.get(reason,reason) for reason in sorted(reasons)])
        decisions[c] = decision
    shortlist = [r for r in rows if r['status']=='passed_metadata_feasibility'][:100]
    cutoff = int(shortlist[-1]['rank'])
    unresolved = [int(r['rank']) for r in rows if int(r['rank'])<=cutoff and r['status']=='unresolved']
    output.mkdir(parents=True)
    write_csv(output/'ordered_review.csv', rows)
    write_csv(output/'provisional_shortlist.csv', shortlist)
    SESSION.write_json(output/'interval_decisions.json', decisions)
    SESSION.write_json(output/'supported_date_overrides.json', overrides)
    receipt.update(last_provisional_rank=cutoff,provisional=bool(unresolved),earliest_unresolved_rank=min(unresolved,default=None),
        reviewed_unresolved_candidates=len(decisions),remaining_unresolved_through_cutoff=len(unresolved),
        reconciled_candidates=sum(d['disposition']=='passed_metadata_feasibility' for d in decisions.values()),
        statuses=dict(Counter(r['status'] for r in rows)),
        first_25=dict(Counter(r['status'] for r in rows[:25])),
        reason_counts=dict(Counter(reason for r in rows for reason in filter(None,r['reasons'].split(';')))),
        shortlist_exited_before_final_formation=sum(r['exits_frame_before_end']=='True' for r in shortlist),
        cohort_admitted=0,
        output_sha256={p.name:SESSION.digest(p) for p in output.iterdir()})
    SESSION.write_json(output/'receipt.json',receipt)
    print({k:receipt[k] for k in ('last_provisional_rank','earliest_unresolved_rank','reviewed_unresolved_candidates',
                                    'remaining_unresolved_through_cutoff','reconciled_candidates','statuses')})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name_ in ('batches','base','output'):
        p.add_argument('--'+name_,type=Path,required=True)
    a=p.parse_args()
    run(a.batches,a.base,a.output)
