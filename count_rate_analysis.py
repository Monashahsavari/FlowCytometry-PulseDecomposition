"""Summarize exported peak data and calculate event count rates."""

import pandas as pd
import signal_processing as sp
import os
import config as cfg
# %% Amplitude thresholds and initialization
lower_150_threshold = 0.025
lower_200_threshold = 1.25
lower_300_threshold = 0.3
results = {}

measurement_time = None


def read_excel_data(file_path, subfolder_name):
    """Read model data and measurement time into the module-level results dictionary."""
    global measurement_time
    try:
        model_df = pd.read_excel(file_path, sheet_name='Model Data')
        if 'Amplitude_model' in model_df.columns:
            amplitude_model = model_df['Amplitude_model'].tolist()
            results.setdefault(subfolder_name, {})['Amplitude_model'] = amplitude_model
            location_model = model_df['Location_model'].tolist()
            results.setdefault(subfolder_name, {})['Location_model'] = location_model

        metadata_df = pd.read_excel(file_path, sheet_name='Metadata')
        if 'Value' in metadata_df.columns:
            measurement_time = metadata_df['Value'].iloc[0]
            results.setdefault(subfolder_name, {})['Measurement_time(s)'] = measurement_time
    except Exception as e:
        print(f"Error reading {file_path}: {e}")

# %% Collect measurement workbooks
for root, dirs, files in os.walk(cfg.analysis_dir):
    for file in files:
        if file.endswith('.xlsx') or file.endswith('.xls'):
            file_path = os.path.join(root, file)
            subfolder_name = os.path.basename(root)
            read_excel_data(file_path, subfolder_name)

# Output workbook path.
output_excel_file = os.path.join(cfg.analysis_dir, 'summary.xlsx')

# %% Export combined peak data
with pd.ExcelWriter(output_excel_file) as writer:
    for subfolder, data in results.items():
        df = pd.DataFrame(data)
        df.to_excel(writer, sheet_name=subfolder, index=False)

print(f"Summary has been exported to {output_excel_file}")


# %% Calculate event count rates
xls = pd.ExcelFile(output_excel_file)

results = []

for sheet_name in xls.sheet_names:
    df = pd.read_excel(output_excel_file, sheet_name=sheet_name)

    total_count = len(df)

    total_measurement_time = df['Measurement_time(s)'].iloc[0]


    count_above_noise = len(df[df['Amplitude_model'] > lower_150_threshold])
    count_rate_above_noise = count_above_noise / total_measurement_time

    count_150 = len(df[(df['Amplitude_model'] >= lower_150_threshold) & (df['Amplitude_model'] <= lower_200_threshold)])
    count_rate_150 = count_150 / total_measurement_time

    result = {
        'dilution factor': sheet_name,
        'Measurement time (s)': total_measurement_time,
        'Count rate above noise (1/s)': count_rate_above_noise
    }

    results.append(result)
# Output workbook path.
output_excel_file_2 = os.path.join(cfg.analysis_dir, 'results_summary.xlsx')
result_df = pd.DataFrame(results)


result_df.to_excel(output_excel_file_2, index=False)

print(f"All results have been saved to {output_excel_file_2}")
