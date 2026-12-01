"""Fail-closed power gate regression checks; no CUDA work."""
import importlib.util
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('power_checkpoint', Path(__file__).parents[1]/'scripts/checkpoint_gpu_power_capped.py')
checkpoint = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checkpoint)


class PowerGateTests(unittest.TestCase):
    def sample(self, text):
        with patch.object(checkpoint.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, text)):
            return checkpoint.power_sample()

    def test_enforced_limit_required(self):
        self.assertEqual(self.sample('0, 100.00, 98.5, 55, 1100, 8192')['enforced_w'], 100)
        for text in ('0, 240, 98, 55, 1100, 8192', '0, 99, 98, 55, 1100, 8192',
                     '0, N/A, 98, 55, 1100, 8192', '',
                     '0, 100, 98, 55, 1100, 8192\n1, 100, 98, 55, 1100, 8192'):
            with self.subTest(text=text), self.assertRaises((ValueError, RuntimeError)):
                self.sample(text)

    def test_query_failure_stops(self):
        with patch.object(checkpoint.subprocess, 'run', side_effect=subprocess.CalledProcessError(1, 'nvidia-smi')):
            with self.assertRaises(subprocess.CalledProcessError):
                checkpoint.power_sample()
