# JV Curve Analyzer - User Manual

## Table of Contents
1. [Introduction](#introduction)
2. [Installation](#installation)
3. [Quick Start](#quick-start)
4. [Input Requirements](#input-requirements)
5. [Usage Guide](#usage-guide)
6. [Understanding the Output](#understanding-the-output)
7. [Parameters Explained](#parameters-explained)
8. [Troubleshooting](#troubleshooting)
9. [Best Practices](#best-practices)
10. [Examples](#examples)

---

## 1. Introduction

### What is JV Curve Analyzer?

JV Curve Analyzer is a Python software tool that automatically extracts key electrical parameters from solar cell measurements. It analyzes Current-Voltage (J-V) curves measured at different light intensities to determine:

- **Voc** - Open-circuit voltage
- **Jgen** - Generation current density
- **n_id** - Ideality factor
- **J0** - Dark saturation current
- **Rs** - Series resistance
- **Rp** - Parallel (shunt) resistance
- **σ** - Conductivity

### What Does It Do?

The software:
1. Reads J-V data from Excel files (multiple light intensities)
2. Extracts key features (Voc, Jgen) from each curve
3. Fits diode equations to determine device parameters
4. Calculates series and parallel resistances
5. Generates diagnostic plots
6. Saves all results in organized output folders

---

## 2. Installation

### Prerequisites

- Python 3.7 or higher
- pip (Python package manager)

### Step-by-Step Installation

1. **Navigate to the software directory:**
   ```bash
   cd /path/to/software
   ```

2. **Install the package in editable mode:**
   ```bash
   pip install -e .
   ```
   
   This installs the software and all required dependencies.

3. **Verify installation:**
   ```python
   python -c "from jv_analyzer import run_full_pipeline; print('Installation successful!')"
   ```

### Required Dependencies

The software automatically installs:
- numpy (≥1.20.0)
- pandas (≥1.3.0)
- matplotlib (≥3.3.0)
- scipy (≥1.7.0)
- openpyxl (≥3.0.0)

---

## 3. Quick Start

### Minimal Example

```python
from jv_analyzer import run_full_pipeline

results = run_full_pipeline(
    files={
        "0.5": "path/to/0.5sun.xlsx",
        "1": "path/to/1sun.xlsx",
        "dark": "path/to/dark.xlsx"  # Optional
    },
    area_cm2=0.42,
    temp_K=298.15,
    thickness_cm=1.0,
    one_sun_intensity="1",
    save_dir="./output"
)

print(f"n_id = {results['n_id']:.4f}")
print(f"J0 = {results['J0_mAcm2']:.4e} mA/cm²")
```

### Using the Test Script

1. **Edit `test_run.py`** to update file paths:
   ```python
   BASE_DATA_DIR = "/path/to/your/data"
   files = {
       "0.1": os.path.join(BASE_DATA_DIR, "100/EW152.xlsx"),
       "1": os.path.join(BASE_DATA_DIR, "1000/EW152.xlsx"),
       # ... add more files
   }
   ```

2. **Run the test:**
   ```bash
   python test_run.py
   ```

---

## 4. Input Requirements

### Excel File Format

Your Excel files should contain:
- **Two columns**: Voltage (V) and Current (A)
- **Numeric data**: At least 10 consecutive numeric rows
- **Optional metadata**: Sample name, measurement date, cell identifier (in header rows)

**Example Excel structure:**
```
Sample: EW152
Measured: 2025-01-15
Selected Cell: A1

Voltage (V)    Current (A)
-1.0          -0.001
-0.9          -0.0008
...
```

### File Organization

Organize your files by light intensity:
```
data/
├── 100/          (0.1 sun)
│   └── EW152.xlsx
├── 500/          (0.5 sun)
│   └── EW152.xlsx
├── 1000/         (1 sun)
│   └── EW152.xlsx
└── Dark/
    └── EW152.xlsx
```

### Required Parameters

| Parameter | Description | Units | Example |
|-----------|-------------|--------|---------|
| `area_cm2` | Device active area | cm² | 0.42 |
| `temp_K` | Measurement temperature | Kelvin | 298.15 (25°C) |
| `thickness_cm` | Device thickness | cm | 1.0 |
| `one_sun_intensity` | Which intensity is 1-sun | string | "1" |

### Files Dictionary

The `files` parameter is a dictionary mapping intensity labels to file paths:

```python
files = {
    "0.1": "path/to/0.1sun.xlsx",    # 0.1 sun measurement
    "0.5": "path/to/0.5sun.xlsx",    # 0.5 sun measurement
    "1": "path/to/1sun.xlsx",        # 1 sun (reference)
    "1.2": "path/to/1.2sun.xlsx",    # 1.2 sun measurement
    "dark": "path/to/dark.xlsx"      # Dark measurement (optional)
}
```

**Important Notes:**
- Intensity labels can be any string (e.g., "0.1", "0.5", "1")
- At least 2 light intensity files are required (excluding dark)
- Dark file is optional but recommended for complete analysis
- The "1" intensity is typically used as the 1-sun reference

---

## 5. Usage Guide

### Basic Usage

```python
from jv_analyzer import run_full_pipeline

# Define your files
files = {
    "0.1": "/data/100/EW152.xlsx",
    "0.5": "/data/500/EW152.xlsx",
    "1": "/data/1000/EW152.xlsx",
    "dark": "/data/Dark/EW152.xlsx"
}

# Run analysis
results = run_full_pipeline(
    files=files,
    area_cm2=0.42,           # Your device area
    temp_K=298.15,           # Room temperature (25°C)
    thickness_cm=1.0,        # Your device thickness
    one_sun_intensity="1",   # Which file is 1-sun
    save_dir="./results"     # Where to save outputs
)
```

### Advanced Usage

#### Custom Sheet Selection

If your Excel files have multiple sheets:

```python
results = run_full_pipeline(
    files=files,
    area_cm2=0.42,
    temp_K=298.15,
    thickness_cm=1.0,
    sheet_name="Sheet2",  # Specify sheet name or index
    one_sun_intensity="1",
    save_dir="./results"
)
```

#### Auto-Select 1-Sun Intensity

If you don't specify `one_sun_intensity`, the software automatically selects the curve closest to the median Voc:

```python
results = run_full_pipeline(
    files=files,
    area_cm2=0.42,
    temp_K=298.15,
    thickness_cm=1.0,
    # one_sun_intensity not specified - will auto-select
    save_dir="./results"
)
```

### Accessing Results

After running the pipeline, access results from the returned dictionary:

```python
# Basic parameters
n_id = results['n_id']                    # Ideality factor
J0 = results['J0_mAcm2']                  # Dark saturation current (mA/cm²)
Voc = results['Voc_1sun_V']               # Open-circuit voltage (V)
Jgen = results['Jgen_1sun_mAcm2']         # Generation current (mA/cm²)

# Series resistance (if calculated)
if results.get('series_resistance_from_slope_nid'):
    Rs = results['series_resistance_from_slope_nid']['Rs_int_from_slope_nid_Ohm']
    sigma = results['series_resistance_from_slope_nid']['sigma_from_slope_nid_S_per_cm']

# Parallel resistance (if dark file provided)
if results.get('Rp_fit_results'):
    Rp = results['Rp_fit_results']['Rp_Ohm']

# Full dark fit (if dark file provided)
if results.get('full_dark_fit_results'):
    full_fit = results['full_dark_fit_results']
    J0_full = full_fit['J0_full_fit_mAcm2']
    n_id_full = full_fit['n_id_full_fit']

# Summary table (all intensities)
summary = results['summary_table']  # pandas DataFrame

# Output directory
output_dir = results['output_directory']
```

---

## 6. Understanding the Output

### Output Folder Structure

Each run creates a timestamped folder:
```
jv_analysis_20250115_143022/
├── combined_iv_curves.png
├── global_fit_lnJgen_vs_Voc.png
├── nonlinear_diode_fit.png
├── 1sun_iv_with_parameters.png
├── dark_jv_fit_Rp.png          (if dark file provided)
├── dark_jv_full_fit.png         (if dark file provided)
├── results.json
└── execution_log.txt
```

### Plot Descriptions

1. **`combined_iv_curves.png`**
   - Shows all IV curves together
   - Sorted by light intensity
   - Useful for visual quality check

2. **`global_fit_lnJgen_vs_Voc.png`**
   - Linear fit of ln(Jgen) vs Voc
   - Used to extract initial n_id and J0
   - Shows R² value

3. **`nonlinear_diode_fit.png`**
   - Nonlinear diode equation fit
   - Shows fitted curves with/without 1-sun offset
   - Marks zero-crossing point
   - Displays n_id from slope analysis

4. **`1sun_iv_with_parameters.png`**
   - 1-sun IV curve with (Voc, Jgen) points from all intensities
   - Shows parameter extraction quality

5. **`dark_jv_fit_Rp.png`** (if dark file provided)
   - Dark JV curve fit for parallel resistance
   - Shows fit quality (R²)

6. **`dark_jv_full_fit.png`** (if dark file provided)
   - Full 4-parameter fit (J0, n_id, Rs, Rp)

### Results JSON File

The `results.json` file contains all extracted parameters in JSON format:

```json
{
  "n_id": 1.2345,
  "J0_mAcm2": 1.23e-09,
  "Voc_1sun_V": 0.856,
  "Jgen_1sun_mAcm2": 0.00123,
  "nonlinear_fit_results": {
    "n_id_nonlinear": 1.25,
    "n_id_from_slope": 1.28,
    "J0_nonlinear_mAcm2": 1.20e-09
  },
  "series_resistance_from_slope_nid": {
    "Rs_int_from_slope_nid_Ohm": 12.5,
    "sigma_from_slope_nid_S_per_cm": 0.19
  },
  ...
}
```

### Execution Log

The `execution_log.txt` file contains:
- Timestamp of each step
- Success/failure indicators (✓/✗)
- Extracted values at each step
- Error messages if any step fails
- Final summary

**Example log excerpt:**
```
2025-01-15 14:30:22 - INFO - JV Curve Analysis Pipeline Started
2025-01-15 14:30:22 - INFO - Step 1: Creating combined IV curves plot
2025-01-15 14:30:23 - INFO - ✓ Combined IV curves plot saved
2025-01-15 14:30:23 - INFO - Step 2: Processing individual files
2025-01-15 14:30:24 - INFO -   Processing 0.1 sun: /data/100/EW152.xlsx
2025-01-15 14:30:24 - INFO -     ✓ Voc = 0.8234 V, Jgen = 1.23e-04 mA/cm²
...
```

---

## 7. Parameters Explained

### Extracted Parameters

#### Voc (Open-Circuit Voltage)
- **Definition**: Voltage where current density equals zero
- **Units**: Volts (V)
- **Typical Range**: 0.5 - 1.2 V for silicon solar cells
- **Location in Results**: `results['Voc_1sun_V']`

#### Jgen (Generation Current Density)
- **Definition**: Current density generated by light absorption
- **Units**: mA/cm²
- **Typical Range**: 0.1 - 50 mA/cm² (depends on intensity)
- **Location in Results**: `results['Jgen_1sun_mAcm2']`
- **Note**: Extracted at minimum voltage point

#### n_id (Ideality Factor)
- **Definition**: Measure of recombination mechanisms (1 = ideal, >1 = recombination)
- **Units**: Dimensionless
- **Typical Range**: 1.0 - 2.5 (good devices), >2.5 (high recombination)
- **Location in Results**: 
  - `results['n_id']` (from linear fit)
  - `results['nonlinear_fit_results']['n_id_nonlinear']` (from nonlinear fit)
  - `results['nonlinear_fit_results']['n_id_from_slope']` (from slope analysis)

#### J0 (Dark Saturation Current)
- **Definition**: Reverse saturation current in dark
- **Units**: mA/cm²
- **Typical Range**: 1e-12 - 1e-6 mA/cm²
- **Location in Results**: 
  - `results['J0_mAcm2']` (from linear fit)
  - `results['nonlinear_fit_results']['J0_nonlinear_mAcm2']` (from nonlinear fit)

#### Rs (Series Resistance)
- **Definition**: Resistance in series with the device
- **Units**: Ohms (Ω)
- **Typical Range**: 0.1 - 100 Ω
- **Location in Results**: 
  - `results['series_resistance_from_slope_nid']['Rs_int_from_slope_nid_Ohm']`
  - `results['Rs_int_Ohm']` (legacy method)

#### Rp (Parallel Resistance)
- **Definition**: Shunt resistance (leakage path)
- **Units**: Ohms (Ω)
- **Typical Range**: 100 - 1e6 Ω (higher is better)
- **Location in Results**: `results['Rp_fit_results']['Rp_Ohm']` (if dark file provided)

#### σ (Conductivity)
- **Definition**: Electrical conductivity of the device
- **Units**: Siemens per centimeter (S/cm)
- **Location in Results**: 
  - `results['series_resistance_from_slope_nid']['sigma_from_slope_nid_S_per_cm']`
  - `results['sigma_S_per_cm']` (legacy method)

### Quality Metrics

#### R² (Coefficient of Determination)
- **Definition**: Measure of fit quality (1.0 = perfect fit)
- **Range**: 0.0 - 1.0
- **Good Values**: > 0.95
- **Location in Results**: 
  - `results['R2']` (global fit)
  - `results['nonlinear_fit_results']['R2_nonlinear']` (nonlinear fit)

---

## 8. Troubleshooting

### Common Issues and Solutions

#### Issue 1: "Could not locate numeric JV table in file"
**Cause**: Excel file doesn't have at least 10 consecutive numeric rows in first two columns.

**Solutions**:
- Check that your Excel file has numeric voltage and current data
- Ensure data starts within the first few rows
- Remove any text or headers between data rows
- Check that columns are in correct order (Voltage, Current)

#### Issue 2: "Need at least two valid JV curves for the global fit"
**Cause**: Less than 2 files were successfully processed.

**Solutions**:
- Check that at least 2 light intensity files are provided (excluding dark)
- Verify all file paths are correct
- Check that files contain valid data
- Review execution log for specific file errors

#### Issue 3: "All Jgen values must be positive for logarithmic fitting"
**Cause**: Some Jgen values are negative or zero, which can't be used in log space.

**Solutions**:
- Check your data - Jgen should be positive (generation current)
- Verify current sign convention (should be positive for generation)
- Check that minimum voltage point has valid current value

#### Issue 4: "Intensity 'X' not found in summary"
**Cause**: The specified `one_sun_intensity` doesn't match any processed files.

**Solutions**:
- Check that the intensity label exists in your `files` dictionary
- Verify the file was successfully processed (check execution log)
- Use auto-selection by not specifying `one_sun_intensity`

#### Issue 5: Division by zero errors
**Cause**: Invalid input parameters or data quality issues.

**Solutions**:
- Ensure `area_cm2 > 0`
- Ensure `temp_K > 0` (typically 298.15 K = 25°C)
- Ensure `thickness_cm > 0`
- Check that data has sufficient variation (not all zeros)

#### Issue 6: Plots not showing
**Cause**: Matplotlib backend issue or non-interactive environment.

**Solutions**:
- If running in Jupyter: plots should display automatically
- If running in script: add `plt.show()` or use non-interactive backend
- Check that `save_path` is provided to save plots to files

#### Issue 7: "Dark JV fitting failed"
**Cause**: Dark curve data quality issues or parameter initialization problems.

**Solutions**:
- Verify dark file contains valid data
- Check that dark curve has sufficient voltage range
- Ensure previous steps (nonlinear fit, series resistance) completed successfully
- Review execution log for specific error message

#### Issue 8: File path errors
**Cause**: Incorrect file paths or missing files.

**Solutions**:
- Use absolute paths: `/full/path/to/file.xlsx`
- Or relative paths: `./data/file.xlsx`
- Verify files exist before running
- Check file permissions (read access required)

---

## 9. Best Practices

### Data Preparation

1. **File Organization**
   - Use consistent naming convention
   - Organize by intensity in separate folders
   - Keep dark measurements separate

2. **Data Quality**
   - Ensure at least 50-100 data points per curve
   - Cover voltage range from negative to positive (including Voc)
   - Remove obvious outliers before analysis
   - Verify current sign convention (positive for generation)

3. **Measurement Conditions**
   - Record temperature accurately (affects calculations)
   - Measure device area precisely (critical for current density)
   - Use consistent measurement conditions across intensities

### Usage Tips

1. **Start with Test Script**
   - Use `test_run.py` as a template
   - Verify it works with your data before customizing

2. **Check Execution Log**
   - Always review `execution_log.txt` after each run
   - Look for warnings or errors
   - Verify extracted values are reasonable

3. **Validate Results**
   - Check that n_id is in reasonable range (1-3)
   - Verify J0 is physically reasonable
   - Compare Voc values across intensities (should increase with intensity)
   - Check R² values (should be > 0.9 for good fits)

4. **Output Organization**
   - Each run creates a new timestamped folder
   - Keep output folders for record-keeping
   - Use descriptive `save_dir` paths

5. **Parameter Selection**
   - Use actual measurement temperature (not room temp if different)
   - Measure device area accurately (use calibrated tools)
   - Specify correct 1-sun intensity if known

### When to Use Dark File

**Always include dark file if:**
- You need parallel resistance (Rp)
- You want full 4-parameter fit
- You're doing complete device characterization

**Dark file is optional if:**
- You only need basic parameters (Voc, Jgen, n_id, J0)
- Dark measurements are not available
- You're doing quick screening

---

## 10. Examples

### Example 1: Basic Analysis (No Dark File)

```python
from jv_analyzer import run_full_pipeline

files = {
    "0.1": "/data/100/EW152.xlsx",
    "0.5": "/data/500/EW152.xlsx",
    "1": "/data/1000/EW152.xlsx"
}

results = run_full_pipeline(
    files=files,
    area_cm2=0.42,
    temp_K=298.15,
    thickness_cm=1.0,
    one_sun_intensity="1",
    save_dir="./analysis_results"
)

# Print key results
print(f"Ideality factor: {results['n_id']:.4f}")
print(f"Dark saturation current: {results['J0_mAcm2']:.4e} mA/cm²")
print(f"1-sun Voc: {results['Voc_1sun_V']:.4f} V")
print(f"1-sun Jgen: {results['Jgen_1sun_mAcm2']:.4e} mA/cm²")
```

### Example 2: Complete Analysis (With Dark File)

```python
from jv_analyzer import run_full_pipeline

files = {
    "0.1": "/data/100/EW152.xlsx",
    "0.2": "/data/200/EW152.xlsx",
    "0.5": "/data/500/EW152.xlsx",
    "1": "/data/1000/EW152.xlsx",
    "dark": "/data/Dark/EW152.xlsx"
}

results = run_full_pipeline(
    files=files,
    area_cm2=0.42,
    temp_K=298.15,
    thickness_cm=1.0,
    one_sun_intensity="1",
    save_dir="./complete_analysis"
)

# Access all parameters
print("=== Basic Parameters ===")
print(f"n_id: {results['n_id']:.4f}")
print(f"J0: {results['J0_mAcm2']:.4e} mA/cm²")
print(f"Voc (1-sun): {results['Voc_1sun_V']:.4f} V")

print("\n=== Series Resistance ===")
if results.get('series_resistance_from_slope_nid'):
    rs_data = results['series_resistance_from_slope_nid']
    print(f"Rs: {rs_data['Rs_int_from_slope_nid_Ohm']:.4f} Ω")
    print(f"σ: {rs_data['sigma_from_slope_nid_S_per_cm']:.4e} S/cm")

print("\n=== Parallel Resistance ===")
if results.get('Rp_fit_results'):
    print(f"Rp: {results['Rp_fit_results']['Rp_Ohm']:.4f} Ω")
    print(f"R²: {results['Rp_fit_results']['R2_dark_fit']:.4f}")

print("\n=== Full Dark Fit ===")
if results.get('full_dark_fit_results'):
    full = results['full_dark_fit_results']
    print(f"J0: {full['J0_full_fit_mAcm2']:.4e} mA/cm²")
    print(f"n_id: {full['n_id_full_fit']:.4f}")
    print(f"Rs: {full['Rs_full_fit_Ohm']:.4f} Ω")
    print(f"Rp: {full['Rp_full_fit_Ohm']:.4f} Ω")
```

### Example 3: Batch Processing Multiple Devices

```python
from jv_analyzer import run_full_pipeline
import os

# List of devices to analyze
devices = ["EW152", "EW153", "EW154"]
base_dir = "/data/20250715_Multispectra"

all_results = {}

for device in devices:
    print(f"\nAnalyzing {device}...")
    
    files = {
        "0.1": os.path.join(base_dir, "100", f"{device}.xlsx"),
        "0.5": os.path.join(base_dir, "500", f"{device}.xlsx"),
        "1": os.path.join(base_dir, "1000", f"{device}.xlsx"),
        "dark": os.path.join(base_dir, "Dark", f"{device}.xlsx")
    }
    
    try:
        results = run_full_pipeline(
            files=files,
            area_cm2=0.42,
            temp_K=298.15,
            thickness_cm=1.0,
            one_sun_intensity="1",
            save_dir=f"./batch_results/{device}"
        )
        all_results[device] = results
        print(f"✓ {device} completed")
    except Exception as e:
        print(f"✗ {device} failed: {e}")
        all_results[device] = None

# Summary
print("\n=== Summary ===")
for device, res in all_results.items():
    if res:
        print(f"{device}: n_id={res['n_id']:.4f}, Voc={res['Voc_1sun_V']:.4f}V")
```

### Example 4: Accessing Summary Table

```python
from jv_analyzer import run_full_pipeline
import pandas as pd

results = run_full_pipeline(
    files={...},  # Your files
    area_cm2=0.42,
    temp_K=298.15,
    thickness_cm=1.0,
    save_dir="./results"
)

# Get summary table (pandas DataFrame)
summary = results['summary_table']

# Display summary
print(summary)

# Save to CSV
summary.to_csv("summary_table.csv", index=False)

# Access specific values
for _, row in summary.iterrows():
    print(f"{row['intensity']} sun: Voc={row['Voc_V']:.4f}V, Jgen={row['Jgen_mAcm2']:.4e}mA/cm²")
```

---

## 11. Frequently Asked Questions (FAQ)

### Q1: What is the minimum number of files needed?
**A**: At least 2 light intensity files (excluding dark). More files provide better fit quality.

### Q2: Can I use different file formats?
**A**: Currently only Excel (.xlsx) files are supported. CSV support could be added in future versions.

### Q3: What if I don't have a dark measurement?
**A**: The software will work, but Rp and full 4-parameter fit will be skipped. Basic parameters (Voc, Jgen, n_id, J0) will still be calculated.

### Q4: How do I know which intensity is 1-sun?
**A**: Check your measurement conditions. If unsure, omit `one_sun_intensity` and the software will auto-select based on median Voc.

### Q5: What temperature should I use?
**A**: Use the actual measurement temperature. If measured at room temperature, use 298.15 K (25°C). Temperature affects all calculations.

### Q6: Can I analyze multiple devices in one run?
**A**: No, each run analyzes one device. Use a loop (see Example 3) to process multiple devices.

### Q7: What if my Excel file has multiple sheets?
**A**: Use the `sheet_name` parameter to specify which sheet to read (by name or index).

### Q8: How accurate are the results?
**A**: Accuracy depends on:
- Data quality (noise, outliers)
- Number of intensity points (more = better)
- Measurement accuracy (temperature, area)
- Fit quality (check R² values)

### Q9: What do negative values mean?
**A**: 
- Negative n_id: Physically impossible - check data quality
- Negative Jgen: Check current sign convention
- Negative Rs: May indicate measurement issues

### Q10: Can I customize the analysis?
**A**: The current version uses fixed methods. For customization, you can modify the source code or request features.

---

## 12. Support and Contact

### Getting Help

1. **Check the execution log**: `execution_log.txt` contains detailed error messages
2. **Review this manual**: Most common issues are covered in Troubleshooting
3. **Check data quality**: Verify your Excel files are correctly formatted
4. **Validate parameters**: Ensure input parameters are physically reasonable

### Reporting Issues

When reporting problems, please include:
- Error message from execution log
- Input parameters used
- Sample of your data structure
- Python version
- Operating system

---

## Appendix A: Parameter Ranges (Typical Values)

| Parameter | Good Device | Poor Device | Units |
|-----------|-------------|-------------|-------|
| n_id | 1.0 - 1.5 | > 2.5 | - |
| J0 | 1e-12 - 1e-9 | > 1e-6 | mA/cm² |
| Voc (1-sun) | 0.7 - 1.0 | < 0.5 | V |
| Rs | < 10 | > 100 | Ω |
| Rp | > 1000 | < 100 | Ω |

**Note**: These are typical ranges and may vary by device type and technology.

---

## Appendix B: File Structure Checklist

Before running analysis, verify:

- [ ] Excel files exist and are readable
- [ ] Files contain numeric Voltage and Current columns
- [ ] At least 10 consecutive numeric rows present
- [ ] Device area is accurately known
- [ ] Measurement temperature is recorded
- [ ] Device thickness is known
- [ ] File paths are correct (absolute or relative)
- [ ] At least 2 light intensity files provided

---
