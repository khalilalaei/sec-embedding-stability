import csv
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import numpy as np

from secstab.return_pilot import build_sections, evaluate, ridge_forecasts, top_neighbors, windows
from secstab.return_pilot import FIT_CUTOFF, Slot

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import run_matched_crsp_return_pilot as runner


class ReturnPilotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        first = date(2014, 1, 1)
        days = [first+timedelta(days=i) for i in range((date(2024, 2, 1)-first).days)]
        cls.sessions = [d.isoformat() for d in days if d.weekday() < 5]
        cls.windows, cls.purged = windows(cls.sessions)
        slots = [Slot(f'F{i}', 100+i, f'A{i}', True) for i in range(7)]
        cls.plan = [(w, slots) for w in cls.windows.values()]
        rng = np.random.default_rng(181)
        cls.returns = {(s.permno, d): rng.normal(.0001, .012) for s in slots for d in cls.sessions}
        cls.vectors = {}
        for arm in runner.ARMS:
            v = rng.normal(size=(len(slots), 10))
            v /= np.linalg.norm(v, axis=1, keepdims=True)
            cls.vectors[arm] = {s.accession: row for s, row in zip(slots, v)}

    def test_windows_enforce_exact_horizons_and_boundary_purge(self):
        self.assertEqual(self.purged, {'train': 3, 'validation': 3})
        for w in self.windows.values():
            i = self.sessions.index(w.formation)
            self.assertEqual(w.past, tuple(self.sessions[i-251:i+1]))
            self.assertEqual(w.label, tuple(self.sessions[i+1:i+22]))
            self.assertEqual(w.purge_end, self.sessions[i+63])
            if w.split == 'validation':
                self.assertLess(w.purge_end, FIT_CUTOFF)
            if w.split == 'train':
                self.assertLess(w.purge_end, '2019-01-01')

    def test_peer_features_stay_fixed_when_future_mapping_or_labels_change(self):
        w, slots = self.plan[0]
        baseline, _ = build_sections([(w, slots)], self.returns, self.vectors)
        mutated = dict(self.returns)
        for day in w.label:
            mutated.pop((slots[-1].permno, day))
        altered, exclusions = build_sections([(w, slots)], mutated, self.vectors)
        mapped = slots[:-1] + [Slot(slots[-1].ticker, slots[-1].permno, slots[-1].accession, False)]
        unmapped, _ = build_sections([(w, mapped)], self.returns, self.vectors)
        b, a, u = baseline[0], altered[0], unmapped[0]
        self.assertEqual(len(a.slots), 6)
        self.assertIn((w.formation, slots[-1].ticker, 'incomplete_or_invalid_label'), exclusions)
        for arm in a.design:
            np.testing.assert_array_equal(a.design[arm], b.design[arm][:-1])
            np.testing.assert_array_equal(u.design[arm], a.design[arm])
        permno = slots[0].permno
        x = np.array([self.returns[permno, day] for day in w.past])
        y = np.array([self.returns[permno, day] for day in w.label])
        self.assertAlmostEqual(b.target[0], np.prod(1+y)-1)
        np.testing.assert_allclose(b.design['price_only'][0], [
            np.prod(1+x[-21:])-1, np.prod(1+x[:-21])-1,
            np.log(x[-21:].var(ddof=1)), np.log(x.var(ddof=1))])
        np.testing.assert_array_equal(top_neighbors(np.ones((6, 6)), [6, 5, 4, 3, 2, 1])[0], [5, 4, 3, 2, 1])

    def test_held_out_values_cannot_change_tuning_or_fit(self):
        sections, _ = build_sections(self.plan, self.returns, self.vectors)
        before = evaluate(sections)
        self.assertEqual(len(before['scores']), 8)
        self.assertTrue(all(row['latest_63_session_end'] < row['cutoff'] for row in before['fit_ledger']))
        for arm in before['scores']:
            rows = [r for r in before['date_scores'] if r['arm'] == arm]
            self.assertEqual(len(rows), sum(s.window.split == 'reserved' for s in sections))
            self.assertAlmostEqual(np.mean([r['mse'] for r in rows]), before['scores'][arm]['mse'])
        sections[-1].target *= 10
        after = evaluate(sections)
        self.assertEqual(before['chosen_penalties'], after['chosen_penalties'])
        self.assertEqual(before['validation_mse'], after['validation_mse'])
        self.assertNotEqual(before['scores'], after['scores'])
        with self.assertRaisesRegex(ValueError, 'unavailable'):
            ridge_forecasts([sections[-1]], sections[-1].design['price_only'], 'price_only', [1], '2025-01-01')
        last_train = next(s for s in reversed(sections) if s.window.split == 'train')
        with self.assertRaisesRegex(ValueError, 'unavailable'):
            ridge_forecasts([last_train], last_train.design['price_only'], 'price_only', [1], last_train.window.purge_end)

    def test_guarded_run_writes_only_after_exact_approval(self):
        report = {'qualified_qa_checked': True, 'contract_sha256': 'frozen'}
        approval = dict(scope=runner.SCOPE, contract_sha256='wrong', decisions=runner.DECISIONS,
                        approved_by='Synthetic tester', approved_on='2026-12-02')
        with TemporaryDirectory() as temp:
            root = Path(temp)
            qa = root / 'data/history/completed'
            market = root / 'data/market'
            market.mkdir(parents=True)
            path = market / 'synthetic.csv'
            with path.open('w', newline='', encoding='utf-8') as stream:
                writer = csv.writer(stream)
                writer.writerow(['permno', 'date', 'total_return'])
                writer.writerows((p, d, r) for (p, d), r in self.returns.items())
                writer.writerow((100, '2025-01-01', 'unused-outcome'))
            report['freeze'] = {'sealed_panel_expected_sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
            args = SimpleNamespace(qualified_qa=qa, approval=market / 'approved.json', output=market / 'new_run')
            with patch.object(runner.Path, 'resolve', autospec=True,
                              side_effect=lambda p: root / p), patch.object(runner, 'PANEL', path), \
                 patch.object(runner, 'prepare', return_value=(report, self.plan, {}, [])), \
                 patch.object(runner, 'load_analysis_vectors', return_value=self.vectors), \
                 patch.object(runner, 'load_sealed_returns', wraps=runner.load_sealed_returns) as opened:
                runner.write_json(args.approval, approval)
                with self.assertRaisesRegex(ValueError, 'match the frozen'):
                    runner.run(args)
                opened.assert_not_called()
                self.assertFalse(args.output.exists())
                approval['contract_sha256'] = 'frozen'
                runner.write_json(args.approval, approval)
                report['qualified_qa_checked'] = False
                with self.assertRaisesRegex(ValueError, 'sampled QA'):
                    runner.run(args)
                opened.assert_not_called()
                report['qualified_qa_checked'] = True
                runner.run(args)
                opened.assert_called_once()
                self.assertEqual(len(json.loads((args.output / 'results.json').read_text())['scores']), 8)
                self.assertTrue((args.output / 'freeze.json').exists())

    def test_automated_gate_requires_explicit_route_and_frozen_approval(self):
        report = {'qualified_qa_checked': False, 'pilot_automated_qa_checked': True,
                  'freeze': {'text_qa_route': 'pilot_automated'}, 'contract_sha256': 'pilot-frozen'}
        approval = dict(scope=runner.SCOPE, contract_sha256='pilot-frozen', decisions=runner.DECISIONS,
                        approved_by='Synthetic tester', approved_on='2026-12-02')
        runner.authorize(approval, report)
        with self.assertRaisesRegex(ValueError, 'match the frozen'):
            runner.authorize(dict(approval, contract_sha256='sampled-human-freeze'), report)
        with self.assertRaisesRegex(ValueError, 'Explicit'):
            runner.authorize(dict(approval, decisions={}), report)
        with self.assertRaisesRegex(ValueError, 'before outcome access'):
            runner.authorize(approval, dict(report, freeze={'text_qa_route': 'conditional_only'}))
