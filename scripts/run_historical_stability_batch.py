"""Sequential provisional historical GPU arms and reports; run from repo root."""
import argparse
from pathlib import Path
import subprocess
import sys

from run_historical_embeddings import DIMENSIONS, OUTPUT


def run(script, *args, check=True):
    return subprocess.run([sys.executable, str(Path(__file__).with_name(script)), *args], check=check).returncode


def encode(model, budget, *args, check=True):
    folder = OUTPUT / f'{model}_{budget}'
    resume = ('--resume',) if folder.exists() else ()
    return run('run_historical_embeddings.py', '--model', model, '--budget', str(budget),
               *resume, *args, check=check)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    if OUTPUT.exists() and not args.resume:
        parser.error('Preserve existing output; inspect and use --resume')
    # A fresh process verifies the first completed filing without loading the model.
    if not any((OUTPUT / 'e5_192').glob('*.npz')):
        encode('e5', 192, '--limit', '1')
    encode('e5', 192, '--limit', '1')
    failures = []
    for budget in (192, 320):
        for model in DIMENSIONS:
            if encode(model, budget, check=False):
                failures.append(f'{model}/{budget}')
            if budget == 320 or model == 'qwen':
                if run('report_historical_stability.py', check=False):
                    failures.append(f'report after {model}/{budget}')
    if failures:
        raise SystemExit('Incomplete stages: ' + ', '.join(failures))


if __name__ == '__main__':
    main()
