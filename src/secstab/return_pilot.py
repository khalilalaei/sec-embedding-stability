"""Matched 21-session exploratory return pilot arithmetic and chronology."""
from dataclasses import dataclass
from collections import Counter

import numpy as np
from scipy.stats import spearmanr


SPLITS = {'train': ('2016-01-01', '2018-12-31'),
          'validation': ('2019-01-01', '2020-12-31'),
          'reserved': ('2021-01-01', '2023-08-31')}
PENALTIES = (0.1, 1, 10, 100)
HORIZON, PURGE, TRAILING, K = 21, 63, 252, 5
FIT_CUTOFF = SPLITS['reserved'][0]
RESERVED_END = '2023-12-29'


@dataclass(frozen=True)
class Window:
    split: str
    formation: str
    past: tuple
    label: tuple
    purge_end: str


def windows(sessions):
    """Use exact month-end positions, with a common 63-session boundary purge."""
    if list(sessions) != sorted(set(sessions)):
        raise ValueError('Calendar must contain ordered unique sessions')
    ends = {day[:7]: i for i, day in enumerate(sessions)}
    kept, purged = {}, Counter()
    for i in ends.values():
        formation = sessions[i]
        split = next((key for key, (start, end) in SPLITS.items() if start <= formation <= end), None)
        if split is None:
            continue
        if i+1 < TRAILING or i+PURGE >= len(sessions):
            raise ValueError(f'Calendar does not support formation {formation}')
        end63 = sessions[i+PURGE]
        next_split = {'train': SPLITS['validation'][0], 'validation': FIT_CUTOFF}.get(split)
        if next_split and end63 >= next_split:
            purged[split] += 1
            continue
        if split == 'reserved' and end63 > RESERVED_END:
            raise ValueError(f'Reserved 63-session boundary exceeded at {formation}')
        kept[formation] = Window(split, formation, tuple(sessions[i-TRAILING+1:i+1]),
                                 tuple(sessions[i+1:i+HORIZON+1]), end63)
    return kept, dict(purged)


@dataclass(frozen=True)
class Slot:
    ticker: str
    permno: int
    accession: str
    dated_label_mapping: bool


@dataclass
class CrossSection:
    window: Window
    slots: list
    design: dict
    target: np.ndarray
    peers: dict


def compounded(values, axis=None):
    return np.prod(1 + values, axis=axis) - 1


def top_neighbors(scores, permnos):
    ids = np.asarray(permnos)
    return np.stack([np.lexsort((ids, -np.where(np.arange(len(ids)) == i, -np.inf, row)))[:K]
                     for i, row in enumerate(scores)])


def build_sections(plan, returns, vectors):
    """Choose the peer universe at formation. Mask focal labels only afterwards."""
    sections, exclusions = [], []
    for window, slots in plan:
        active, trailing = [], []
        for slot in sorted(slots, key=lambda row: row.permno):
            history = np.array([returns.get((slot.permno, day), np.nan) for day in window.past])
            reason = None
            if not np.isfinite(history).all() or (history < -1).any():
                reason = 'incomplete_or_invalid_trailing_history'
            elif np.all(history == history[0]):
                reason = 'undefined_trailing_correlation'
            elif any(slot.accession not in arm for arm in vectors.values()):
                reason = 'missing_common_embedding'
            if reason:
                exclusions.append((window.formation, slot.ticker, reason))
            else:
                active.append(slot)
                trailing.append(history)
        if len(active) <= K:
            exclusions.extend((window.formation, s.ticker, 'too_few_formation_peers') for s in active)
            continue
        x = np.asarray(trailing)
        r21 = compounded(x[:, -HORIZON:], axis=1)
        v252 = x.var(axis=1, ddof=1)
        baseline = np.column_stack((r21, compounded(x[:, :-HORIZON], axis=1),
                                    np.log(np.maximum(x[:, -HORIZON:].var(axis=1, ddof=1), 1e-12)),
                                    np.log(np.maximum(v252, 1e-12))))
        scores = {'price_peer': np.corrcoef(x)}
        for name, arm in vectors.items():
            v = np.stack([arm[s.accession] for s in active])
            scores[name] = v @ v.T
        permnos = [s.permno for s in active]
        designs, peers = {'price_only': baseline}, {}
        for name, score in scores.items():
            chosen = top_neighbors(score, permnos)
            designs[name] = np.column_stack((baseline, r21[chosen].mean(axis=1), v252[chosen].mean(axis=1)))
            peers[name] = np.asarray(permnos)[chosen]

        keep, labels = [], []
        for i, slot in enumerate(active):
            if not slot.dated_label_mapping:
                exclusions.append((window.formation, slot.ticker, 'incomplete_label_mapping'))
                continue
            future = np.array([returns.get((slot.permno, day), np.nan) for day in window.label])
            if not np.isfinite(future).all() or (future < -1).any():
                exclusions.append((window.formation, slot.ticker, 'incomplete_or_invalid_label'))
                continue
            keep.append(i)
            labels.append(compounded(future))
        if len(keep) <= K:
            exclusions.extend((window.formation, active[i].ticker, 'too_few_matched_focal_rows') for i in keep)
            continue
        sections.append(CrossSection(window, [active[i] for i in keep],
            {k: x[keep] for k, x in designs.items()}, np.asarray(labels), {k: x[keep] for k, x in peers.items()}))
    return sections, exclusions


def ridge_forecasts(training, future, arm, penalties, cutoff):
    """Use equal-date weights for scaling and the mean ridge objective."""
    if not training or any(s.window.formation >= cutoff or s.window.purge_end >= cutoff
                           or s.window.label[-1] >= cutoff or s.window.split == 'reserved'
                           for s in training):
        raise ValueError('Ridge fit received unavailable training rows or labels')
    weights = np.concatenate([np.full(len(s.target), 1 / (len(s.target)*len(training))) for s in training])
    x = np.concatenate([s.design[arm] for s in training])
    y = np.concatenate([s.target for s in training])
    center = weights @ x
    scale = np.sqrt(weights @ ((x-center)**2))
    keep = np.ptp(x, axis=0) > 0
    z = (x[:, keep] - center[keep]) / scale[keep]
    intercept = weights @ y
    covariance = z.T @ (weights[:, None]*z)
    rhs = z.T @ (weights*(y-intercept))
    test = (future[:, keep]-center[keep])/scale[keep]
    return {p: intercept + test @ np.linalg.solve(covariance+p*np.eye(keep.sum()), rhs) for p in penalties}


def evaluate(sections):
    """Tune within expanding validation folds, then use one fixed pre-test fit."""
    if [s.window.formation for s in sections] != sorted({s.window.formation for s in sections}):
        raise ValueError('Expected ordered, unique matched dates')
    if {s.window.split for s in sections} != set(SPLITS):
        raise ValueError('Need matched train, validation and reserved sections')
    arms = tuple(sections[0].design)
    validation = {arm: {p: [] for p in PENALTIES} for arm in arms}
    fits = []
    for section in (s for s in sections if s.window.split == 'validation'):
        cutoff = section.window.formation
        training = [s for s in sections if s.window.split != 'reserved' and s.window.purge_end < cutoff]
        for arm in arms:
            forecasts = ridge_forecasts(training, section.design[arm], arm, PENALTIES, cutoff)
            for p, forecast in forecasts.items():
                validation[arm][p].append(float(np.mean((section.target-forecast)**2)))
        fits.append({'cutoff': cutoff, 'fitting_dates': len(training),
                     'latest_63_session_end': max(s.window.purge_end for s in training)})
    grid = {arm: {p: float(np.mean(values)) for p, values in result.items()} for arm, result in validation.items()}
    chosen = {arm: min(values, key=lambda p: (values[p], -p)) for arm, values in grid.items()}
    training = [s for s in sections if s.window.split != 'reserved' and s.window.purge_end < FIT_CUTOFF]
    reserved = [s for s in sections if s.window.split == 'reserved']
    sizes = np.cumsum([len(s.target) for s in reserved])[:-1]
    fits.append({'cutoff': FIT_CUTOFF, 'fitting_dates': len(training),
                 'latest_63_session_end': max(s.window.purge_end for s in training)})
    dates, summary = [], {}
    for arm in arms:
        x = np.concatenate([s.design[arm] for s in reserved])
        forecast = ridge_forecasts(training, x, arm, [chosen[arm]], FIT_CUTOFF)[chosen[arm]]
        rows = []
        for s, yhat in zip(reserved, np.split(forecast, sizes)):
            error = s.target - yhat
            ic = (float(spearmanr(s.target, yhat).statistic)
                  if np.ptp(s.target) > 0 and np.ptp(yhat) > 0 else None)
            rows.append(dict(arm=arm, formation=s.window.formation, firms=len(error),
                             mse=float(np.mean(error**2)), mae=float(np.mean(abs(error))), rank_ic=ic))
        dates.extend(rows)
        valid_ic = [r['rank_ic'] for r in rows if r['rank_ic'] is not None]
        summary[arm] = dict(mse=float(np.mean([r['mse'] for r in rows])),
                            mae=float(np.mean([r['mae'] for r in rows])),
                            rank_ic=float(np.mean(valid_ic)) if valid_ic else None, valid_ic_dates=len(valid_ic))
    baseline, control = summary['price_only']['mse'], summary['price_peer']['mse']
    for values in summary.values():
        values.update(delta_vs_price_only=baseline-values['mse'], delta_vs_price_peer=control-values['mse'],
                      oos_r2_vs_price_only=1-values['mse']/baseline if baseline else None)
    return dict(chosen_penalties=chosen, validation_mse=grid, fit_ledger=fits, scores=summary, date_scores=dates)
