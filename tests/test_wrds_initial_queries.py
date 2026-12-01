"""The plan requires observed fields and keeps retrieval broader than admission."""
import csv
import importlib.util
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

SPEC = importlib.util.spec_from_file_location('wrds_initial_queries', Path(__file__).resolve().parents[1] / 'scripts/queue_wrds_initial_panel.py')
PLAN = importlib.util.module_from_spec(SPEC)
with patch.dict('sys.modules', {'queue_wrds_query': SimpleNamespace(queue=Mock())}):
    SPEC.loader.exec_module(PLAN)


class QueryPlanTests(unittest.TestCase):
    def catalog(self, path):
        tables = {'synthetic': {'stkdlysecuritydata': ['permno','dlycaldt','dlyret','dlydelflg'],
            'stksecurityinfohist': ['permno','ticker','secinfostartdt','secinfoenddt'],
            'metaiteminfo': ['itemname','itemdef'], 'metaflagcoverage': ['filename','itemname'],
            'wrds_dailyindexret_query': ['dlycaldt','vwretd','ewretd']},
            'comp': {'company': ['gvkey','cik','conm'], 'security': ['gvkey','tic','cusip']},
            'crsp': {'ccmxpf_linktable': ['gvkey','lpermno','linkdt','linkenddt']},
            'ff': {'factors_daily': ['date','mktrf','rf']}}
        with (path / 'catalog_columns.csv').open('w', newline='', encoding='utf-8') as stream:
            writer = csv.writer(stream)
            writer.writerow(['schema_name','table_name','column_name'])
            for schema, entries in tables.items():
                for table, fields in entries.items():
                    for field in fields:
                        writer.writerow([schema,table,field])

    def test_raw_scope_and_product_retry_skip_preserve_previous_work(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            self.catalog(path)
            with patch.object(PLAN, 'queue') as queued:
                PLAN.initial(path, 'synthetic', 'retry_', ['010_company','020_comp_security','030_ccm','090_factors'])
                self.assertEqual(queued.call_count, 7)
            sql = (path / 'sql_inputs/retry_050_daily_candidates.sql').read_text()
            self.assertIn('SELECT d.*', sql)
            self.assertIn("DATE '2014-01-01'", sql)
            self.assertIn("DATE '2026-11-02'", sql)
            self.assertIn("'XOM'", sql)
            self.assertNotIn('latest', sql.lower())
            self.assertFalse((path / 'sql_inputs/retry_090_factors.sql').exists())

    def test_unobserved_schema_fails_before_any_request(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            self.catalog(path)
            with patch.object(PLAN, 'queue') as queued:
                with self.assertRaisesRegex(ValueError, 'Absent observed schema field'):
                    PLAN.initial(path, 'guessed_schema')
                queued.assert_not_called()


if __name__ == '__main__':
    unittest.main()
