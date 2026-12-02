from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from review_expanded_identity_exceptions import covered_dates, supported_spans


class ExpandedIdentityExceptionTests(unittest.TestCase):
    def test_tcf_resolves_to_chemical_issue_on_each_side_of_merger(self):
        legacy, merged = [
            dict(permno=permno, permco=permco, cusip=cusip, start=start,
                 primary_issue='01', primary_link_type='LC')
            for permno, permco, cusip, start in (
                ('10001', '20001', '87227510', '2016-01-01'),
                ('10002', '20002', '87230710', '2019-08-01'),
            )
        ]
        historical_chemical = dict(permno='10002', permco='20002', cusip='16373110',
                                   issuernm='CHEMICAL FINANCIAL CORP',
                                   secinfostartdt='2008-06-27', secinfoenddt='2019-07-31')
        primary_link = dict(lpermno='10002', gvkey='30001', candidate_cik='0000814184',
                            liid='01', linkprim='P', linktype='LC',
                            linkdt='1988-08-02', linkenddt='2019-07-31')
        spans, rejected = supported_spans(101, [legacy, merged], [historical_chemical], [primary_link])
        self.assertEqual([s['permno'] for s in spans], ['10002', '10002'])
        self.assertEqual([s['cusip'] for s in spans], ['16373110', '87230710'])
        self.assertEqual(rejected, [legacy])
        with self.assertRaisesRegex(ValueError, 'Unexpected predecessor CIZ'):
            supported_spans(101, [legacy, merged], [dict(historical_chemical, permco='20001')], [primary_link])

    def test_successor_cannot_use_predecessor_or_same_day_original(self):
        filings = [dict(source_url='url', primary_document='primary.htm', conflicting_api_timestamps=[],
                        filing_date=d, accepted_at_api=d+'T22:00:00Z')
                   for d in ('2021-03-03', '2022-02-25')]
        dates = ['2021-05-28', '2022-02-25', '2022-02-28']
        self.assertEqual(covered_dates(dates, filings, '2021-04-30'), ['2022-02-28'])
