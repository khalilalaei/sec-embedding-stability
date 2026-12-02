from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from collect_expanded_filing_sources import zip_longest_groups
from reconcile_expanded_identity_cutoff import matched_labels, name


class ExpandedSourceCheckpointTests(unittest.TestCase):
    def test_checkpoint_takes_first_filing_per_rank_before_second(self):
        self.assertEqual(list(zip_longest_groups({5:['a','b'],2:['c'],8:['d','e']})),
                         [['c','a','d'],['b','e']])

    def test_historical_name_must_cover_whole_dated_interval(self):
        metadata = {'name':'NAME TWO INC /DE', 'formerNames':[dict(
            name='NAME ONE CORPORATION', **{'from':'2015-01-01','to':'2018-10-01'})]}
        intervals = [dict(issuer='NAME ONE CORP',start='2016-01-01',end='2018-09-30'),
                     dict(issuer='NAME TWO INC',start='2018-10-02',end='2019-01-01')]
        self.assertTrue(all(r['match'] for r in matched_labels(intervals, metadata)))
        intervals[0]['end']='2018-10-03'
        self.assertFalse(matched_labels(intervals, metadata)[0]['match'])
        self.assertEqual(name('APPLIED MATERIALS INC /DE'), name('Applied Materials, Inc.'))
