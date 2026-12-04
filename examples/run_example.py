"""Run the pulse decomposition algorithm on experimental data."""

import json
import sys
import os
import multiprocessing as mp
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

import scipy.io
import pandas as pd
import config as cfg
import signal_processing as sp


def main():
    source = ROOT / 'data/measurements/3^-3/20230512-0017_1.mat'
    signal = scipy.io.loadmat(source)['A'][:, 0]

    sample_count = len(signal)
    num_workers = 8
    part_size = sample_count // num_workers

    parts = [
        (
            i * part_size,
            (i + 1) * part_size if i < num_workers - 1
            else sample_count
        )
        for i in range(num_workers)
    ]

    print(f"Processing {sample_count:,} samples")

    with mp.Pool(num_workers) as pool:
        results = pool.starmap(
            sp.process_signal,
            [(signal, part) for part in parts]
        )

    peaks = pd.concat(
        [result[0] for result in results],
        ignore_index=True
    )

    duration = sample_count * cfg.sampling_interval
    count = int((peaks['Amplitude_model'] > 0.025).sum())

    result = {
        'samples': sample_count,
        'duration_s': duration,
        'detected_pulses': len(peaks),
        'pulses_above_0.025': count,
        'count_rate_above_0.025_per_s': count / duration,
        'reference_concentration_per_ml': 4.47e9 / 27,
    }

    print(json.dumps(result, indent=2))

    peaks.to_csv(
        ROOT / 'examples/example_peaks.csv',
        index=False
    )


if __name__ == '__main__':
    main()