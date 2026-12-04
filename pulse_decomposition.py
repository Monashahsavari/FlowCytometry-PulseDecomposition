"""Iterative nonlinear fitting of overlapping pulses using an instrument response function."""

import numpy as np
from scipy.optimize import curve_fit


def segment_signal(signal, segment_length, segment_overlap):
    """Return full-length overlapping signal segments; omit an incomplete trailing segment."""
    segments = []
    start = 0
    while start + segment_length <= len(signal):
        segments.append(signal[start:start + segment_length])
        start += segment_length - segment_overlap
    return segments


def generate_shifted_irfs(x, shifts, num_shifts):
    """Generate shifted copies of the input using linear interpolation."""
    shifted_values = np.zeros((num_shifts, len(x)))
    for i, shift in enumerate(shifts):
        if i < num_shifts:
            shifted_values[i] = np.interp(np.arange(len(x)) + shift, np.arange(len(x)), x)
    return shifted_values


def fit_pulse_model(irf, data, initial_parameters, bounds, num_pulses):
    """Fit shifted, amplitude-scaled IRFs plus a constant background using bounded nonlinear least squares. Return fitted parameters and modeled signal, or two None values on ValueError."""
    def model(x, *params):
        pulse_parameters = params[:2*num_pulses]
        shifts = pulse_parameters[::2]
        amplitudes = pulse_parameters[1::2]
        shifted_values = generate_shifted_irfs(x, shifts, num_pulses)
        baseline = params[-1]
        reshaped_amplitudes = np.reshape(amplitudes, (num_pulses, 1))
        tiled_amplitudes = np.tile(reshaped_amplitudes, (1, len(irf)))
        return np.sum(tiled_amplitudes * shifted_values, axis=0) + baseline

    try:
        fitted_parameters, _ = curve_fit(model, irf, data, bounds=bounds, p0=initial_parameters, max_nfev=300000)
        fitted_model = model(irf, *fitted_parameters)
        return fitted_parameters, fitted_model
    except ValueError as e:
        print(f"ValueError: {e}")
        print("Initial Parameters:", initial_parameters)
        print("Bounds:", bounds)
        return None, None


def iterative_pulse_fitting(irf, data, fit_threshold, delta_threshold,
                  noise_std, max_amplitude, max_shift,
                  background, max_iterations):

    """Iteratively add pulses using residual maxima and the original stopping criteria. Return peak locations, amplitudes, fitted signal, background and stopping-criterion history."""
    data = data.astype(np.float64)
    irf = irf.astype(np.float64)

    num_pulses = 1
    residual_signal = data.copy()

    fitted_parameters = np.zeros(2 * max_iterations + 1)

    previous_fit_error = np.inf
    amplitude_threshold = 2 * noise_std
    fit_error_history = []

    while num_pulses <= max_iterations:

        # Define fitting bounds.
        lower_bounds = []
        upper_bounds = []


        for i in range(num_pulses):
            lower_bounds.extend([-max_shift, 0])
            upper_bounds.extend([max_shift, max_amplitude])

        lower_bounds.append(0)
        upper_bounds.append(1.5 * background)

        bounds = (lower_bounds, upper_bounds)

        # Initialize pulse and background parameters.
        initial_parameters = []


        for i in range(num_pulses):
            if num_pulses > 1 and i < num_pulses - 1:
                initial_parameters.extend(fitted_parameters[2*i:2*i+2])
            else:
                initial_shift = np.argmax(irf) - np.argmax(residual_signal)
                initial_amplitude = np.max(residual_signal)
                initial_parameters.extend([initial_shift, initial_amplitude])

        initial_parameters.append(fitted_parameters[-1])

        previous_fitted_parameters = fitted_parameters.copy()

        # Fit the current pulse model.
        current_fitted_parameters, fitted_model = fit_pulse_model(
            irf, data,
            initial_parameters,
            bounds = bounds,
            num_pulses = num_pulses
        )

        fitted_parameters[:2*num_pulses] = current_fitted_parameters[:-1]
        fitted_parameters[-1] = current_fitted_parameters[-1]

        # Evaluate the stopping criteria.
        epsilon = 1e-12
        current_fit_error = np.mean(
            ((data - fitted_model) ** 2) / (fitted_model + epsilon)
        )
        fit_error_history.append(current_fit_error)

        if current_fit_error > fit_threshold:
            improvement = previous_fit_error - current_fit_error

            if improvement > delta_threshold:
                previous_fit_error = current_fit_error
                residual_signal = data - fitted_model
                num_pulses += 1
            else:
                fitted_parameters = previous_fitted_parameters
                break
        else:
            break

    # Extract fitted peaks.
    pulse_parameters = fitted_parameters[:-1]
    background_fitted = fitted_parameters[-1]

    nonzero_indices = np.where(pulse_parameters[1::2] > 0)[0]

    peak_locations = pulse_parameters[::2][nonzero_indices]
    peak_amplitudes = pulse_parameters[1::2][nonzero_indices]

    # Retain amplitudes above twice the noise standard deviation.
    valid_indices = np.where(peak_amplitudes > amplitude_threshold)[0]
    filtered_locations = peak_locations[valid_indices]
    filtered_amplitudes = peak_amplitudes[valid_indices]

    return (
        np.argmax(irf) - filtered_locations,
        filtered_amplitudes,
        fitted_model,
        background_fitted,
        fit_error_history
    )


def decompose_pulses(irf, original_signal, segment_overlap,
                       fit_threshold, delta_threshold,
                       noise_std, max_amplitude,
                       background, max_iterations,
                       segment_length,
                       min_peak_distance = 2):

    """Fit overlapping segments, retain central-region peaks and remove nearby duplicates. Return global locations, amplitudes, concatenated model and data, and the last fitted background."""
    segment_locations = []
    peak_amplitudes = []
    model = []
    data = []

    step_size = segment_length
    segments = segment_signal(original_signal, step_size, segment_overlap)
    max_shift = segment_length / 2 + segment_overlap

    background_last = None

    for i, segment in enumerate(segments):

        locations = []
        amplitudes = []

        if (len(segment) == segment_length and
                not np.any(np.isinf(segment)) and
                np.std(segment) > noise_std * 1.5):

            result = iterative_pulse_fitting(
                irf, segment,
                fit_threshold, delta_threshold,
                noise_std, max_amplitude,
                max_shift, background,
                max_iterations
            )

            # Retain peaks in the central region of each segment.
            valid_idx = np.where(
                (result[0] < (segment_length - segment_overlap // 2)) &
                (result[0] >= (segment_overlap // 2))
            )

            locations = result[0][valid_idx] + i * (segment_length - segment_overlap)
            amplitudes = result[1][valid_idx]

            segment_model = result[2][segment_overlap // 2:len(segment) - segment_overlap // 2]
            segment_data = segment[segment_overlap // 2:len(segment) - segment_overlap // 2]

            background_last = result[3]

        else:
            segment_model = np.full(len(segment) - segment_overlap, np.nan)
            segment_data = np.full(len(segment) - segment_overlap, np.nan)

        segment_locations.append(locations)
        peak_amplitudes.append(amplitudes)
        model.append(segment_model)
        data.append(segment_data)

    # Remove nearby duplicate peaks, retaining the larger amplitude.
    all_locations = np.concatenate(segment_locations)
    all_amplitudes = np.concatenate(peak_amplitudes)

    if len(all_locations) > 1:

        sort_idx = np.argsort(all_locations)
        sorted_loc = all_locations[sort_idx]
        sorted_amp = all_amplitudes[sort_idx]

        keep = [0]

        for i in range(1, len(sorted_loc)):

            if abs(sorted_loc[i] - sorted_loc[keep[-1]]) < min_peak_distance:

                if sorted_amp[i] > sorted_amp[keep[-1]]:
                    keep[-1] = i
            else:
                keep.append(i)

        all_locations = sorted_loc[keep]
        all_amplitudes = sorted_amp[keep]

    return (
        all_locations,
        all_amplitudes,
        np.concatenate(model),
        np.concatenate(data),
        background_last
    )
