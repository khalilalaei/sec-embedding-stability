"""Synthetic tests of gates; no claim of human review of real documents."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from secstab.corpus_qa import inspect_primary, minimum_batch, qa_decision, review_index, targeted_review_complete
from secstab.extraction import extract


def sample(accession, strata, target=False):
    return dict(accession=accession, strata=strata, filing_date='2020-01-01', targeted_pending=target)


class SamplingQATests(unittest.TestCase):
    def test_minimum_cover_is_not_greedy_or_arbitrary_and_is_stable(self):
        rows = [sample('a', ['issuer:A', 'year:1']), sample('b', ['issuer:B', 'year:2']),
                sample('c', ['issuer:A', 'issuer:B']), sample('d', ['year:1', 'year:2'])]
        selected, missing = minimum_batch(rows, set())
        self.assertEqual([r['accession'] for r in selected], ['a', 'b'])
        self.assertEqual(len(missing), 4)
        self.assertEqual([r['accession'] for r in minimum_batch(list(reversed(rows)), set())[0]], ['a', 'b'])

    def test_targeted_case_is_required_despite_covered_strata(self):
        rows = [sample('target', ['issuer:A'], True)]
        selected, missing = minimum_batch(rows, {'issuer:A'})
        self.assertEqual([r['accession'] for r in selected], ['target'])
        self.assertEqual(missing, [])

    def test_recorded_coverage_reduces_additional_work(self):
        rows = [sample('a', ['a']), sample('b', ['b'])]
        self.assertEqual([r['accession'] for r in minimum_batch(rows, {'a'})[0]], ['b'])
        self.assertEqual(minimum_batch(rows, {'a', 'b'}), ([], []))

    def test_minimum_batch_balances_issuers_before_accession_ties(self):
        rows = [dict(sample('a',['year:1']), cik='A'), dict(sample('b',['year:2']), cik='A'),
                dict(sample('c',['year:1']), cik='B'), dict(sample('d',['year:2']), cik='B')]
        selected, _ = minimum_batch(rows, set())
        self.assertEqual([r['accession'] for r in selected], ['a','d'])

    def test_reported_defect_quarantines_class_without_counting_as_review(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root/'defect.json').write_text(json.dumps(dict(decision='defect_reported', reviewer='Test', reviewed_on='2026-11-22', scope='Missing paragraph', affected_method_classes=['cleanup:page'])))
            reviews, _, defects = review_index(root, {'human_review_records':['defect.json']})
            self.assertEqual(reviews, {})
            self.assertEqual(defects, {'cleanup:page'})

    def test_character_conversion_sample_credit_requires_explicit_record(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            record = dict(reviewer='Test', reviewer_role='author', reviewed_on='2026-11-22', decision='no_issues_reported', scope='source evidence', sample_evidence_scope='source_evidence_packet', entries=[dict(accession='a', candidate_sha256='t', source_map_sha256='m')])
            (root/'review.json').write_text(json.dumps(record))
            reviews, _, _ = review_index(root, {'human_review_records':['review.json']})
            self.assertFalse(reviews['a'][0]['character_conversion_checked'])
            record['character_conversion_checked'] = True
            (root/'review.json').write_text(json.dumps(record))
            reviews, _, _ = review_index(root, {'human_review_records':['review.json']})
            self.assertTrue(reviews['a'][0]['character_conversion_checked'])

    def test_general_packet_statement_cannot_resolve_targeted_boundary_anomaly(self):
        self.assertFalse(targeted_review_complete([dict(kind='source_evidence_packet')]))
        self.assertTrue(targeted_review_complete([dict(kind='boundary_cleanup')]))
        self.assertTrue(targeted_review_complete([dict(kind='source_evidence_packet', targeted_boundary_cleanup_checked=True)]))

    def test_auto_pass_never_bypasses_missing_sample_or_financial_gate(self):
        row = dict(method_classes=['extractor:v2'], human_reviews=[], errors=[], policy_exclusions=[])
        self.assertFalse(qa_decision(row, False, [])['text_qa_included'])
        qualified = qa_decision(row, True, [])
        self.assertTrue(qualified['text_qa_included'])
        self.assertEqual(qualified['review_label'], 'automated_only')
        self.assertFalse(qualified['financial_use_eligible'])

    def test_exclusions_failures_and_quarantine_override_complete_sample(self):
        base = dict(method_classes=['cleanup:page'], human_reviews=[{}], errors=[], policy_exclusions=[])
        for changed in ({'errors': ['bad hash']}, {'policy_exclusions': ['XOM']}, {'targeted_pending': True}):
            self.assertFalse(qa_decision(dict(base, **changed), True, [])['text_qa_included'])
        self.assertFalse(qa_decision(base, True, ['cleanup:page'])['text_qa_included'])
        self.assertEqual(qa_decision(base, True, [])['review_label'], 'individually_reviewed_scoped')

    def test_reconstruction_rejects_altered_text_and_cleanup_maps(self):
        raw = ('<html><body><p>Item 1A. Risk Factors</p>' +
               '<p>Material risks affect operating performance and cash flows.</p>' * 110 +
               '<p>14</p><p>Item 1B. Unresolved Staff Comments</p><p>None.</p></body></html>').encode()
        text, mapping = extract(raw)
        inspect_primary(raw, text, mapping)
        with self.assertRaisesRegex(ValueError, 'text_mismatch'):
            inspect_primary(raw, text + 'invented', mapping)
        changed = copy.deepcopy(mapping); changed['removed_lines'][0]['text'] = '15'
        with self.assertRaisesRegex(ValueError, 'map_mismatch'):
            inspect_primary(raw, text, changed)


if __name__ == '__main__':
    unittest.main()
