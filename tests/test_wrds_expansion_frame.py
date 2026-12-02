import sys
import csv
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from queue_wrds_expansion_frame import requests, supporting_requests
from validate_wrds_expansion_frame import CODES, by_security, classify, month_counts, verified_query
import validate_wrds_expansion_frame as validator


def security(p, lo, hi, cusip='12345610'):
    return dict(CODES, permno=str(p), secinfostartdt=lo, secinfoenddt=hi, cusip=cusip)


def link(p, c, lo, hi, **extras):
    return dict(dict(frame_permno=str(p), lpermno=str(p), candidate_cik=c, gvkey='101', liid='01',
                     linkdt=lo, linkenddt=hi, linkprim='P', linktype='LC'), **extras)


class ExpansionFrameTests(unittest.TestCase):
    def test_month_end_counts_union_and_exit(self):
        history = by_security([security(1, '2015-03-01', '2016-03-15'),
                               security(1, '2016-02-01', '2016-04-01'),
                               security(2, '2016-03-31', '\\N')])
        spans = {p: [(lo, hi) for lo, hi, _ in rows] for p, rows in history.items()}
        dates = [date.fromisoformat(d) for d in ('2016-01-29','2016-02-29','2016-03-31','2016-04-29')]
        self.assertEqual(month_counts(spans, dates), [1, 1, 2, 1])
        with self.assertRaisesRegex(ValueError, 'Ineligible'):
            by_security([dict(security(1, '2016-01-01', '2016-02-01'), sharetype='ADR')])

    def test_ccm_history_intersection_and_candidate_collisions(self):
        history = by_security([security(1, '2016-01-01', '2016-04-30'),
                               security(1, '2017-01-01', '2017-04-30', '11111110'),
                               security(2, '2016-01-01', '2016-12-31'),
                               security(3, '2016-01-01', '2016-12-31')])
        links = [link(1, '12', '2016-02-02', '2017-04-30'),
                 link(1, '13', '2016-03-01', '2016-04-30'),
                 link(1, '14', '2016-05-01', '2016-12-01'),
                 link(2, '12', '2016-01-01', '2016-04-30'),
                 link(2, '15', '2016-01-01', '2016-04-30', linktype='LS'),
                 link(3, '\\N', '\\N', '\\N', gvkey='\\N', lpermno='\\N', liid='\\N')]
        issues = [dict(gvkey='101', liid='01', issue_iid='01', issue_cusip='123456102')]
        spans, issuers, reasons, securities, conflicts, issues_conflicts = classify(history, links, issues)
        self.assertEqual(list(spans), ['0000000012', '0000000013'])
        self.assertEqual(set(securities), {1, 2})
        self.assertEqual(conflicts, {1})
        self.assertEqual(issues_conflicts, {'0000000012'})
        self.assertEqual([r['reason'] for r in reasons], [
            'partial_dated_cusip_agreement', 'issue_corroborated_sec_identity_pending',
            'no_overlap_with_eligible_history', 'issue_corroborated_sec_identity_pending',
            'not_primary_lc_lu', 'no_ccm_link'])
        self.assertEqual(len(issuers), 4)
        with self.assertRaisesRegex(ValueError, 'Left join'):
            classify(history, links[:-1], issues)

    def test_retrieval_is_metadata_only(self):
        queries = requests() + supporting_requests()
        self.assertEqual(len(queries), 4)
        for name, sql, tables in queries:
            self.assertNotRegex(sql.lower(), r'\b(?:dlyret|dlyprc|stkdlysecuritydata)\b')
            for table in tables:
                self.assertIn(table, sql)

    def test_receipt_rejects_changed_copy_bytes(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            sql = b'SELECT 1\n'
            rows = b'permno\n1\n'
            (root/'frame.sql').write_bytes(sql)
            path = root/'frame.csv'
            path.write_bytes(rows)
            entry = {'frame': dict(status='complete', bytes=len(rows), sql_sha256=sha256(sql).hexdigest(),
                                   sha256=sha256(rows).hexdigest())}
            self.assertEqual(verified_query(root, entry, 'frame'), [{'permno': '1'}])
            path.write_bytes(b'permno\n2\n')
            with self.assertRaisesRegex(ValueError, 'incomplete or changed'):
                verified_query(root, entry, 'frame')

    def test_ranked_ledger_uses_cached_metadata_and_never_admits(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            market = root/'data/market'
            session = market/'session'
            session.mkdir(parents=True)
            inventory = root/'data/history/inventory_v1'
            inventory.mkdir(parents=True)
            (inventory/'manifest.json').write_text('{}')
            calendar = market/'wrds_2026-11-19_v2/130_080_market.csv'
            calendar.parent.mkdir()
            calendar.write_text('dlycaldt,unparsed\n'+''.join(
                f'{2016+i//12}-{1+i%12:02d}-25,sealed\n' for i in range(92)))
            receipts = []
            for name, sql, sources, rows in [
                ('catalog_tables', 'SELECT 1', None, [{'table_name': 'synthetic'}]),
                ('catalog_columns', 'SELECT 1', None, [{'column_name': 'synthetic'}]),
                (*requests()[0], [security(1, '2016-01-01', '2016-03-31'),
                                  security(2, '2016-01-01', '\\N')]),
                (*requests()[1], [link(1, '50', '2016-01-01', '\\N'),
                                  link(2, '15', '2016-01-01', '\\N')]),
            ]:
                query, data = session/(name+'.sql'), session/(name+'.csv')
                query.write_text(sql+'\n')
                with data.open('w', newline='') as stream:
                    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
                    writer.writeheader()
                    writer.writerows(rows)
                receipt = dict(name=name, status='complete', bytes=data.stat().st_size,
                               sha256=sha256(data.read_bytes()).hexdigest(), sql_sha256=sha256(query.read_bytes()).hexdigest())
                if sources:
                    receipt['request'] = dict(source_tables=sources, catalog_sha256=receipts[0]['sha256'])
                receipts.append(receipt)
            (session/'manifest.json').write_text(json.dumps(dict(queries=receipts, licensed_data=True)))
            filings = [dict(cik='0000000050', form='10-K', primary_document='filing.htm', filing_date='2015-11-01')]
            output = market/'validation'
            with patch.multiple(validator, ROOT=root, MARKET=market), patch.object(
                validator, 'audit_inventory', return_value=({}, filings)
            ):
                validator.validate(session, output)
            with (output/'ranked_issuer_feasibility.csv').open(newline='') as stream:
                ranked = list(csv.DictReader(stream))
            self.assertEqual([r['cik'] for r in ranked], ['0000000015', '0000000050'])
            self.assertEqual([r['cached_original_10ks_2015_to_formation_end'] for r in ranked], ['0', '1'])
            recorded = json.loads((output/'receipt.json').read_text())
            self.assertEqual(recorded['cohort_admitted'], 0)
            self.assertEqual(recorded['distinct_eligible_securities'], 2)
