# Overlapping pulse decomposition for flow cytometry

This repository contains a Python implementation of a pulse-fitting algorithm developed to resolve overlapping particle signals in flow cytometry and extend the maximum achievable count rate.

## Installation

Install the required Python packages:

```bash
pip install -r requirements.txt
```

The example was tested using Python 3.13.5. The tested dependency versions are provided in `requirements-tested.txt`.

## Repository structure

| File                     | Description                                |
| ------------------------ | ------------------------------------------ |
| `pulse_decomposition.py` | Iterative pulse fitting and decomposition  |
| `signal_processing.py`   | Signal loading and preprocessing           |
| `config.py`              | Analysis parameters and directory paths    |
| `instrument_response.py` | Experimental IRF determination             |
| `main.py`                | Parallel signal processing and data export |
| `count_rate_analysis.py` | Count rate calculation and summary         |
| `plotting.py`            | Plot formatting                            |

## Experimental example

The `data/` directory contains experimental signals and the corresponding IRF for a 150 nm polystyrene bead sample at a dilution factor of 3⁻³.

- Stock concentration: 4.47 × 10⁹ particles/mL
- Expected diluted concentration: 1.66 × 10⁸ particles/mL
- Total measurement duration: approximately 1 s
- Sampling interval: 56 ns

To run the example:

```bash
python examples/run_example.py
```

Reference results are provided in the `examples/` directory. To analyze the complete measurement, run `main.py` followed by `count_rate_analysis.py` using the supplied data and IRF.

##

## Data availability and citation

The associated experimental dataset is available on Figshare:

[https://doi.org/10.6084/m9.figshare.31145896](https://doi.org/10.6084/m9.figshare.31145896)

