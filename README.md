# JV Curve Analyzer

Software for analyzing J-V (Current-Voltage) curves from solar cell measurements.

## Installation

```bash
cd software
pip install -e .
```

## Quick Start

### Test Run

A test script is provided to help you get started:

```bash
# Edit test_run.py to update file paths, then run:
python test_run.py
```

Or use the simple example:

```python
from jv_analyzer import run_full_pipeline

results = run_full_pipeline(
    files={
        "0.1": "path/to/0.1sun.xlsx",
        "0.5": "path/to/0.5sun.xlsx",
        "1": "path/to/1sun.xlsx",
        "dark": "path/to/dark.xlsx"  # Optional
    },
    area_cm2=0.42,
    temp_K=298.15,
    thickness_cm=1.0,
    one_sun_intensity="1",
    save_dir="./output"  # Base directory where output folders will be created
)

# Access results
print(f"n_id: {results['n_id']}")
print(f"J0: {results['J0_mAcm2']} mA/cm²")
print(f"Voc: {results['Voc_1sun_V']} V")
print(f"Output directory: {results['output_directory']}")
```

## Output Structure

Each run creates a new timestamped folder (e.g., `jv_analysis_20250115_143022/`) containing:

- **Plots** (PNG files):
  - `combined_iv_curves.png` - All IV curves together
  - `global_fit_lnJgen_vs_Voc.png` - Linear fit plot
  - `nonlinear_diode_fit.png` - Nonlinear diode fit plot
  - `1sun_iv_with_parameters.png` - 1-sun curve with parameters
  - `dark_jv_fit_Rp.png` - Dark JV fit (if dark file provided)
  - `dark_jv_full_fit.png` - Full 4-parameter fit (if dark file provided)

- **Results**:
  - `results.json` - All analysis results in JSON format
  - `execution_log.txt` - Detailed execution log of each step

## Features

- Automatic timestamped output folders for each run
- Comprehensive execution logging
- JSON export of all results
- Step-by-step progress tracking
- Error handling with detailed error messages

## Structure

- `constants.py` - Physical constants
- `config.py` - Configuration dataclass
- `io.py` - Excel file reading
- `features.py` - Feature extraction (Voc, Jgen, slope)
- `fitting.py` - Fitting functions
- `calculations.py` - Resistance calculations
- `plotting.py` - Visualization functions
- `pipeline.py` - Main pipeline orchestrator

## Test Files

- `test_run.py` - Full test script with all files
- `test_run_simple.py` - Minimal example
