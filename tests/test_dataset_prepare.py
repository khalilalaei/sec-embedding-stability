import unittest
from secstab.dataset_prepare import acceptance_anchor, latest_conditional, mapping_coverage


class ConditionalPreparationTests(unittest.TestCase):
    def test_dated_mapping_requires_no_gaps_overlaps_or_security_switch(self):
        dates = ['2020-01-02','2020-01-03']
        self.assertEqual(mapping_coverage('1:2020-01-01:2020-01-02;1:2020-01-03:2020-01-04', dates),(True,'1'))
        self.assertFalse(mapping_coverage('1:2020-01-01:2020-01-02', dates)[0])
        self.assertFalse(mapping_coverage('1:2020-01-01:2020-01-04;1:2020-01-03:2020-01-04', dates)[0])
        self.assertFalse(mapping_coverage('1:2020-01-01:2020-01-02;2:2020-01-03:2020-01-04', dates)[0])

    def test_after_close_acceptance_waits_to_next_local_date_close(self):
        self.assertEqual(acceptance_anchor('20150224160418', '2015-02-24T21:04:18Z', ['2015-02-24','2015-02-25','2015-02-26']), '2015-02-25')

    def test_weekend_and_summer_offset(self):
        self.assertEqual(acceptance_anchor('20200703120000', '2020-07-03T16:00:00Z', ['2020-07-02','2020-07-06']), '2020-07-06')

    def test_conflicts_naive_and_dst_ambiguity_fail(self):
        for clock, api in [('20150224160418', '2015-02-24T16:04:18Z'), ('20150224160418', '2015-02-24T21:04:18'), ('20261101013000','2026-11-01T05:30:00Z'), ('20260308023000','2026-03-08T07:30:00Z')]:
            with self.assertRaises(ValueError):
                acceptance_anchor(clock, api, ['2026-11-02'])

    def test_latest_filing_never_backfills_or_selects_exclusions(self):
        def filing(accession, date, excluded=False):
            return dict(accession=accession, proposed_eligibility_close=date, acceptance_api=date + 'T00:00:00Z', policy_exclusions=['XOM'] if excluded else [], errors=[])
        rows = [filing('old','2020-01-02'),filing('future','2020-02-03'),filing('excluded','2020-01-20',True)]
        self.assertIsNone(latest_conditional(rows,'2020-01-01'))
        self.assertEqual(latest_conditional(rows,'2020-01-31')['accession'],'old')
        self.assertEqual(latest_conditional(rows,'2020-02-03')['accession'],'future')


if __name__ == '__main__':
    unittest.main()
