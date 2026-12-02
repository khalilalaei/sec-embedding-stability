"""Report provisional stability on common August snapshots from the saved index."""
import csv
from io import StringIO
from itertools import combinations
import json
from pathlib import Path
from statistics import mean

import numpy as np
from secstab.core import compare, sha256
from secstab.corpus_qa import read, require
from run_historical_embeddings import DIMENSIONS, OUTPUT, load_checkpoint, verified_inputs


INDEX = Path('data/market/sampling_preparation_2026-11-22_v2')
RESULTS = Path('results/provisional_history_2026-12-01_v1')
REPORT = Path('reports/provisional_historical_stability_2026-12-01.md')
PILOT = Path('results/pilot_2026-11-03_complete/comparison_summary.csv')
PAIRS = [*combinations((f'{m}_192' for m in DIMENSIONS), 2),
         *((f'{m}_192', f'{m}_320') for m in DIMENSIONS)]
PILOT_COMPARISONS = ('e5_vs_bge_192', 'e5_vs_qwen_192_gpu', 'bge_vs_qwen_192',
                     'e5_192_vs_320', 'bge_192_vs_320', 'qwen_192_vs_320_gpu')


def snapshots(rows, qa_hash):
    receipt = read(INDEX / 'receipt.json')
    require(receipt['audit_receipt_sha256'] == qa_hash, 'Conditional index used different QA')
    for name, digest in receipt['output_hashes'].items():
        require(sha256(INDEX / name) == digest, f'Conditional index changed: {name}')
    assignments = read(INDEX / 'conditional_monthly_assignments.json')
    by_accession = {r['accession']: r for r in rows}
    dates = sorted({r['formation_close_date'] for r in assignments if r['formation_close_date'][5:7] == '08'})
    require([d[:4] for d in dates] == [str(y) for y in range(2016, 2024)], 'Expected one August date per index year')
    result = {}
    for date in dates:
        matched = {}
        seen = set()
        for assignment in (a for a in assignments if a['formation_close_date'] == date):
            ticker = assignment['ticker']
            require(ticker not in seen, f'Duplicate issuer on {date}')
            seen.add(ticker)
            require(not assignment['availability_approved'] and not assignment['financial_use_eligible'],
                    'Conditional assignment scope changed')
            if assignment['accession'] is None:
                continue
            row = by_accession[assignment['accession']]
            require(row['ticker'] == ticker and row['candidate_sha256'] == assignment['candidate_sha256'],
                    'Conditional assignment identity or candidate hash differs')
            require(assignment['proposed_eligibility_close'] <= date, 'Future conditional filing')
            matched[ticker] = row
        result[date] = matched
    return result


def arm_records(arm, rows, qa_hash):
    folder = OUTPUT / arm
    manifest = folder / 'manifest.json'
    if not manifest.exists():
        return {}, []
    key, budget = arm.split('_')
    metadata = read(manifest)
    require(metadata['qa_receipt_sha256'] == qa_hash and metadata['model'] == key
            and metadata['budget'] == int(budget), 'Wrong arm manifest')
    digest = sha256(manifest)
    documents = {}
    receipts = []
    for row in rows:
        path = folder / f"{row['accession']}.npz"
        if path.exists():
            expected = {k: row[k] for k in ('accession', 'ticker', 'candidate_sha256', 'review_label')}
            record, vector = load_checkpoint(path, dict(expected, contract=digest), DIMENSIONS[key])
            documents[row['accession']] = vector
            receipts.append(record)
    return documents, receipts


def write_csv(path, columns, rows):
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, columns)
        writer.writeheader()
        writer.writerows(rows)


def render_figure(table):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    plt.rcParams['svg.hashsalt'] = 'provisional-history-v1'
    fig, axes = plt.subplots(2, 1, figsize=(9, 6), sharex=True, layout='constrained')
    dates = sorted({row['date'] for row in table})
    for a, b in PAIRS:
        rows = [r for r in table if r['arm_a'] == a and r['arm_b'] == b and r['status'] == 'complete']
        if not rows:
            continue
        years = [int(r['date'][:4]) for r in rows]
        style = '-' if a.split('_')[0] != b.split('_')[0] else '--'
        label = f'{a.replace("_", " ").upper()} vs {b.replace("_", " ").upper()}'
        axes[0].plot(years, [r['spearman'] for r in rows], style, marker='o', label=label)
        axes[1].plot(years, [r['retention'] for r in rows], style, marker='o')
    if axes[0].lines:
        axes[0].legend(ncol=2, fontsize=8)
    else:
        axes[0].text(.5, .5, 'No complete comparisons', ha='center', transform=axes[0].transAxes)
    rhos = [r['spearman'] for r in table if r['spearman'] is not None]
    retention = [r['retention'] for r in table if r['retention'] is not None]
    axes[0].set(ylabel='Pairwise Spearman ρ', ylim=(max(-1.02, min(rhos, default=0)-.04), 1.02))
    axes[1].set(ylabel='Top-two retention', xlabel='August snapshot year',
                ylim=(max(0, min(retention, default=0)-.07), 1.02),
                xticks=[int(date[:4]) for date in dates])
    for ax in axes:
        ax.grid(axis='y', alpha=.25)
    fig.suptitle('Provisional historical Item 1A peer stability')
    svg = StringIO()
    fig.savefig(svg, format='svg', metadata={'Date': None})
    svg_text = '\n'.join(line.rstrip() for line in svg.getvalue().splitlines()) + '\n'
    (RESULTS / 'stability.svg').write_text(svg_text, encoding='utf-8', newline='\n')
    plt.close(fig)


def write_report(table, summary, counts, selected, qa_hash):
    with PILOT.open(encoding='utf-8', newline='') as stream:
        pilot = {r['comparison_id']: r for r in csv.DictReader(stream)}
    by_pair = {(r['arm_a'], r['arm_b']): r for r in summary}
    lines = ['# Provisional historical Item 1A peer stability', '']
    complete = [r for r in table if r['status'] == 'complete']
    if complete:
        cross = [r for r in complete if r['arm_a'].split('_')[0] != r['arm_b'].split('_')[0]]
        if cross:
            rho = [r['spearman'] for r in cross if r['spearman'] is not None]
            retentions = [r['retention'] for r in cross]
            rho_range = f'**{min(rho):.3f} to {max(rho):.3f}**' if rho else 'undefined'
            lines += [f'Across the completed 192-token model comparisons, annual pairwise Spearman '
                      f'correlations had a range of {rho_range} and top-two retention '
                      f'ranged from **{min(retentions):.1%} to {max(retentions):.1%}**. '
                      'The original 12-company pilot reported 0.968–0.984 and 79.2%–87.5%, respectively.', '']
            cross_summary = [r for r in summary if r['arm_b'].endswith('_192') and r['mean_spearman'] is not None]
            if len(cross_summary) == 3:
                highest_rank = max(cross_summary, key=lambda r: r['mean_spearman'])
                if highest_rank == min(cross_summary, key=lambda r: r['mean_retention']):
                    a, b = (highest_rank[k].split('_')[0].upper() for k in ('arm_a', 'arm_b'))
                    lines += [f'{a} and {b} had the highest mean rank agreement '
                              f'({highest_rank["mean_spearman"]:.3f}) and the lowest mean top-two '
                              f'retention ({highest_rank["mean_retention"]:.1%}).', '']
        budget = [r for r in complete if r['arm_b'].endswith('_320')]
        if budget:
            least = min(budget, key=lambda r: r['retention'])
            lines += [f"The largest budget-related change was {least['arm_a'].split('_')[0].upper()} "
                      f"on {least['date']}, which retained {least['retained']} of {least['possible']} "
                      f"directed memberships. Firms with changed peer sets include "
                      f"{least['changed_firms'].replace(' ', ', ') or 'none'}.", '']
    else:
        lines += ['No annual peer comparisons are available yet. The table below shows completed processing.', '']

    lines += ['| Comparison | Years | Mean ρ (range) | Mean retention (range) | Changed firm-years | Pilot ρ | Pilot retained |',
              '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for (a, b), pilot_id in zip(PAIRS, PILOT_COMPARISONS):
        p = pilot[pilot_id]
        label = f'{a.replace("_", " ").upper()} / {b.replace("_", " ").upper()}'
        result = by_pair.get((a, b))
        reference = f'{float(p["spearman_pair_similarity"]):.3f} | {p["retained_memberships"]}/24'
        if result:
            r = result
            rho = (f'{r["mean_spearman"]:.3f} ({r["min_spearman"]:.3f}–{r["max_spearman"]:.3f})'
                   if r['mean_spearman'] is not None else 'undefined')
            lines.append(f'| {label} | {r["years"]} | {rho} | {r["mean_retention"]:.1%} '
                         f'({r["min_retention"]:.1%}–{r["max_retention"]:.1%}) | '
                         f'{r["changed_firm_years"]} | {reference} |')
        else:
            lines.append(f'| {label} | 0 | — | — | — | {reference} |')
    lines += ['', 'Means weight the August snapshots equally. Repeated issuers and pairs are dependent, '
              'so the ranges summarize observed year-to-year variation and carry no independence-based uncertainty estimates. '
              'The pilot uses a different set of filings and includes XOM. Its peer-economics findings came from '
              'previously inspected pilot windows and are outside this descriptive comparison.', '',
              '## Snapshots and processing', '',
              f'The saved conditional index provides {len(selected)} annual snapshots. Each uses the final indexed '
              'August session in that year. August is the last month present in every index year, including 2023. '
              'The analysis uses the same issuer and accession across all configurations on each date. '
              'JNJ has no candidate on the 2016 snapshot. The saved monthly index covers 2016 through August 2023, '
              'so it provides no snapshots for 2015 or 2024–2026.', '',
              'Spearman correlations use the upper triangle of the cosine-similarity matrices. Top-two retention '
              'counts common directed peer memberships divided by twice the issuer count. Exact ties use ticker order.',
              '', 'The pinned models shared the full contiguous span plan within each budget. Each model used its '
              'pinned prefix and pooling, including prefixes and special tokens in the budget. The runner averaged '
              'unit-normalized chunk vectors equally, then normalized the document vector. It ran one model per '
              'process in float32 with batch size one and two CPU threads.',
              '', '| Arm | Complete | Chunks | Pilot docs reused | Inference s | Session s | CUDA peak allocated MiB | Sampled board W |',
              '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
    for r in counts:
        board = f'{r["sampled_peak_board_w"]:.2f}' if r['sampled_peak_board_w'] is not None else '—'
        lines.append(f'| {r["arm"]} | {r["completed"]}/{r["expected"]} | {r["chunks"]} | '
                     f'{r["pilot_reused"]} | {r["inference_seconds"]:.2f} | {r["arm_session_seconds"]:.2f} | '
                     f'{r["peak_allocated_mib"]:.2f} | {board} |')
    lines += ['', f'Completed {len(complete)} of {len(table)} planned annual comparisons. '
              'The annual table identifies incomplete arms when applicable. Session time includes recorded launcher '
              'work inside each inference child, including input checks, model loading, tokenization, checkpoint writes '
              'and verification. Inference time counts newly encoded chunks. CUDA peak is allocator telemetry. '
              'The runner required an enforced 100 W limit at startup and before and after each newly encoded filing. '
              'Board power is the largest recorded sample around a filing and can differ from the enforced limit.', '',
              f'QA receipt SHA-256 `{qa_hash}`. The cohort contains 129 provisional candidates '
              '(six scoped human reviews and 123 automated-only), with XOM and both unresolved JNJ exhibits excluded. '
              'Timing remains conditional, text qualification and financial eligibility remain pending, and this analysis '
              'reads only the saved conditional index and candidate vectors for peer comparisons. Model training cutoffs are unknown.',
              '', '[Annual table](../results/provisional_history_2026-12-01_v1/annual_stability.csv) · '
              '[Peer changes](../results/provisional_history_2026-12-01_v1/peer_changes.csv) · '
              '[Matched accessions](../results/provisional_history_2026-12-01_v1/snapshots.csv) · '
              '[Figure](../results/provisional_history_2026-12-01_v1/stability.svg) · '
              '[Original pilot](pilot_peer_economics_results.md)', '',
              'From the repo root, run the following in PowerShell to verify and continue an existing run. '
              'For a fresh run, omit the resume flag.', '', '```powershell',
              '.\\.venv-gpu\\Scripts\\python.exe scripts/run_historical_stability_batch.py --resume',
              '```', '']
    REPORT.write_text('\n'.join(lines), encoding='utf-8')


def main():
    rows, qa_hash = verified_inputs()
    selected = snapshots(rows, qa_hash)
    arms = {}
    counts = []
    shared_plans = {}
    for arm in dict.fromkeys(a for pair in PAIRS for a in pair):
        arms[arm], records = arm_records(arm, rows, qa_hash)
        budget = arm.split('_')[1]
        for record in records:
            key = (budget, record['accession'])
            digest = record['chunk_plan_sha256']
            require(shared_plans.setdefault(key, digest) == digest,
                    f"Shared spans differ for {record['accession']} at {budget} tokens")
        sessions_path = OUTPUT / arm / 'sessions.jsonl'
        sessions = [json.loads(line) for line in sessions_path.read_text().splitlines()] if sessions_path.exists() else []
        samples = [record[name] for record in records for name in ('power_before', 'power_after') if name in record]
        require(all(sample['enforced_w'] == 100 for sample in samples), f'Wrong GPU power cap in {arm}')
        peak_board = max((sample['power_w'] for sample in samples), default=None)
        counts.append(dict(arm=arm, completed=len(records), expected=len(rows),
                           chunks=sum(r['chunks'] for r in records),
                           pilot_reused=sum('reused_pilot_manifest' in r for r in records),
                           inference_seconds=round(sum(r['inference_seconds'] for r in records), 2),
                           arm_session_seconds=round(sum(r['seconds'] for r in sessions), 2),
                           peak_allocated_mib=round(max((r['peak_allocated_bytes'] for r in records),
                                                        default=0) / 2**20, 2),
                           sampled_peak_board_w=peak_board))
    table, changes, summary, selection = [], [], [], []
    for date, issuers in selected.items():
        selection.extend(dict(date=date, ticker=ticker, accession=issuers[ticker]['accession'])
                         for ticker in sorted(issuers))
    for a, b in PAIRS:
        pair_rows = []
        for date, issuers in selected.items():
            tickers = sorted(issuers)
            ids = [issuers[t]['accession'] for t in tickers]
            status = 'complete'
            missing = [arm for arm in (a, b) if len(arms[arm]) != len(rows) or not set(ids) <= arms[arm].keys()]
            result = dict(arm_a=a, arm_b=b, date=date, firms=len(ids), pairs=len(ids)*(len(ids)-1)//2,
                          status='incomplete: ' + ', '.join(missing) if missing else status,
                          spearman=None, retained=None, possible=2*len(ids), retention=None, changed_firms='')
            if not missing:
                xa, xb = (np.concatenate([arms[arm][accession] for accession in ids]) for arm in (a, b))
                comparison = compare(xa @ xa.T, xb @ xb.T, tickers, 2)
                changed = [r for r in comparison['companies'] if r['overlap'] < 1]
                retained = sum(round(2*r['overlap']) for r in comparison['companies'])
                rho = comparison['spearman_pair_similarity']
                result.update(spearman=round(rho, 6) if rho is not None else None,
                              retained=retained, retention=round(retained/(2*len(ids)), 6),
                              changed_firms=' '.join(r['document_id'] for r in changed))
                changes.extend(dict(arm_a=a, arm_b=b, date=date, ticker=r['document_id'],
                                    peers_a=' '.join(r['peers_a']), peers_b=' '.join(r['peers_b'])) for r in changed)
            table.append(result)
            pair_rows.append(result)
        complete = [r for r in pair_rows if r['status'] == 'complete']
        if complete:
            rho = [r['spearman'] for r in complete if r['spearman'] is not None]
            fractions = [r['retention'] for r in complete]
            summary.append(dict(arm_a=a, arm_b=b, years=len(complete),
                mean_spearman=round(mean(rho), 6) if rho else None,
                min_spearman=min(rho, default=None), max_spearman=max(rho, default=None),
                mean_retention=round(mean(fractions), 6), min_retention=min(fractions),
                max_retention=max(fractions), changed_firm_years=sum(len(r['changed_firms'].split()) for r in complete)))
    RESULTS.mkdir(parents=True, exist_ok=True)
    write_csv(RESULTS / 'annual_stability.csv', list(table[0]), table)
    write_csv(RESULTS / 'snapshots.csv', ['date', 'ticker', 'accession'], selection)
    write_csv(RESULTS / 'peer_changes.csv', ['arm_a', 'arm_b', 'date', 'ticker', 'peers_a', 'peers_b'], changes)
    write_csv(RESULTS / 'run_counts.csv', list(counts[0]), counts)
    write_csv(RESULTS / 'across_years.csv', ['arm_a', 'arm_b', 'years', 'mean_spearman', 'min_spearman',
              'max_spearman', 'mean_retention', 'min_retention', 'max_retention', 'changed_firm_years'], summary)
    render_figure(table)
    write_report(table, summary, counts, selected, qa_hash)
    print(f'{sum(r["status"] == "complete" for r in table)}/{len(table)} annual comparisons written', flush=True)


if __name__ == '__main__':
    main()
