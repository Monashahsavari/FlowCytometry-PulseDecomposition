
"""Run batch pulse decomposition using eight parallel workers."""

import multiprocessing
import signal_processing as sp
import time
import config as cfg
import pandas as pd
import matplotlib.pyplot as plt
import os


if __name__ == '__main__':

    print("Starting pulse decomposition...")
    print(f"Measurement directory: {cfg.signal_data_dir}")

    if not os.path.isdir(cfg.signal_data_dir):
        raise FileNotFoundError(
            f"Invalid measurement directory: {cfg.signal_data_dir}"
        )

    processed_folders = 0

    # Process each directory containing MAT files.
    for subdir, _, files in os.walk(cfg.signal_data_dir):

        if not any(file.lower().endswith('.mat') for file in files):
            continue

        print(f"\nProcessing: {subdir}")

        folder_name = os.path.basename(subdir)
        data = sp.load_files(subdir)[0][:]

        print(f"Number of signal samples: {len(data)}")

        # Divide the signal into eight parts for parallel processing.
        num_parts = 8
        part_size = len(data) // num_parts

        signal_parts = [
            (i * part_size, (i + 1) * part_size)
            for i in range(num_parts)
        ]

        signal_parts[-1] = (signal_parts[-1][0], len(data))

        print(f"Signal partitions: {signal_parts}")

        start_time = time.time()

        with multiprocessing.Pool(processes=8) as pool:
            results = pool.starmap(
                sp.process_signal,
                [(data, signal_range) for signal_range in signal_parts]
            )

        end_time = time.time()
        execution_time = end_time - start_time

        # Combine peak tables and calculate measurement duration.
        combined_peaks_df = pd.concat(
            [res[0] for res in results if res[0] is not None]
        )

        measurement_time = len(data) * cfg.sampling_interval

        # Export peak data and measurement metadata.
        metadata = pd.DataFrame({
            'Metadata': [
                'Measurement_time(s)',
                'Rate of Detected Peaks (Model)(1/s)'
            ],
            'Value': [
                measurement_time,
                len(combined_peaks_df) / measurement_time
            ]
        })

        excel_file_path = os.path.join(
            subdir, f"{folder_name}_data.xlsx"
        )

        with pd.ExcelWriter(excel_file_path) as writer:
            metadata.to_excel(
                writer, sheet_name='Metadata', index=False
            )
            combined_peaks_df.to_excel(
                writer, sheet_name='Model Data', index=False
            )

        # Plot the amplitude distribution.
        plt.hist(
            combined_peaks_df['Amplitude_model'],
            histtype='step',
            range=(0, 0.3),
            bins=100,
            color='navy',
            linewidth=3,
            label='Model'
        )

        plt.xlabel('Amplitude')
        plt.ylabel('Frequency')
        plt.legend(fontsize=12, frameon=False)

        plot_path = os.path.join(subdir, 'histogram_signal.png')
        plt.savefig(plot_path)

        print(f"Measurement duration: {measurement_time:.6f} s")
        print(f"Detected pulses: {len(combined_peaks_df)}")
        print(f"Execution time: {execution_time:.2f} s")
        print(f"Results saved to: {excel_file_path}")
        print(f"Histogram saved to: {plot_path}")

        processed_folders += 1

        plt.show()
        plt.close()

    if processed_folders == 0:
        print("No MAT files found in the measurement directory.")
    else:
        print(f"\nCompleted processing {processed_folders} measurement folder(s).")
