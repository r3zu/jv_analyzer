"""
Main pipeline for JV curve analysis.
"""

import os
import json
import logging
from datetime import datetime
from typing import Optional, Dict, Any

import numpy as np
import pandas as pd

from .constants import q, kB
from .config import JVConfig
from .io import read_jv_excel
from .features import estimate_voc, estimate_jgen_simple, real_slope_at_voc
from .fitting import fit_lnJgen_vs_Voc, fit_diode_equation_nonlinear, fit_parallel_resistance_fixed_params, fit_full_dark_model_all_params
from .calculations import calculate_series_resistance_from_slope_nid
from .plotting import plot_combined_iv_curves, plot_1sun_iv_with_parameters


def _setup_logging(log_file: str) -> logging.Logger:
    """Setup logging to both file and console."""
    logger = logging.getLogger('jv_analyzer')
    logger.setLevel(logging.INFO)
    
    # Remove existing handlers
    logger.handlers = []
    
    # File handler
    file_handler = logging.FileHandler(log_file, mode='w', encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    file_format = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
    file_handler.setFormatter(file_format)
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_format = logging.Formatter('%(levelname)s - %(message)s')
    console_handler.setFormatter(console_format)
    
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger


def _create_output_directory(base_dir: Optional[str] = None) -> str:
    """Create a timestamped output directory for this run."""
    if base_dir is None:
        base_dir = os.getcwd()
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = os.path.join(base_dir, f"jv_analysis_{timestamp}")
    os.makedirs(output_dir, exist_ok=True)
    
    return output_dir


def _save_results_json(results: Dict[str, Any], output_dir: str, logger: logging.Logger):
    """Save results to JSON file, handling non-serializable types."""
    def convert_to_serializable(obj):
        """Convert numpy types and other non-serializable objects to native Python types."""
        if isinstance(obj, (np.integer, np.int64, np.int32)):
            return int(obj)
        elif isinstance(obj, (np.floating, np.float64, np.float32)):
            return float(obj) if np.isfinite(obj) else None
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, pd.DataFrame):
            return obj.to_dict('records')
        elif isinstance(obj, dict):
            return {k: convert_to_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, (list, tuple)):
            return [convert_to_serializable(item) for item in obj]
        elif pd.isna(obj):
            return None
        else:
            return obj
    
    json_results = convert_to_serializable(results)
    json_path = os.path.join(output_dir, "results.json")
    
    try:
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(json_results, f, indent=2, ensure_ascii=False)
        logger.info(f"Results saved to: {json_path}")
    except Exception as e:
        logger.error(f"Failed to save JSON results: {e}")


def run_full_pipeline(
    files: Dict[str, str],
    area_cm2: float,
    temp_K: float,
    thickness_cm: float,
    sheet_name: Optional[object] = 0,
    one_sun_intensity: Optional[str] = None,
    save_dir: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Run the complete JV curve analysis pipeline.
    
    Parameters:
        files: Dictionary mapping intensity labels to file paths (e.g., {"0.1": "path1.xlsx", "1": "path2.xlsx", "dark": "dark.xlsx"})
        area_cm2: Device area in cm²
        temp_K: Temperature in Kelvin
        thickness_cm: Device thickness in cm
        sheet_name: Excel sheet name/index (default: 0)
        one_sun_intensity: Intensity label for 1-sun measurement (e.g., "1")
        save_dir: Base directory to create output folder (default: current directory)
    
    Returns:
        Dictionary with all analysis results and plot paths
    """
    # Create output directory for this run
    output_dir = _create_output_directory(save_dir)
    
    # Setup logging
    log_file = os.path.join(output_dir, "execution_log.txt")
    logger = _setup_logging(log_file)
    
    logger.info("=" * 80)
    logger.info("JV Curve Analysis Pipeline Started")
    logger.info("=" * 80)
    logger.info(f"Output directory: {output_dir}")
    logger.info(f"Area: {area_cm2} cm²")
    logger.info(f"Temperature: {temp_K} K")
    logger.info(f"Thickness: {thickness_cm} cm")
    logger.info(f"Number of files: {len(files)}")
    
    cfg = JVConfig(area_cm2=area_cm2, temperature_K=temp_K, thickness_cm=thickness_cm, sheet_name=sheet_name)

    # Extract dark file if provided
    dark_file = files.get("dark", None)
    if dark_file:
        logger.info(f"Dark file provided: {dark_file}")

    # Filter out "dark" from light intensity files
    light_files = {k: v for k, v in files.items() if k != "dark"}
    logger.info(f"Light intensity files: {list(light_files.keys())}")
    
    # Combined IV curves plot
    logger.info("-" * 80)
    logger.info("Step 1: Creating combined IV curves plot")
    combined_iv_path = os.path.join(output_dir, "combined_iv_curves.png")
    try:
        plot_combined_iv_curves(light_files, cfg, save_path=combined_iv_path)
        logger.info(f"✓ Combined IV curves plot saved: {combined_iv_path}")
    except Exception as e:
        logger.error(f"✗ Failed to create combined IV curves plot: {e}")
    
    # Sort files by intensity for consistent processing
    sorted_items = sorted(light_files.items(), key=lambda x: float(x[0]))
    
    # Step 1: Per-file summary
    logger.info("-" * 80)
    logger.info("Step 2: Processing individual files and extracting features")
    rows = []
    for intensity, file_path in sorted_items:
        try:
            logger.info(f"  Processing {intensity} sun: {file_path}")
            df, meta = read_jv_excel(file_path, cfg)
            Voc, slope_loc = estimate_voc(df)
            Jgen, jinfo = estimate_jgen_simple(df)
            logger.info(f"    ✓ Voc = {Voc:.4f} V, Jgen = {Jgen:.4e} mA/cm²")
            rows.append({
                "intensity": intensity,
                "file": file_path,
                "Voc_V": Voc,
                "Jgen_mAcm2": Jgen,
                "slope_at_Voc_mAcm2_per_V": slope_loc,
                "Jgen_method": jinfo.get("method"),
                "Jgen_V_window": jinfo.get("V_window"),
                **meta
            })
        except Exception as e:
            logger.error(f"    ✗ Failed to process {intensity} sun file: {e}")
            rows.append({"intensity": intensity, "file": file_path, "error": str(e)})
    
    summary = pd.DataFrame(rows)
    
    # Filter valid rows
    valid = summary[summary.get("error").isna() if "error" in summary.columns else slice(None)].dropna(subset=["Voc_V", "Jgen_mAcm2"])
    if len(valid) < 2:
        error_msg = "Need at least two valid JV curves for the global fit."
        logger.error(error_msg)
        raise RuntimeError(error_msg)
    
    logger.info(f"✓ Successfully processed {len(valid)} files")
    
    # Step 2: Global fit
    logger.info("-" * 80)
    logger.info("Step 3: Performing global linear fit (ln(Jgen) vs Voc)")
    fit_path = os.path.join(output_dir, "global_fit_lnJgen_vs_Voc.png")
    try:
        fit_res = fit_lnJgen_vs_Voc(valid, temp_K=temp_K, save_path=fit_path)
        n_id, J0, R2 = fit_res["n_id"], fit_res["J0_mAcm2"], fit_res["R2"]
        logger.info(f"✓ Global fit completed: n_id = {n_id:.4f}, J0 = {J0:.4e} mA/cm², R² = {R2:.4f}")
        logger.info(f"  Plot saved: {fit_path}")
    except Exception as e:
        logger.error(f"✗ Global fit failed: {e}")
        raise

    # Choose 1-sun curve
    if one_sun_intensity and one_sun_intensity in valid["intensity"].values:
        one_df = valid[valid["intensity"] == one_sun_intensity].iloc[0]
        one_sun_file = one_df["file"]
        logger.info(f"Using specified 1-sun intensity: {one_sun_intensity}")
    else:
        # Auto-pick: curve whose Voc is nearest the median
        med_voc = valid["Voc_V"].median()
        one_df = valid.iloc[(valid["Voc_V"] - med_voc).abs().argmin()]
        one_sun_file = one_df["file"]
        one_sun_intensity = one_df["intensity"]
        logger.info(f"Auto-selected 1-sun intensity: {one_sun_intensity} (nearest to median Voc)")

    # Step 2b: Nonlinear diode equation fit
    logger.info("-" * 80)
    logger.info("Step 4: Performing nonlinear diode equation fit")
    nonlinear_fit_path = os.path.join(output_dir, "nonlinear_diode_fit.png")
    try:
        nonlinear_res = fit_diode_equation_nonlinear(
            valid,
            temp_K=temp_K,
            one_sun_intensity=one_sun_intensity,
            cfg=cfg,
            save_path=nonlinear_fit_path
        )
        logger.info(f"✓ Nonlinear fit completed:")
        logger.info(f"  n_id (nonlinear) = {nonlinear_res['n_id_nonlinear']:.4f}")
        logger.info(f"  n_id (from slope) = {nonlinear_res['n_id_from_slope']:.4f}")
        logger.info(f"  J0 = {nonlinear_res['J0_nonlinear_mAcm2']:.4e} mA/cm²")
        logger.info(f"  R² = {nonlinear_res['R2_nonlinear']:.4f}")
        logger.info(f"  Plot saved: {nonlinear_fit_path}")
    except Exception as e:
        logger.error(f"✗ Nonlinear fit failed: {e}")
        raise
    
    # 1 sun IV + (Voc, Jgen) parameters plot
    logger.info("-" * 80)
    logger.info("Step 5: Creating 1-sun IV curve with parameters plot")
    iv_params_path = os.path.join(output_dir, "1sun_iv_with_parameters.png")
    try:
        plot_1sun_iv_with_parameters(one_sun_file, valid, cfg, save_path=iv_params_path)
        logger.info(f"✓ Plot saved: {iv_params_path}")
    except Exception as e:
        logger.error(f"✗ Failed to create 1-sun plot: {e}")
    
    # Load 1-sun JV data for series resistance calculation
    logger.info("-" * 80)
    logger.info("Step 6: Calculating series resistance")
    df_1sun, _ = read_jv_excel(one_sun_file, cfg)
    Voc_1sun, _ = estimate_voc(df_1sun)
    Jgen_1sun, _ = estimate_jgen_simple(df_1sun)
    S_real = real_slope_at_voc(df_1sun, Voc_1sun, window_pts=9)
    logger.info(f"  1-sun Voc = {Voc_1sun:.4f} V")
    logger.info(f"  1-sun Jgen = {Jgen_1sun:.4e} mA/cm²")
    logger.info(f"  Real slope at Voc = {S_real:.4f} mA/cm²/V")

    # Calculate series resistance using n_id from shifted curve slope
    try:
        series_res_from_slope = calculate_series_resistance_from_slope_nid(
            n_id_from_slope=nonlinear_res["n_id_from_slope"],
            Jgen_1sun=Jgen_1sun,
            S_real=S_real,
            temp_K=temp_K,
            area_cm2=area_cm2,
            thickness_cm=thickness_cm
        )
        logger.info(f"✓ Series resistance calculated:")
        logger.info(f"  Rs = {series_res_from_slope['Rs_int_from_slope_nid_Ohm']:.4f} Ω")
        logger.info(f"  σ = {series_res_from_slope['sigma_from_slope_nid_S_per_cm']:.4e} S/cm")
        logger.info(f"  α = {series_res_from_slope['alpha_from_slope_nid']:.4f}")
    except Exception as e:
        logger.error(f"✗ Series resistance calculation failed: {e}")
        series_res_from_slope = {}

    # Fit Rp using dark JV curve if provided
    if dark_file:
        logger.info("-" * 80)
        logger.info("Step 7: Fitting dark JV curve")
        try:
            df_dark, _ = read_jv_excel(dark_file, cfg)
            logger.info(f"  Dark file loaded: {dark_file}")
            
            # Fit Rp with fixed parameters
            logger.info("  7a: Fitting parallel resistance (Rp) with fixed parameters")
            rp_fit_path = os.path.join(output_dir, "dark_jv_fit_Rp.png")
            rp_results = fit_parallel_resistance_fixed_params(
                df_dark=df_dark,
                J0_fixed=nonlinear_res["J0_nonlinear_mAcm2"],
                n_id_fixed=series_res_from_slope.get("n_id_used", nonlinear_res["n_id_nonlinear"]),
                Rs_fixed=series_res_from_slope.get("Rs_int_from_slope_nid_Ohm", 0.0),
                temp_K=temp_K,
                area_cm2=area_cm2,
                save_path=rp_fit_path
            )
            logger.info(f"    ✓ Rp = {rp_results['Rp_Ohm']:.4f} Ω, R² = {rp_results['R2_dark_fit']:.4f}")
            logger.info(f"    Plot saved: {rp_fit_path}")

            # Full 4-parameter fit
            logger.info("  7b: Performing full 4-parameter fit")
            full_fit_path = os.path.join(output_dir, "dark_jv_full_fit.png")
            full_fit_results = fit_full_dark_model_all_params(
                df_dark=df_dark,
                J0_guess=nonlinear_res["J0_nonlinear_mAcm2"],
                n_id_guess=series_res_from_slope.get("n_id_used", nonlinear_res["n_id_nonlinear"]),
                Rs_guess=series_res_from_slope.get("Rs_int_from_slope_nid_Ohm", 0.0),
                Rp_guess=rp_results["Rp_Ohm"] if rp_results else 1000.0,
                temp_K=temp_K,
                area_cm2=area_cm2,
                save_path=full_fit_path
            )
            logger.info(f"    ✓ Full fit completed:")
            logger.info(f"      J0 = {full_fit_results['J0_full_fit_mAcm2']:.4e} mA/cm²")
            logger.info(f"      n_id = {full_fit_results['n_id_full_fit']:.4f}")
            logger.info(f"      Rs = {full_fit_results['Rs_full_fit_Ohm']:.4f} Ω")
            logger.info(f"      Rp = {full_fit_results['Rp_full_fit_Ohm']:.4f} Ω")
            logger.info(f"      R² = {full_fit_results['R2_full_fit']:.4f}")
            logger.info(f"    Plot saved: {full_fit_path}")
        except Exception as e:
            logger.error(f"✗ Dark JV fitting failed: {e}")
            rp_results = None
            rp_fit_path = None
            full_fit_results = None
            full_fit_path = None
    else:
        logger.info("-" * 80)
        logger.info("Step 7: Skipped (no dark JV file provided)")
        rp_results = None
        rp_fit_path = None
        full_fit_results = None
        full_fit_path = None
    
    # Legacy slope calculations
    logger.info("-" * 80)
    logger.info("Step 8: Calculating legacy slope parameters")
    S0 = -(q / (n_id * kB * temp_K)) * Jgen_1sun
    S0_mag = -S0 if S0 < 0 else S0
    S_mag = -S_real if S_real < 0 else S_real
    alpha = S_mag / S0_mag if S0_mag > 0 else np.nan
    Rs_int = (1.0 / alpha - 1.0) / (S0_mag * 1e-3 * area_cm2) if alpha and S0_mag > 0 else np.nan
    sigma = thickness_cm / (area_cm2 * Rs_int) if Rs_int and not np.isnan(Rs_int) else np.nan
    logger.info(f"  S0 (pseudo) = {S0:.4f} mA/cm²/V")
    logger.info(f"  S_real = {S_real:.4f} mA/cm²/V")
    logger.info(f"  α = {alpha:.4f}")
    logger.info(f"  Rs_int (legacy) = {Rs_int:.4f} Ω")
    logger.info(f"  σ (legacy) = {sigma:.4e} S/cm")
    
    # Package results
    out = {
        "output_directory": output_dir,
        "combined_iv_plot_path": combined_iv_path,
        "n_id": n_id,
        "J0_mAcm2": J0,
        "R2": R2,
        "fit_plot_path": fit_path,
        "iv_params_plot_path": iv_params_path,
        "one_sun_intensity": one_sun_intensity,
        "one_sun_file": one_sun_file,
        "Voc_1sun_V": float(Voc_1sun),
        "Jgen_1sun_mAcm2": float(Jgen_1sun),
        "S0_pseudo_mAcm2_per_V": float(S0),
        "S_real_mAcm2_per_V": float(S_real),
        "alpha": float(alpha),
        "Rs_int_Ohm": float(Rs_int) if np.isfinite(Rs_int) else np.nan,
        "sigma_S_per_cm": float(sigma) if np.isfinite(sigma) else np.nan,
        "summary_table": valid[["intensity", "file", "Voc_V", "Jgen_mAcm2", "Jgen_method", "Jgen_V_window"]].reset_index(drop=True),
        "nonlinear_fit_results": nonlinear_res,
        "nonlinear_fit_plot_path": nonlinear_fit_path,
        "series_resistance_from_slope_nid": series_res_from_slope,
        "Rp_fit_results": rp_results,
        "Rp_fit_plot_path": rp_fit_path,
        "full_dark_fit_results": full_fit_results,
        "full_dark_fit_plot_path": full_fit_path,
    }
    
    # Save results to JSON
    logger.info("-" * 80)
    logger.info("Step 9: Saving results to JSON")
    _save_results_json(out, output_dir, logger)
    
    logger.info("=" * 80)
    logger.info("Pipeline completed successfully!")
    logger.info(f"All outputs saved to: {output_dir}")
    logger.info("=" * 80)
    
    return out
