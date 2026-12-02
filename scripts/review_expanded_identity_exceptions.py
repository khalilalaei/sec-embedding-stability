"""Apply the public-evidence decisions for the six remaining cutoff ranks."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path

from review_ranked_expansion_batch import prior_inventories, source_ledger
from summarize_ranked_expansion_coverage import timely_candidate
from validate_wrds_expansion_frame import MARKET, ROOT, SESSION, read, read_formations, require, write_csv


SEC = 'https://www.sec.gov/Archives/edgar/data/'
DECISIONS = {
    47: ('EnerJex was the listed legal parent, renamed AgEagle after the 2018 merger and split. '
         'The same common issue continues through the dated CIZ boundary, with a blank earlier CCM CIK. '
         'The current Compustat CUSIP reflects an October 2024 split, outside the formation window.', [
             'https://www.sec.gov/files/divisions/investment/13f/13flist2016q4.pdf#page=177',
             SEC+'8504/000114420418017647/tv489371_8k.htm',
             SEC+'8504/000157570518000049/ageagle_13d.htm',
             SEC+'8504/000149315224041068/form8-k.htm',
         ]),
    61: ('Earthstone common converted one-for-one to Class A common at the May 2017 recapitalization. '
         'The separately issued Class B shares are outside the dated issue path.', [
             SEC+'10254/000135448814005244/este_sc13d.htm',
             SEC+'10254/000156459018005824/R18.htm',
         ]),
    69: ('Dated splits explain the Spherix and AIkido common CUSIPs. The 2020 and 2022 name changes '
         'continue the listed issue. CRSP spells the AIkido provider label ALKIDO.', [
             SEC+'12239/000119312515264162/d56096dsc13g.htm',
             SEC+'12239/000161577416004523/s102827_ex99-1.htm',
             SEC+'12239/000161577419007388/s118144_8k.htm',
             SEC+'12239/000121390020009236/ea120688-424b5_aikidopharma.htm',
             'https://nasdaqtrader.com/TraderNews.aspx?id=ECA2020-38',
             'https://www.nasdaqtrader.com/TraderNews.aspx?id=ECA2022-129',
         ]),
    87: ('Canadian Pacific Railway common continued as Canadian Pacific Kansas City common. '
         'The pre-period annual report for fiscal 2014 is Form 40-F. The first original 10-K '
         'was accepted February 29, 2016 and misses the first two month-ends under the existing proxy.', [
             SEC+'16875/000119312523102124/d447202d8k.htm',
             'https://www.ice.com/publicdocs/liffe/corporate_actions/2023/CA-2023-121-Lo.pdf',
             SEC+'1166893/000119312515057655/d841857d40f.htm',
             SEC+'16875/000162828016011920/cpr2015-annualreportx10k.htm',
         ]),
    101: ('Follow the legal registrant and its continuing Nasdaq common issue. Chemical was the legal '
          'survivor and retained its shares under the new TCF name. The prior legacy TCF traded on the NYSE '
          'and ceased trading at the merger. The Compustat current-CIK backlink on each pre-merger CCM '
          'link conflicts with contemporaneous registrant and common-issue evidence.', [
              SEC+'19612/000001961215000021/chfc20141231-10xk.htm',
              SEC+'19612/000001961219000187/a8-kmergerlongform.htm',
              'https://www.nasdaqtrader.com/TraderNews.aspx?id=ECA2019-151',
              SEC+'19612/000001961220000202/R10.htm',
          ]),
    108: ('The 2017 reverse split explains the earlier Frontier common CUSIP. The successor '
          'has a different PERMNO, PERMCO and primary issue, corroborated by SEC filings. The '
          'old common was cancelled at emergence. Hold successor dates without a prior '
          'original successor 10-K pending a decision on the same-issuer source gate.', [
              'https://www.ice.com/publicdocs/liffe/corporate_actions/2017/CA-2017-501-Lo.pdf',
              SEC+'20520/000114036121015250/brhc10023633_1512b.htm',
              SEC+'20520/000090571822000310/frontiercom_sc13gdec312021.htm',
              SEC+'20520/000002052022000004/R10.htm',
          ]),
}


def primary_links(links, permno):
    return {tuple(r[k] for k in ('gvkey','candidate_cik','liid','linkenddt','linkdt'))
            for r in links if r['lpermno']==permno and r['linkprim']=='P' and r['linktype']=='LC'}


def supported_spans(rank, intervals, frame, links):
    expected = {
        47: {('00848K10','01')},
        61: {(c,'01') for c in ('27032D20','27032D30')},
        69: {(c,'01') for c in ('84842R30','84842R40','84842R50','00887510','00887530')},
        87: {(c,'01') for c in ('13645T10','13646K10')},
        101: {('87227510','01'),('87230710','01')},
        108: {('35906A10','01'),('35906A30','01'),('35909D10','04')},
    }
    issues = {(row['cusip'], row['primary_issue']) for row in intervals}
    require(issues == expected[rank] and all(r['primary_link_type']=='LC' for r in intervals),
            f'Unexpected CIZ or primary issue evidence for rank {rank}')
    issue_to_permno = {c: {r['permno'] for r in intervals if r['cusip'] == c} for c, _ in issues}
    require(all(len(values) == 1 for values in issue_to_permno.values()), 'Ambiguous security for a reviewed CUSIP')
    require(len({r['permno'] for r in intervals}) == (2 if rank in {101,108} else 1),
            'Unexpected distinct securities on the reviewed path')
    if rank == 108:
        require(issue_to_permno['35906A10'] == issue_to_permno['35906A30'], 'Old Frontier issue differs')
    starts = {r['start'] for r in intervals}
    transitions = {47:{'2018-03-27'},61:{'2017-05-10'},69:{'2016-03-04','2019-05-10',
                   '2020-03-13','2022-06-07','2022-12-22'},87:{'2023-04-18'},
                   101:{'2019-08-01'},108:{'2017-07-10','2021-05-14'}}
    require(transitions[rank] <= starts, f'Unexpected corporate action dates for rank {rank}')
    if rank not in {47,101}:
        return intervals, []

    current, code = ('00848K10','29275840') if rank == 47 else ('87230710','16373110')
    permno, = issue_to_permno[current]
    end = '2018-03-26' if rank==47 else '2019-07-31'
    cik = r'\N' if rank == 47 else '0000814184'
    old_links = [(gvkey, start) for gvkey, linked_cik, issue, stop, start in primary_links(links, permno)
                 if (linked_cik, issue, stop) == (cik, '01', end) and start <= '2016-01-01']
    require(len(old_links) == 1,
            f'Unexpected predecessor CCM link for rank {rank}')
    gvkey, _ = old_links[0]
    old = [r for r in frame if r['permno']==permno and r['cusip']==code and r['secinfoenddt']<=end]
    issuer = 'ENERJEX RESOURCES INC' if rank==47 else 'CHEMICAL FINANCIAL CORP'
    require(len(old)==(2 if rank==47 else 1) and all(r['issuernm']==issuer for r in old) and
            {r['permco'] for r in old}=={r['permco'] for r in intervals if r['permno']==permno},
            f'Unexpected predecessor CIZ rows for rank {rank}')
    corrected = [dict(start=max(r['secinfostartdt'],'2016-01-01'),end=r['secinfoenddt'],
                      issuer=issuer,permno=permno,permco=r['permco'],cusip=code,
                      primary_issue='01',primary_link_type='LC',historical_gvkey=gvkey,
                      provider_candidate_cik=cik) for r in old]
    rejected = [r for r in intervals if r['permno']!=permno]
    return corrected+[r for r in intervals if r['permno']==permno],rejected


def covered_dates(days, holdings, earliest_filing=None):
    dates = [d for f in holdings if (d := timely_candidate(f)) and (earliest_filing is None or d>=earliest_filing)]
    return [d for d in days if any(f<d for f in dates)]


def scotia_accessions(header, queue):
    require(header['schema']=='expanded_header_exception_v1' and header['cik']=='0000009631' and
            header['content_status']=='ineligible_item_1a_explicitly_omitted' and
            header['queue_sha256']==SESSION.digest(queue/'filings.json') and
            header['submissions']['sha256']==SESSION.digest(ROOT/header['submissions_local_path']),
            'Bank of Nova Scotia evidence changed')
    records = {r['accession']:r['source_url'] for r in read(queue/'filings.json') if r['rank']==57}
    omissions = {header['accession']:header['primary_url']}
    omissions.update({r['accession']:r['source_url'] for r in header['similar_queue_accessions'] if r['item_1a_omitted']})
    require(len(omissions)==7 and omissions==records,'Expected exact coverage of the rank-57 filing queue')
    return omissions


def run(batches, base, queue, header, output):
    batches,base,queue,header,output = (p.resolve() for p in (batches,base,queue,header,output))
    require(output.is_relative_to(MARKET) and not output.exists(),'Use a fresh ignored output')
    receipt=read(base/'receipt.json')
    for name,digest in receipt['output_sha256'].items():
        require(SESSION.digest(base/name)==digest, 'Base identity evidence changed')
    with (base/'ordered_review.csv').open(encoding='utf-8',newline='') as stream:
        rows=list(csv.DictReader(stream))
    original=read(base/'interval_decisions.json')
    overrides=read(base/'supported_date_overrides.json')
    identities={}
    for name,digest in receipt['batch_receipt_sha256'].items():
        batch=batches/name
        require(SESSION.digest(batch/'receipt.json')==digest and
                SESSION.digest(batch/'dated_identity_evidence.json')==read(batch/'receipt.json')['evidence_sha256'],
                'Rank batch changed')
        identities.update(read(batch/'dated_identity_evidence.json'))
    _,frame,links,_=source_ledger()
    calendar=list(map(str,read_formations(MARKET/'wrds_2026-11-19_v2/130_080_market.csv')))
    inventories,_=prior_inventories(batches)
    omissions=scotia_accessions(json.loads(header.read_text(encoding='utf-8-sig')),queue)
    decisions={}
    for row in rows:
        rank,cik=int(row['rank']),row['cik']
        if rank==57:
            require(cik=='0000009631' and row['status']=='passed_metadata_feasibility','Unexpected rank 57')
            row.update(status='excluded',reasons='no_original_operating_issuer_10k_item_1a',
                       projected_covered_formation_dates=0,first_projected_covered_date='',
                       last_projected_covered_date='')
            decisions[cik]=dict(rank=rank,sources=list(omissions.values()),disposition=row['status'],
                                note='All seven queued originals are covered-bond filings explicitly omitting Item 1A.',
                                header_evidence_sha256=SESSION.digest(header))
        if rank not in DECISIONS:
            continue
        require(row['status']=='unresolved' and original[cik]['rank']==rank,'Unexpected review candidate')
        note,urls=DECISIONS[rank]
        spans,rejected=supported_spans(rank,identities[cik]['intervals'],frame,links)
        days=[d for d in calendar if any(r['start']<=d<=r['end'] for r in spans)]
        require(len(days)==int(row['eligible_security_formation_dates']),'Unexpected dated security overlap')
        if rank==108:
            prior=[d for d in days if d<'2021-05-14']
            post=[d for d in days if d>='2021-05-14']
            covered=covered_dates(prior,inventories[cik])+covered_dates(post,inventories[cik],'2021-04-30')
        else:
            covered=covered_dates(days,inventories[cik])
        gaps=sorted(set(days)-set(covered))
        require(len(gaps)=={87:2,108:9}.get(rank,0),f'Unexpected original filing coverage for rank {rank}')
        reason={87:'first_formation_original_10k_unavailable',
                108:'successor_formation_dates_without_prior_same_issuer_10k'}.get(rank,'')
        row.update(status='unresolved' if reason else 'passed_metadata_feasibility',reasons=reason,
                   identity_supported_formation_dates=len(days),projected_covered_formation_dates=len(covered),
                   first_projected_covered_date=covered[0],last_projected_covered_date=covered[-1],
                   pre_first_supported_formation_10ks=sum(d<days[0] for f in inventories[cik]
                                                        if (d := timely_candidate(f))),
                   identity_followup_source=urls[0],identity_followup_decision=note)
        if not reason:
            overrides[cik]=covered
        decisions[cik]=dict(rank=rank,before=original[cik]['after'],after=[reason] if reason else [],
                            disposition=row['status'],note=note,sources=urls,intervals=spans,
                            rejected_intervals=rejected,identity_supported_dates=days,dates_without_prior_filing=gaps)

    shortlist=[r for r in rows if r['status']=='passed_metadata_feasibility'][:100]
    require(len(shortlist)==100,'Fewer than 100 feasible metadata passes')
    cutoff=int(shortlist[-1]['rank'])
    unresolved=[int(r['rank']) for r in rows if r['status']=='unresolved' and int(r['rank'])<=cutoff]
    output.mkdir(parents=True)
    write_csv(output/'ordered_review.csv',rows)
    write_csv(output/'provisional_shortlist.csv',shortlist)
    original.update(decisions)
    SESSION.write_json(output/'interval_decisions.json',original)
    SESSION.write_json(output/'supported_date_overrides.json',overrides)
    receipt.update(provisional=bool(unresolved),last_provisional_rank=cutoff,unresolved_ranks_through_cutoff=unresolved,
        remaining_unresolved_through_cutoff=len(unresolved),earliest_unresolved_rank=min(unresolved,default=None),
        statuses=dict(Counter(r['status'] for r in rows)),
        shortlist_exited_before_final_formation=sum(r['exits_frame_before_end']=='True' for r in shortlist),
        reason_counts=dict(Counter(reason for r in rows for reason in filter(None,r['reasons'].split(';')))),
        prior_receipt_sha256=SESSION.digest(base/'receipt.json'),
        reviewed_followup_ranks=sorted(DECISIONS),
        newly_reconciled_ranks=sorted(d['rank'] for d in decisions.values() if d['disposition']=='passed_metadata_feasibility'),
        output_sha256={p.name:SESSION.digest(p) for p in sorted(output.iterdir())})
    SESSION.write_json(output/'receipt.json',receipt)
    print({k:receipt[k] for k in ('last_provisional_rank','unresolved_ranks_through_cutoff',
                                 'newly_reconciled_ranks','statuses','shortlist_exited_before_final_formation')})


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ('batches','base','queue','header','output'):
        cli.add_argument('--'+arg,type=Path,required=True)
    args=cli.parse_args()
    run(args.batches,args.base,args.queue,args.header,args.output)
