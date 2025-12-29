"""
Test script for JV Curve Analyzer.

This script demonstrates how to use the pipeline with example data files.
Update the file paths to match your actual data location.
"""

from jv_analyzer import run_full_pipeline
import os

# Update these paths to match your actual data files
# Base directory where your Excel files are located
BASE_DATA_DIR = "/home/reza-aliakbari/Documents/PR/Jena Master/HiWi - Dr. Hoppe/iv_curve/20250715_Multispectra"

# File paths - update these to match your actual file structure
files = {
    "0.1": os.path.join(BASE_DATA_DIR, "100/EW152.xlsx"),
    "0.2": os.path.join(BASE_DATA_DIR, "200/EW152.xlsx"),
    "0.3": os.path.join(BASE_DATA_DIR, "300/EW152.xlsx"),
    "0.5": os.path.join(BASE_DATA_DIR, "500/EW152.xlsx"),
    "0.7": os.path.join(BASE_DATA_DIR, "700/EW152.xlsx"),
    "1": os.path.join(BASE_DATA_DIR, "1000/EW152.xlsx"),
    "1.2": os.path.join(BASE_DATA_DIR, "1200/EW152.xlsx"),
    "dark": os.path.join(BASE_DATA_DIR, "Dark/EW152.xlsx"),
}

# Analysis parameters
area_cm2 = 0.42          # Device area in cm²
temp_K = 298.15          # Temperature in Kelvin (25°C)
thickness_cm = 1.0       # Device thickness in cm
one_sun_intensity = "1"  # Which intensity to use as 1-sun reference

# Output directory (where timestamped folders will be created)
output_base_dir = "/home/reza-aliakbari/Documents/PR/Jena Master/HiWi - Dr. Hoppe/iv_curve/software/test_outputs"

# Create output directory if it doesn't exist
os.makedirs(output_base_dir, exist_ok=True)

print("=" * 80)
print("JV Curve Analyzer - Test Run")
print("=" * 80)
print(f"Input files: {len(files)} files")
print(f"Output directory: {output_base_dir}")
print("=" * 80)
print()

# Run the pipeline
try:
    results = run_full_pipeline(
        files=files,
        area_cm2=area_cm2,
        temp_K=temp_K,
        thickness_cm=thickness_cm,
        one_sun_intensity=one_sun_intensity,
        save_dir=output_base_dir,
    )
    
    print()
    print("=" * 80)
    print("Analysis Complete!")
    print("=" * 80)
    print(f"Output directory: {results['output_directory']}")
    print()
    print("Key Results:")
    print(f"  n_id (ideality factor): {results['n_id']:.4f}")
    print(f"  J0 (dark saturation current): {results['J0_mAcm2']:.4e} mA/cm²")
    print(f"  R² (global fit): {results['R2']:.4f}")
    print(f"  Voc (1-sun): {results['Voc_1sun_V']:.4f} V")
    print(f"  Jgen (1-sun): {results['Jgen_1sun_mAcm2']:.4e} mA/cm²")
    
    if results.get('series_resistance_from_slope_nid'):
        rs_data = results['series_resistance_from_slope_nid']
        print(f"  Rs (series resistance): {rs_data.get('Rs_int_from_slope_nid_Ohm', 'N/A')} Ω")
        print(f"  σ (conductivity): {rs_data.get('sigma_from_slope_nid_S_per_cm', 'N/A')} S/cm")
    
    if results.get('Rp_fit_results'):
        print(f"  Rp (parallel resistance): {results['Rp_fit_results']['Rp_Ohm']:.4f} Ω")
    
    print()
    print("All results saved to:")
    print(f"  - JSON: {os.path.join(results['output_directory'], 'results.json')}")
    print(f"  - Log: {os.path.join(results['output_directory'], 'execution_log.txt')}")
    print("=" * 80)
    
except Exception as e:
    print()
    print("=" * 80)
    print("ERROR: Analysis failed!")
    print("=" * 80)
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
    print("=" * 80)

