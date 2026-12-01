"""Compute descriptive peer economics on the audited 12-company pilot."""
import argparse
from hashlib import sha256
import json
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata, spearmanr

from secstab.financial import align_returns, split_window

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = "results/pilot_2026-11-03_complete/verified_evidence.json"
UNIVERSE = "configs/universe.json"
MARKET_AUDIT = "results/market_audit_2026-11-14/audit_receipt.json"
WINDOWS = "results/risk_accuracy_2026-11-14/windows.json"
AVAILABILITY = "results/risk_accuracy_2026-11-14/assumed_eligibility.json"
DESIGN = "reports/pilot_peer_economics_design.md"
ARMS = {
    "E5 192": "pilot_e5_192",
    "E5 320": "pilot_e5_320",
    "BGE 192": "pilot_bge_192",
    "BGE 320": "pilot_bge_320",
    "Qwen 192": "pilot_qwen_192_gpu",
    "Qwen 320": "pilot_qwen_320_gpu",
    "TF-IDF": "pilot_tfidf",
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def top_two(matrix, tickers):
    return np.array([
        sorted((j for j in range(len(tickers)) if i != j),
               key=lambda j: (-matrix[i, j], tickers[j]))[:2]
        for i in range(len(tickers))
    ])


def all_matchings(indices):
    if not indices:
        yield ()
        return
    first, *rest = indices
    for partner in rest:
        for tail in all_matchings([i for i in rest if i != partner]):
            yield ((first, partner), *tail)


def rank_association(x, y):
    value = float(spearmanr(x, y).statistic)
    if not np.isfinite(value):
        raise ValueError("Undefined rank correlation in the frozen pilot")
    return value


def partial_rank_association(x, y, past, matched):
    controls = np.column_stack((np.ones(len(past)), rankdata(past), matched))
    ranks = np.column_stack((rankdata(x), rankdata(y)))
    residual = ranks - controls @ np.linalg.lstsq(controls, ranks, rcond=None)[0]
    return float(np.corrcoef(residual.T)[0, 1])


def load_inputs(market):
    evidence = read(ROOT / EVIDENCE)
    docs = evidence["documents"]
    tickers = [doc["ticker"] for doc in docs]
    universe = {row["ticker"]: row for row in read(ROOT / UNIVERSE)["companies"]}
    if len(tickers) != 12 or len(set(tickers)) != 12 or set(tickers) != set(universe):
        raise ValueError("Frozen pilot universe mismatch")
    for doc in docs:
        if universe[doc["ticker"]]["cik"] != doc["cik"]:
            raise ValueError("Pilot issuer mismatch")

    manifest_path = market / "manifest.json"
    manifest = read(manifest_path)
    market_audit = read(ROOT / MARKET_AUDIT)
    if digest(manifest_path) != market_audit["manifest_sha256"]:
        raise ValueError("Use the original audited Yahoo manifest")
    if manifest["corpus_sha256"] != evidence["corpus_sha256"]:
        raise ValueError("Return and text inputs reference different corpora")
    for name in ("security_links.csv", "trading_calendar.csv", "returns.csv"):
        if digest(market / name) != manifest["outputs"][name]:
            raise ValueError(f"Changed audited market input: {name}")

    links = pd.read_csv(market / "security_links.csv", dtype=str).set_index(
        "document_id", verify_integrity=True
    )
    if set(links.index) != {doc["document_id"] for doc in docs}:
        raise ValueError("Market links and pilot documents differ")
    ordered_links = links.loc[[doc["document_id"] for doc in docs]]
    if ordered_links["ticker"].tolist() != tickers or (
        ordered_links["cik"].tolist() != [doc["cik"] for doc in docs]
    ):
        raise ValueError("Ticker or CIK mismatch")
    calendar = pd.read_csv(market / "trading_calendar.csv")
    panel = align_returns(
        pd.read_csv(market / "returns.csv"),
        ordered_links["security_id"].tolist(), pd.to_datetime(calendar["date"])
    )
    panel.columns = tickers
    matrices = {}
    for label, name in ARMS.items():
        matrix = np.array(evidence["similarities"][name], dtype=float)
        if matrix.shape != (12, 12) or not np.isfinite(matrix).all() or not (
            np.allclose(matrix, matrix.T) and np.allclose(np.diag(matrix), 1)
        ):
            raise ValueError(f"Invalid frozen similarities: {label}")
        matrices[label] = matrix
    groups = [universe[ticker]["sector_pair"] for ticker in tickers]
    return docs, tickers, groups, matrices, panel, manifest


def analyze(market):
    docs, tickers, groups, matrices, panel, manifest = load_inputs(market)
    n = len(tickers)
    upper = np.triu_indices(n, 1)
    matched = np.equal.outer(groups, groups)
    known_pairs = matched[upper]
    if known_pairs.sum() != 6 or not np.all(matched.sum(axis=1) == 2):
        raise ValueError("Original cohort must have six distinct pairs")
    matchings = np.array(list(all_matchings(list(range(n)))))
    if matchings.shape != (10395, 6, 2):
        raise ValueError("Incomplete matching reference")
    stability = []
    industry = []
    for label, matrix in matrices.items():
        neighbors = top_two(matrix, tickers)
        ranks = np.zeros_like(matrix)
        ranks[upper] = (rankdata(matrix[upper]) - 1) / (len(known_pairs) - 1)
        ranks += ranks.T
        observed = float(ranks[matched & ~np.eye(n, dtype=bool)].mean())
        reference = ranks[matchings[:, :, 0], matchings[:, :, 1]].mean(axis=1)
        industry.append({
            "arm": label,
            "partner_top1": int(matched[np.arange(n), neighbors[:, 0]].sum()),
            "partner_top2": int(matched[np.arange(n)[:, None], neighbors].sum()),
            "matched_pair_mean_rank_percentile": observed,
            "matching_reference_at_least_as_high": int(np.sum(reference >= observed - 1e-12)),
            "matching_reference_count": len(reference),
        })
    for a, b in combinations(matrices, 2):
        first, second = top_two(matrices[a], tickers), top_two(matrices[b], tickers)
        overlaps = [len(set(x) & set(y)) for x, y in zip(first, second)]
        stability.append({
            "a": a, "b": b,
            "similarity_spearman": rank_association(matrices[a][upper], matrices[b][upper]),
            "top2_memberships_retained": sum(overlaps),
            "unchanged_firms": sum(k == 2 for k in overlaps),
            "changed_firms": [ticker for ticker, k in zip(tickers, overlaps) if k != 2],
        })

    windows = read(ROOT / WINDOWS)
    eligibility = {row["document_id"]: row for row in read(ROOT / AVAILABILITY)}
    if set(eligibility) != {doc["document_id"] for doc in docs}:
        raise ValueError("Unexpected pilot availability evidence")
    if len(windows) != 3:
        raise ValueError("Expected exactly the three existing development windows")
    finance = []
    dates_seen = set()
    for window in windows:
        decision = window["decision_date"]
        if any(
            pd.Timestamp(row["assumed_eligible_from"]) > pd.Timestamp(window["decision_close"])
            or row.get("review_status") != "assumption_only_not_independently_approved"
            for row in eligibility.values()
        ):
            raise ValueError("Pilot conditional availability mismatch")
        past, subsequent = split_window(panel, decision, 252, 21)
        for key, actual in (
            ("train_start", past.index[0]), ("train_end", past.index[-1]),
            ("test_start", subsequent.index[0]), ("test_end", subsequent.index[-1]),
        ):
            if actual != pd.Timestamp(window[key]):
                raise ValueError("Stored window does not match returns")
        if dates_seen.intersection(subsequent.index):
            raise ValueError("Realized windows overlap")
        dates_seen.update(subsequent.index)
        for sample, mask in (
            ("original_12", np.ones(n, dtype=bool)),
            ("without_XOM_11", np.array([ticker != "XOM" for ticker in tickers])),
        ):
            indices = np.flatnonzero(mask)
            names = [tickers[i] for i in indices]
            count = len(names)
            pair = np.triu_indices(count, 1)
            train = past.to_numpy()[:, indices]
            test = subsequent.to_numpy()[:, indices]
            trailing_corr, future_corr = np.corrcoef(train.T), np.corrcoef(test.T)
            prior_return = np.prod(1 + train[-21:], axis=0) - 1
            outcome_return = np.prod(1 + test, axis=0) - 1
            prior_variance = np.var(train, axis=0, ddof=1)
            outcome_variance = np.var(test, axis=0, ddof=1)
            text_scores = {k: m[np.ix_(indices, indices)] for k, m in matrices.items()}
            all_other = np.array([[j for j in range(count) if j != i] for i in range(count)])
            own = np.arange(count)[:, None]
            neighbors = {
                **{k: top_two(m, names) for k, m in text_scores.items()},
                "Trailing-correlation peers": top_two(trailing_corr, names),
                "All other firms": all_other,
                "Own trailing history": own,
            }
            for arm, peers in neighbors.items():
                finance.append({
                    "sample": sample, "decision": decision, "arm": arm,
                    "return_rank_ic": rank_association(prior_return[peers].mean(axis=1), outcome_return),
                    "variance_rank_ic": rank_association(prior_variance[peers].mean(axis=1), outcome_variance),
                    "mean_peer_future_correlation": (
                        float(future_corr[np.arange(count)[:, None], peers].mean())
                        if arm != "Own trailing history" else None
                    ),
                    "partial_rank_future_correlation": (
                        partial_rank_association(
                            text_scores[arm][pair], future_corr[pair], trailing_corr[pair],
                            matched[np.ix_(indices, indices)][pair],
                        ) if arm in text_scores else None
                    ),
                })
    averages = []
    metrics = (
        "return_rank_ic", "variance_rank_ic", "mean_peer_future_correlation",
        "partial_rank_future_correlation"
    )
    for sample in ("original_12", "without_XOM_11"):
        for arm in dict.fromkeys(row["arm"] for row in finance):
            rows = [row for row in finance if row["arm"] == arm and row["sample"] == sample]
            averages.append({
                "sample": sample, "arm": arm, "window_count": len(rows),
                **{key: (float(np.mean([row[key] for row in rows]))
                         if rows[0][key] is not None else None) for key in metrics}
            })
    return {
        "scope": "exploratory follow-up on frozen pilot configurations and previously inspected Yahoo windows",
        "input_sha256": {
            **{path: digest(ROOT / path) for path in
               (EVIDENCE, UNIVERSE, MARKET_AUDIT, WINDOWS, AVAILABILITY, DESIGN)},
            "yahoo_manifest": digest(market / "manifest.json"),
            **{f"yahoo_{key}": manifest["outputs"][key] for key in
               ("security_links.csv", "trading_calendar.csv", "returns.csv")},
            "analysis_script": digest(Path(__file__)),
        },
        "tickers": tickers, "windows": windows, "stability": stability,
        "industry": industry, "financial_by_window": finance,
        "financial_equal_window_means": averages,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--market", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = analyze(args.market)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as output:
        json.dump(result, output, indent=2, allow_nan=False)
        output.write("\n")


if __name__ == "__main__":
    main()
