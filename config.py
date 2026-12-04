"""Analysis parameters and configurable input and output directories."""

# %% Instrument response function
filter_order = 5
cutoff_frequency = 1.5 * 10**6  # Cutoff frequency of the filter (hz)
lower_amplitude_gate = 0.02
upper_amplitude_gate = 0.07
irf_half_window = 80
# %% Signal decomposition parameters
segment_length = 160
max_iterations = 30

sampling_interval = 56 * 10 ** -9
max_amplitude = 3 #(a.u.)
# %% Fitting and stopping criteria
# threshold_150=8.434717415934406e-05
# threshold_mixture=8.037702853720162e-05
# threshold_intralipid=0.00013886661638447994
fit_threshold =8.434717415934406e-05
delta_threshold: float = 1E-7
# Noise standard deviation from water measurements.
noise_std = 0.0006336088959402889

segment_overlap = 50

# %% Input and output directories
irf_calibration_dir = 'data/irf'
irf_import_dir = r'D:\PhD\Manuscript\Journals\07062024-need for speed\Manuscript\2026\Submission\Cytometry part A\FacsCanto-algorithm'
signal_data_dir = r'D:\PhD\Manuscript\Journals\07062024-need for speed\Manuscript\2026\Submission\Cytometry part A\FacsCanto-algorithm\3^-02'
analysis_dir = 'data/measurements'
