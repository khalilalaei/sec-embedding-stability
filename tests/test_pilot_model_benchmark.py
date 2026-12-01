"""Offline corruption, coverage and aggregation checks; no inference."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
import numpy as np

scripts = Path(__file__).parents[1]/'scripts'
sys.path.insert(0, str(scripts))
try:
    spec = importlib.util.spec_from_file_location('pilot_model_benchmark', scripts/'benchmark_pilot_model_power_capped.py')
    runner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runner)
finally:
    sys.path.remove(str(scripts))


class PilotModelBenchmarkTests(unittest.TestCase):
    def test_pooling_schema_renames_preserve_semantics(self):
        for legacy, modern, dimension in [('cls_token', 'cls', 768), ('lasttoken', 'lasttoken', 1024)]:
            pinned = dict(word_embedding_dimension=dimension, **{'pooling_mode_'+legacy: True})
            runtime = dict(embedding_dimension=dimension, pooling_mode=modern, include_prompt=True)
            self.assertEqual(runner.canonical_pooling(pinned), runner.canonical_pooling(runtime))
            for change in (dict(pooling_mode='mean'), dict(include_prompt=False), dict(embedding_dimension=10),
                           dict(pooling_mode=[modern, 'mean'])):
                self.assertNotEqual(runner.canonical_pooling(pinned), runner.canonical_pooling(dict(runtime, **change)))

    def test_coverage_rejects_gap_overlap_and_missing_tail(self):
        runner.validate_coverage(dict(key='k', spans=[[0, 2], [2, 4]]), 'abcd', 'k')
        for spans in ([[0, 1], [2, 4]], [[0, 3], [2, 4]], [[0, 3]], [[1, 4]], []):
            with self.subTest(spans=spans), self.assertRaises(ValueError):
                runner.validate_coverage(dict(key='k', spans=spans), 'abcd', 'k')

    def test_resume_validation_and_aggregation(self):
        for dimension in (768, 1024):
            with self.subTest(dimension=dimension), tempfile.TemporaryDirectory() as directory:
                out = Path(directory)
                batches = []
                for index in range(3):
                    vector = np.zeros((1, dimension), dtype=np.float32)
                    vector[0, index % 2] = 1
                    path = out/f'batch_{index:04d}.npy'
                    np.save(path, vector)
                    batches.append(dict(index=index, file=path.name, tokens=10, sha256=runner.sha256(path)))
                runner.validate_batches(out, batches, [10]*3, dimension)
                actual = runner.aggregate(out, batches, dimension)
                expected = np.zeros((1, dimension), dtype=np.float64)
                expected[0, :2] = [2/np.sqrt(5), 1/np.sqrt(5)]
                np.testing.assert_allclose(actual, expected, atol=1e-14)
                self.assertEqual(actual.dtype, np.float64)
                with self.assertRaises(ValueError):
                    runner.validate_batches(out, batches, [11]*3, dimension)
                with self.assertRaises(ValueError):
                    runner.validate_batches(out, batches, [10]*3, dimension+1)
                (out/'batch_0000.npy').write_bytes(b'corrupt')
                with self.assertRaises(ValueError):
                    runner.validate_batches(out, batches, [10]*3, dimension)

    def test_invalid_vectors_and_unregistered_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            path = out/'batch_0000.npy'
            for value in (0, 2, float('nan'), float('inf')):
                np.save(path, np.full((1, 768), value, dtype=np.float32))
                row = dict(index=0, file=path.name, tokens=10, sha256=runner.sha256(path))
                with self.subTest(value=value), self.assertRaises(ValueError):
                    runner.validate_batches(out, [row], [10], 768)
            with self.assertRaises(ValueError):
                runner.validate_batches(out, [], [10], 768)
