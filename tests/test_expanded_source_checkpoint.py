from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from collect_expanded_filing_sources import zip_longest_groups
from reconcile_expanded_identity_cutoff import matched_labels, name
from review_expanded_filing_boundaries import recover, select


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

    def test_dotted_headings_recover_long_body_past_compact_contents(self):
        prose = 'The disclosed risk may reduce revenue or affect our financing arrangements. ' * 80
        raw = ('<html><body><p>Item 1A. Risk Factors</p><p>12</p>'
               '<p>Item 1B. Unresolved Staff Comments</p><p>18</p>'
               '<p>ITEM 1.A. RISK FACTORS</p><p>' + prose + '</p>'
               '<p>ITEM 1.B. UNRESOLVED STAFF COMMENTS</p></body></html>').encode()
        pattern, (text, mapping) = recover(raw, 'synthetic')
        self.assertEqual(pattern, 'heading_punctuation_or_layout')
        self.assertTrue(text.startswith('ITEM 1.A. RISK FACTORS'))
        self.assertNotIn('UNRESOLVED', text)
        self.assertEqual(mapping['boundary']['start_line'], 4)

    def test_omission_and_competing_spans_remain_exceptions(self):
        start, finish = 'ITEM 1A: RISK FACTORS', 'ITEM 1B: UNRESOLVED STAFF COMMENTS'
        self.assertEqual(select([start, 'Not required.', finish], 'synthetic'),
                         ('explicit_item_1a_omission', None))
        self.assertEqual(select([start, 'We do not have to provide the information required by this Item.',
                                 finish], 'synthetic'), ('explicit_item_1a_omission', None))
        competing = [start, 'Risk ' * 1100, finish] * 2
        self.assertEqual(select(competing, 'synthetic'), ('multiple_substantive_spans', None))
