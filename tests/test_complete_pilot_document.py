"""Document aggregation uses equal normalized chunk weights, with no CUDA work."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
import numpy as np

spec = importlib.util.spec_from_file_location('complete_document', Path(__file__).parents[1]/'scripts/complete_pilot_document_power_capped.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class DocumentAggregationTests(unittest.TestCase):
    def test_equal_mean_then_normalize(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            rows = []
            for index in range(3):
                vector = np.zeros((1, 768), dtype=np.float32)
                vector[0, index % 2] = 1
                name = f'{index}.npy'
                np.save(out/name, vector)
                rows.append(dict(file=name))
            actual = runner.aggregate_vectors(out, rows)
            expected = np.zeros((1, 768), dtype=np.float32)
            expected[0, :2] = [2/np.sqrt(5), 1/np.sqrt(5)]
            np.testing.assert_allclose(actual, expected, atol=1e-7)
            self.assertEqual(actual.dtype, np.float32)

    def test_wrong_dimension_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            np.save(out/'bad.npy', np.ones((1, 4), dtype=np.float32))
            with self.assertRaises(ValueError):
                runner.aggregate_vectors(out, [dict(file='bad.npy')])
