"""Synthetic WRDS source-preservation and identity gates; no licensed observations."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import pandas as pd

from secstab.wrds_panel import build, check_mapping, read_copy, sha, validate_panel

SPEC = importlib.util.spec_from_file_location('wrds_session', Path(__file__).resolve().parents[1] / 'scripts/wrds_session.py')
SESSION = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SESSION)
QUEUE_SPEC = importlib.util.spec_from_file_location('wrds_queue', Path(__file__).resolve().parents[1] / 'scripts/queue_wrds_query.py')
QUEUE = importlib.util.module_from_spec(QUEUE_SPEC)
QUEUE_SPEC.loader.exec_module(QUEUE)


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.cohort = [{'ticker': 'A', 'cik': '0000000001'}, {'ticker': 'B', 'cik': '0000000002'}]
        self.mapping = [{'ticker': 'A', 'cik': '1', 'permno': '10001', 'status': 'resolved',
            'valid_from': '2014-01-02', 'valid_to': '2014-01-06', 'entity_evidence': 'entity.csv',
            'security_evidence': 'names.csv', 'share_class_decision': 'synthetic common class',
            'corporate_action_review': 'synthetic no successor assumption', 'reviewer': 'test',
            'reviewed_at': '2026-11-19'}]
        self.contract = {'format': 'CIZ', 'date_column': 'dlycaldt', 'return_column': 'dlyret',
            'delisting_treatment': 'included_in_dlyret_no_addition', 'units': 'decimal',
            'definition_source': 'synthetic', 'start': '2014-01-01', 'end': '2014-01-10'}
        self.raw = pd.DataFrame({'permno': ['10001'] * 6,
            'dlycaldt': ['2014-01-02', '2014-01-03', '2014-01-06', '2014-01-07', '2014-01-08', '2014-01-09'],
            'dlyret': ['0.8', '\\N', '-1', '-66', 'A', '0.01'], 'dlydelflg': ['N', 'N', 'Y', 'N', 'N', 'N'],
            'dlret': ['0.5'] * 6})

    def test_effective_dates_ciz_extreme_retained_delisting_not_added(self):
        panel, coverage, flags = validate_panel(self.raw, self.contract, self.mapping, self.cohort)
        self.assertEqual(len(panel), 3)
        self.assertEqual(panel.total_return.iloc[0], .8)
        self.assertEqual(panel.total_return.iloc[2], -1)
        self.assertEqual(panel.dlyret.tolist(), ['0.8', '\\N', '-1'])
        self.assertEqual(coverage[0]['return_extreme'], 2)
        self.assertEqual(coverage[0]['return_missing'], 1)
        self.assertEqual(coverage[1]['mapping_status'], 'unresolved')
        self.assertEqual(flags.return_invalid_numeric.sum(), 1)
        self.assertEqual(flags.return_non_numeric_code.sum(), 1)

    def test_duplicates_block_panel(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            validate_panel(pd.concat([self.raw, self.raw.iloc[:1]]), self.contract, self.mapping, self.cohort)

    def test_legacy_blocked_instead_of_silently_omitting_or_doubling_delisting(self):
        contract = dict(self.contract, format='legacy')
        with self.assertRaisesRegex(ValueError, 'Legacy downstream blocked'):
            validate_panel(self.raw, contract, self.mapping, self.cohort)

    def test_cik_conflict_and_missing_evidence_block_resolution(self):
        for field, value in [('cik', '9'), ('entity_evidence', ''), ('permno', '0')]:
            mapping = copy.deepcopy(self.mapping)
            mapping[0][field] = value
            with self.assertRaises(ValueError):
                check_mapping(mapping, self.cohort)

    def test_share_class_or_successor_overlap_blocked(self):
        other = dict(self.mapping[0], permno='10002')
        with self.assertRaisesRegex(ValueError, 'Overlapping'):
            check_mapping(self.mapping + [other], self.cohort)

    def test_wrong_units_field_and_date_rejected(self):
        for changes in ({'units': 'percent'}, {'return_column': 'dlyretx'}, {'end': '2014-01-06'}):
            with self.assertRaises(ValueError):
                validate_panel(self.raw, dict(self.contract, **changes), self.mapping, self.cohort)

    def test_copy_null_and_special_codes_preserved_as_strings(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'raw.csv'
            path.write_text('permno,dlycaldt,dlyret,flag\n10001,2014-01-02,\\N,NA\n10001,2014-01-03,-66,A\n', encoding='utf-8')
            frame = read_copy(path)
            self.assertEqual(frame.dlyret.tolist(), ['\\N', '-66'])
            self.assertEqual(frame.flag.tolist(), ['NA', 'A'])

    def test_builder_evidence_hashes_and_preserved_source(self):
        root = Path(__file__).resolve().parents[1] / 'data/market'
        root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=root, prefix='synthetic_wrds_test_') as folder:
            path = Path(folder)
            raw = path / 'raw.csv'
            self.raw.to_csv(raw, index=False)
            source_hash = sha(raw)
            sql = path / 'raw.sql'
            sql.write_text('SELECT * FROM synthetic.daily\n', encoding='utf-8')
            receipt = path / 'retrieval.json'
            receipt.write_text(json.dumps({'queries': [{'name': 'raw', 'status': 'complete',
                'sha256': source_hash, 'sql_sha256': sha(sql),
                'request': {'source_tables': ['synthetic.daily']}}]}), encoding='utf-8')
            evidence = path / 'evidence.csv'
            evidence.write_text('synthetic dated issuer/security evidence\n', encoding='utf-8')
            mapping = copy.deepcopy(self.mapping)
            for field in ('entity_evidence', 'security_evidence'):
                mapping[0][field] = str(evidence)
            contract = dict(self.contract, raw_sha256=source_hash, source_table='synthetic.daily',
                retrieval_manifest=str(receipt), retrieval_manifest_sha256=sha(receipt), query_name='raw',
                evidence_files={str(evidence): sha(evidence)})
            for name, data in [('mapping', mapping), ('contract', contract), ('cohort', {'companies': self.cohort})]:
                (path / (name + '.json')).write_text(json.dumps(data), encoding='utf-8')
            args = SimpleNamespace(raw=raw, mapping=path / 'mapping.json', contract=path / 'contract.json',
                cohort=path / 'cohort.json', output=path / 'panel')
            build(args)
            result = json.loads((path / 'panel/manifest.json').read_text())
            self.assertEqual(result['resolved_rows'], 3)
            self.assertEqual(result['excluded_source_rows'], 3)
            self.assertEqual(sha(raw), source_hash)
            self.assertFalse(result['inference_or_loss_comparisons'])
            evidence.write_text('changed\n', encoding='utf-8')
            args.output = path / 'blocked'
            with self.assertRaisesRegex(ValueError, 'changed mapping source'):
                build(args)
            self.assertFalse(args.output.exists())
            evidence.write_text('synthetic dated issuer/security evidence\n', encoding='utf-8')
            sql.write_text('SELECT changed\n', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'SQL changed'):
                build(args)


class ExportTests(unittest.TestCase):
    def test_queue_uses_observed_privileges_and_catalog_hash(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / 'data/market/session'
            path.mkdir(parents=True)
            (path / 'requests').mkdir()
            catalog = path / 'catalog_tables.csv'
            catalog.write_text('schema_name,table_name,schema_usage,select_privilege\nobserved,daily,t,t\nblocked,daily,t,f\n', encoding='utf-8')
            (path / 'manifest.json').write_text(json.dumps({'queries': [{'name': 'catalog_tables',
                'status': 'complete', 'sha256': SESSION.digest(catalog)}]}), encoding='utf-8')
            sql = root / 'query.sql'
            sql.write_text('SELECT * FROM observed.daily', encoding='utf-8')
            with patch.object(QUEUE, '__file__', str(root / 'scripts/queue_wrds_query.py')):
                QUEUE.queue(path, 'good', sql, ['observed.daily'])
                self.assertTrue((path / 'requests/good.json').exists())
                with self.assertRaisesRegex(ValueError, 'not in the observed'):
                    QUEUE.queue(path, 'bad', sql, ['blocked.daily'])
                catalog.write_text('tampered', encoding='utf-8')
                with self.assertRaisesRegex(ValueError, 'incomplete or changed'):
                    QUEUE.queue(path, 'tampered', sql, ['observed.daily'])

    def test_source_query_bytes_hash_and_no_overwrite(self):
        class Cursor:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def copy_expert(self, sql, stream):
                self.sql = sql
                stream.write(b'ret,flag\n\\N,A\n-66,B\n')
        cursor = Cursor()
        db = SimpleNamespace(connection=SimpleNamespace(connection=SimpleNamespace(driver_connection=SimpleNamespace(cursor=lambda: cursor))))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            manifest = {'queries': []}
            SESSION.export_query(db, path, 'synthetic', 'SELECT ret,flag FROM synthetic', manifest)
            self.assertEqual((path / 'synthetic.csv').read_bytes(), b'ret,flag\n\\N,A\n-66,B\n')
            self.assertEqual(manifest['queries'][0]['sha256'], SESSION.digest(path / 'synthetic.csv'))
            self.assertIn("NULL '\\N'", cursor.sql)
            with self.assertRaises(FileExistsError):
                SESSION.export_query(db, path, 'synthetic', 'SELECT 1', manifest)

    def test_partial_failure_kept_and_error_text_not_saved(self):
        class Cursor:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def copy_expert(self, sql, stream):
                stream.write(b'partial')
                raise RuntimeError('sensitive connection error text')
        db = SimpleNamespace(connection=SimpleNamespace(connection=SimpleNamespace(driver_connection=SimpleNamespace(cursor=lambda: Cursor()))))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            SESSION.export_query(db, path, 'failure', 'SELECT 1', {'queries': []})
            saved = (path / 'manifest.json').read_text()
            self.assertNotIn('sensitive', saved)
            self.assertEqual(json.loads(saved)['queries'][0]['status'], 'failed')
            self.assertTrue((path / 'failure.csv.partial').exists())

    def test_request_gate(self):
        for sql in ('DELETE FROM t', 'SELECT 1; SELECT 2', 'COPY x TO STDOUT'):
            with self.assertRaises(ValueError): SESSION.safe_sql(sql)


if __name__ == '__main__':
    unittest.main()
