import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from run_historical_embeddings import chunks, load_checkpoint, save_checkpoint
from report_historical_stability import snapshots
from secstab.core import sha256


class HistoricalEmbeddingsTests(unittest.TestCase):
    def test_shared_spans_count_prefix_and_reject_corrupt_cache(self):
        def tokenizer(text, **kwargs):
            def ids(value):
                return list(range(len(value) + 2))
            return {'input_ids': ids(text) if isinstance(text, str) else [ids(part) for part in text]}

        specs = [dict(key='a', prefix='', max_length=20), dict(key='b', prefix='x ', max_length=20)]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plan, digest = chunks('aa bbb ccc', specs, [tokenizer, tokenizer], 10, root)
            self.assertEqual(plan['spans'], [(0, 3), (3, 7), (7, 10)])
            self.assertEqual(plan['token_counts']['b'], [7, 8, 7])
            self.assertEqual(chunks('aa bbb ccc', specs, [tokenizer, tokenizer], 10, root)[1], digest)
            path = next(root.glob('*.json'))
            path.write_text(path.read_text().replace('      8,', '      9,'), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Cached token counts changed'):
                chunks('aa bbb ccc', specs, [tokenizer, tokenizer], 10, root)

    def test_checkpoint_reopens_and_rejects_wrong_contract_and_vectors(self):
        vectors = np.eye(2, dtype=np.float32)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'filing.npz'
            save_checkpoint(path, dict(contract='arm', chunks=2), vectors)
            record, document = load_checkpoint(path, dict(contract='arm'), 2)
            np.testing.assert_allclose(document, [[2**-0.5, 2**-0.5]])
            with self.assertRaisesRegex(ValueError, 'contract differs'):
                load_checkpoint(path, dict(contract='wrong'), 2)
            with path.open('wb') as stream:
                np.savez(stream, chunks=vectors[::-1], document=document, record=json.dumps(record))
            with self.assertRaisesRegex(ValueError, 'Changed checkpoint arrays'):
                load_checkpoint(path, dict(contract='arm'), 2)

    def test_snapshots_ignore_non_august_and_check_issuer_accession(self):
        qa_row = dict(ticker='CAT', accession='first', candidate_sha256='text-hash')
        assignments = []
        for year in range(2016, 2024):
            assignments.extend(dict(
                qa_row, formation_close_date=f'{year}-{month}-28', proposed_eligibility_close='2016-01-01',
                availability_approved=False, financial_use_eligible=False) for month in ('08', '09'))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            filename = 'conditional_monthly_assignments.json'

            def save():
                path = root / filename
                path.write_text(json.dumps(assignments), encoding='utf-8')
                (root / 'receipt.json').write_text(json.dumps(dict(
                    audit_receipt_sha256='qa', output_hashes={filename: sha256(path)})), encoding='utf-8')

            with patch('report_historical_stability.INDEX', root):
                save()
                selected = snapshots([qa_row], 'qa')
                self.assertEqual(list(selected), [f'{year}-08-28' for year in range(2016, 2024)])
                self.assertEqual(selected['2016-08-28']['CAT']['accession'], 'first')
                assignments[0]['ticker'] = 'DE'
                save()
                with self.assertRaisesRegex(ValueError, 'identity or candidate hash'):
                    snapshots([qa_row], 'qa')
