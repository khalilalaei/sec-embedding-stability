from collections import defaultdict
from datetime import date
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from review_ranked_expansion_batch import review_identity
from summarize_ranked_expansion_coverage import timely_candidate


class RankedExpansionReviewTests(unittest.TestCase):
    def test_filing_coverage_uses_new_york_acceptance_and_checks_provenance(self):
        row = dict(source_url='https://www.sec.gov/example', primary_document='filing.htm',
                   filing_date='2015-12-30', accepted_at_api='2016-01-01T02:00:00Z',
                   conflicting_api_timestamps=[])
        self.assertEqual(timely_candidate(row), '2015-12-31')
        self.assertEqual(timely_candidate(dict(row, filing_date='2016-01-01')), '2016-01-01')
        self.assertIsNone(timely_candidate(dict(row, accepted_at_api='2015-12-30T09:00:00')))
        self.assertIsNone(timely_candidate(dict(row, conflicting_api_timestamps=['conflict'])))

    def test_keeps_early_exit_and_ignores_cusip_outside_dated_link(self):
        dates = list(map(date.fromisoformat, ('2016-01-29', '2016-02-29', '2016-03-31')))
        securities = {'10': [
            dict(permco='20', secinfostartdt='2016-01-01', secinfoenddt='2016-02-01',
                 cusip='OLD12310', issuernm='Issuer'),
            dict(permco='20', secinfostartdt='2016-02-02', secinfoenddt='2016-03-01',
                 cusip='NEW12310', issuernm='Issuer'),
        ]}
        links = [dict(lpermno='10', linkprim='P', linktype='LC', linkdt='2016-02-02',
                      linkenddt='\\N', gvkey='30', liid='01')]
        issues = defaultdict(set, {('30', '01'): {'NEW12310'}})
        evidence = review_identity({'cik':'0000000010'}, securities, links, issues, dates)
        self.assertEqual(evidence['supported_dates'], ['2016-02-29'])
        self.assertEqual(evidence['dates_outside_primary_path'], 1)
        self.assertEqual(evidence['unresolved_identity_reasons'], ['eligible_history_outside_dated_primary_path'])

    def test_overlapping_primary_issues_are_unresolved(self):
        dates = [date(2016, 1, 29)]
        h = dict(permco='20', secinfostartdt='2016-01-01', secinfoenddt='2016-03-01',
                 cusip='NEW12310', issuernm='Issuer')
        l = dict(linkprim='P', linktype='LC', linkdt='2016-01-01', linkenddt='\\N', gvkey='30', liid='01')
        evidence = review_identity({'cik':'0000000010'}, {'10':[h], '11':[h]},
                                   [dict(l, lpermno='10'), dict(l,lpermno='11')],
                                   defaultdict(set, {('30','01'):{'NEW12310'}}), dates)
        self.assertEqual(evidence['supported_dates'], [])
        self.assertIn('competing_primary_issues', evidence['unresolved_identity_reasons'])
