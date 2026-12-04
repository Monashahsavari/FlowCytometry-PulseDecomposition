"""Estimate the instrument response function (IRF) from measured pulses."""

import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
import signal_processing as sp
import config as cfg
import plotting as plot_utils
import os

from scipy.optimize import curve_fit


# %% Load data

data = sp.load_mat_files(cfg.irf_calibration_dir)

signal = data[0]
sampling_interval = data[1]
sampling_frequency = 1 / sampling_interval[0][0]

time = np.arange(
    0,
    len(signal) * sampling_interval * 1e+6,
    sampling_interval * 1e+6
)


# %% Background correction and initial noise estimate

background = np.median(signal)
corrected_signal = signal - background
noise = 4 * np.std(corrected_signal)

# %% Signal filtering and noise estimation

filtered_signal = sp.butterworth_lowpass_filter(
    corrected_signal,
    cfg.cutoff_frequency,
    sampling_frequency,
    cfg.filter_order
)

entries, bin_edges = np.histogram(
    corrected_signal,
    bins = 150,
    range = (-0.02, 0.02)
)

initial_guess = [2e+6, 0, 0.002]

fit_parameters, fit_covariance = curve_fit(
    sp.gaussian,
    bin_edges[:-1],
    entries,
    p0 = initial_guess
)

noise = 4 * fit_parameters[2]

# %% Peak detection

detected_peaks = sp.detect_peaks(
    filtered_signal,
    corrected_signal,
    threshold = 10 * noise
)

df_detected_peaks = pd.DataFrame(
    detected_peaks,
    columns = ['Location', 'Amplitude']
)


# %% Distribution of detected peak amplitudes

plt.figure(figsize=(12, 10))

plt.hist(
    df_detected_peaks['Amplitude'].values,
    range = (0, 0.4),
    bins = 100
)

plt.show()


# %% Instrument response function calculation

irf = sp.estimate_irf(
    corrected_signal,
    df_detected_peaks,
    cfg.lower_amplitude_gate,
    cfg.upper_amplitude_gate,
    window_size = cfg.irf_half_window
)

x = np.arange(
    0,
    cfg.irf_half_window * 2,
    1
)


# %% Gaussian fitting of the instrument response function

guess = (1, cfg.irf_half_window, 10)

fit_parameters, fit_covariance = curve_fit(
    sp.gaussian,
    x,
    irf,
    p0 = guess
)


# %% Comparison of the IRF and Gaussian fit

fig, axs = plt.subplots(
    1, 1,
    figsize = (12, 10)
)

plot_utils.format_axis(
    fig,
    axs,
    'Time/time interval',
    'Normalized intensity',
    0, 160,
    -0.1, 1.1,
    6, 6,
    log_y = False,
    fontsize = 26,
    scientific_y = False
)

axs.plot(
    x,
    sp.gaussian(x, *fit_parameters),
    color = 'crimson',
    linewidth = 3,
    label = 'Gaussian function'
)

axs.plot(
    x,
    irf,
    color = 'navy',
    linewidth = 3,
    label = 'IRF'
)

axs.legend(
    loc = 'upper right',
    bbox_to_anchor = (1, 1)
)

plot_path = os.path.join(
    cfg.irf_calibration_dir,
    'comparing_instrument_function.png'
)

plt.savefig(plot_path, bbox_inches='tight')
plt.show()


# %% Export the instrument response function

pd.DataFrame({
    'IRF': irf
}).to_excel(
    os.path.join(cfg.irf_calibration_dir, 'IRF.xlsx'),
    index = False
)
