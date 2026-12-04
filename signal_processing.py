"""Signal loading, preprocessing, IRF estimation and batch processing helpers."""

import os
import scipy.io
from scipy.signal import butter, filtfilt
from scipy.optimize import curve_fit
import pulse_decomposition as pd_model
import pandas as pd
from skimage import restoration
import config as cfg
import numpy as np
from scipy.signal import find_peaks
import math


# %% Signal loading


def load_mat_files(folder_path):
    """Load column zero of A from MAT files, replace infinities, concatenate signals and return the last Tinterval."""
    signal = []
    for file_name in os.listdir(folder_path):
        if file_name.endswith('.mat'):
            mat_data = scipy.io.loadmat(os.path.join(folder_path, file_name))

            if 'A' in mat_data:
                print(file_name)
                signal.append(replace_inf_with_neighbors(mat_data['A'][:, 0]))
            else:
                print(f"'data' key not found in {file_name}")

    signal = np.concatenate(signal, axis=0)
    return signal, mat_data['Tinterval']


def load_files(folder_path):
    """Load and concatenate column zero of A from MAT files without replacing infinities; return the last Tinterval."""
    signal = []
    for file_name in os.listdir(folder_path):
        if file_name.endswith('.mat'):
            mat_data = scipy.io.loadmat(os.path.join(folder_path, file_name))

            if 'A' in mat_data:
                print(file_name)
                signal.append(mat_data['A'][:, 0])
            else:
                print(f"'data' key not found in {file_name}")

    signal = np.concatenate(signal, axis=0)
    return signal, mat_data['Tinterval']


def gaussian(x, amplitude, mean, stddev):
    """Evaluate a Gaussian with the supplied amplitude, mean and standard deviation."""
    return amplitude * np.exp(-(x - mean)**2 / (2 * stddev**2))


def detect_peaks(filtered_data, data, threshold=0, peak_width=1):
    """Detect strict local maxima in the filtered signal and return their indices and original amplitudes."""
    peaks = []
    for i in range(peak_width, len(filtered_data) - peak_width):
        if filtered_data[i] > threshold:
            is_peak = True
            for j in range(1, peak_width + 1):
                if filtered_data[i] <= filtered_data[i - j] or filtered_data[i] <= filtered_data[i + j]:
                    is_peak = False
                    break
            if is_peak:
                peaks.append((i, data[i]))
    return peaks


def replace_inf_with_neighbors(arr):
    """Replace infinite values in place using neighboring non-infinite values."""
    for i in range(len(arr)):
        if np.isinf(arr[i]):
            left_index = i - 1
            right_index = i + 1
            while left_index >= 0 and np.isinf(arr[left_index]):
                left_index -= 1
            while right_index < len(arr) and np.isinf(arr[right_index]):
                right_index += 1

            if left_index >= 0 and right_index < len(arr):
                arr[i] = (arr[left_index] + arr[right_index]) / 2
            elif left_index >= 0:
                arr[i] = arr[left_index]
            elif right_index < len(arr):
                arr[i] = arr[right_index]
    return arr


def butterworth_lowpass_filter(data, cutoff_frequency, sampling_frequency, filter_order):
    """Apply a Butterworth low-pass filter with forward-backward filtering."""
    nyquist_frequency = 0.5 * sampling_frequency
    normal_cutoff = cutoff_frequency / nyquist_frequency
    b, a = butter(filter_order, normal_cutoff, btype='low', analog=False)
    padlen = min(len(data) - 1, 3 * max(len(a), len(b)))
    y = filtfilt(b, a, data, padlen=padlen)
    return y


def normalize_signal(signal):
    """Divide the signal by its maximum."""
    return signal / np.max(signal)


def baseline_correction(signal):
    """Subtract the line joining the first and last signal values."""
    line = np.linspace(signal[0], signal[-1], len(signal))
    return signal - line


def find_integer_bounds(float_num):
    """Return floor and ceiling indices, increasing the upper index for integer inputs."""
    lower_bound = math.floor(float_num)
    upper_bound = math.ceil(float_num)

    if lower_bound == upper_bound:
        upper_bound += 1
    return lower_bound, upper_bound


# %% Instrument response function estimation


def estimate_irf(signal, detected_peaks, lower_amplitude_gate, upper_amplitude_gate, window_size):
    """Estimate the normalized IRF from amplitude-gated peak windows."""
    signal = baseline_correction(signal)
    gated_peaks = detected_peaks[(detected_peaks['Amplitude'] >= lower_amplitude_gate) &
                                    (detected_peaks['Amplitude'] <= upper_amplitude_gate)]

    df_detected_peaks_filtered = detected_peaks.loc[gated_peaks.index]
    summed_windows = np.zeros(window_size * 2)
    num_events = len(df_detected_peaks_filtered['Location'])
    print(f'number of included events is {num_events}')
    for peak_location in df_detected_peaks_filtered['Location']:
        if peak_location > window_size and peak_location < len(signal) - window_size:
            lower, upper = find_integer_bounds(peak_location)
            start_index = lower - window_size + 1
            end_index = upper + window_size
            window_data = normalize_signal(signal[start_index:end_index])
            summed_windows = window_data + summed_windows
    # Baseline-correct and normalize the averaged IRF.
    irf = normalize_signal(baseline_correction(summed_windows / num_events))
    return irf


def process_signal(data, signal_range):
    """Fit a signal slice using the saved IRF and return two references to the same peak table."""
    irf = np.array(pd.read_excel(os.path.join(cfg.irf_import_dir, "IRF.xlsx"))).flatten()
    fitting_irf = irf
    signal = data[signal_range[0]:signal_range[1]]
    background = 0.007538072  # Measured signal background of water measurement
    detected_peaks_model = pd_model.decompose_pulses(fitting_irf, signal, cfg.segment_overlap, cfg.fit_threshold, cfg.delta_threshold,
                                                  cfg.noise_std, cfg.max_amplitude, background, cfg.max_iterations,
                                                  cfg.segment_length)
    fitted_peaks_df = pd.DataFrame(
        {'Location_model': detected_peaks_model[0] + signal_range[0], 'Amplitude_model': detected_peaks_model[1], 'base_model': detected_peaks_model[4]})
    return fitted_peaks_df, fitted_peaks_df
