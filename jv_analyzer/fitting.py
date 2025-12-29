"""
Fitting functions for JV curve analysis.
"""

import os
from typing import Optional, Dict, Any

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit, fsolve, least_squares, minimize

from .constants import q, kB
from .config import JVConfig
from .io import read_jv_excel


def fit_lnJgen_vs_Voc(summary: pd.DataFrame, temp_K: float, save_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Fit linear relationship between ln(Jgen) and Voc to extract ideality factor and dark saturation current.
    
    Returns:
        Dictionary with n_id, J0_mAcm2, R2, slope, intercept
    """
    # Filter out datapoints with non-positive Jgen values
    valid_mask = summary["Jgen_mAcm2"].values > 0
    summary_filtered = summary[valid_mask].copy()
    
    # Check if we have enough valid datapoints for fitting (need at least 2)
    if len(summary_filtered) < 2:
        raise ValueError(
            f"Need at least 2 datapoints with positive Jgen for fitting. "
            f"Found {len(summary_filtered)} valid datapoints out of {len(summary)} total."
        )
    
    x = summary_filtered["Voc_V"].values
    y = np.log(summary_filtered["Jgen_mAcm2"].values)
    coeffs = np.polyfit(x, y, 1)
    slope, intercept = coeffs[0], coeffs[1]
    
    # R²
    yhat = intercept + slope * x
    ss_res = np.sum((y - yhat)**2)
    ss_tot = np.sum((y - np.mean(y))**2)
    R2 = 1 - ss_res / ss_tot if ss_tot > 0 else np.nan
    
    # Parameters
    n_id = q / (kB * temp_K * slope)
    J0 = np.exp(intercept)
    
    # Plot
    xp = np.linspace(min(x) - 0.05, max(x) + 0.05, 100)
    yp = intercept + slope * xp
    plt.figure(figsize=(7.2, 5.2))
    plt.scatter(x, y, s=40, label="Data: ln(J_gen) vs Voc")
    plt.plot(xp, yp, linewidth=1.8, label=f"Fit   $R^2={R2:.4f}$")
    plt.xlabel("$V_{oc}$ (V)")
    plt.ylabel("$\\ln(J_{gen})$ (mA/cm$^2$)")
    plt.title("Global fit for $J_0$ and $n_\\mathrm{id}$")
    plt.legend(loc="best")
    plt.tight_layout()
    if save_path:
        plt.savefig(save_path, dpi=160, bbox_inches="tight")
    plt.show()
    
    return {
        "n_id": float(n_id),
        "J0_mAcm2": float(J0),
        "R2": float(R2),
        "slope": float(slope),
        "intercept": float(intercept)
    }


def fit_diode_equation_nonlinear(
    summary: pd.DataFrame,
    temp_K: float,
    one_sun_intensity: str,
    cfg: JVConfig,
    save_path: Optional[str] = None
) -> Dict[str, Any]:
    """
    Fit diode equation in log space excluding 1-sun, then plot with/without Jgen offset.
    """
    # Get 1-sun reference value
    one_sun_row = summary[summary["intensity"] == one_sun_intensity].iloc[0]
    Jgen_1sun = one_sun_row["Jgen_mAcm2"]
    one_sun_file = one_sun_row["file"]
    
    # Get data from other intensities (EXCLUDING 1-sun for fitting)
    other_data = summary[summary["intensity"] != one_sun_intensity]
    if len(other_data) < 2:
        raise RuntimeError("Need at least 2 non-1-sun measurements for diode equation fitting.")
    
    V_oc_other = other_data["Voc_V"].values
    Jgen_other = other_data["Jgen_mAcm2"].values
    
    # Check for positive Jgen values
    if np.any(Jgen_other <= 0):
        raise ValueError("All Jgen values must be positive for logarithmic fitting.")
    
    # Take natural log of Jgen values
    ln_Jgen_other = np.log(Jgen_other)
    
    # Define linear equation in log space: ln(J) = ln(J0) + q*V/(n_id*k*T)
    def log_diode_equation(V, ln_J0, n_id):
        return ln_J0 + q * V / (n_id * kB * temp_K)
    
    # Initial guess
    ln_J0_guess = np.log(1e-9)  # ln(1e-9) ≈ -20.7
    n_id_guess = 1.5
    
    # Fit using curve_fit in log space (EXCLUDING 1-sun)
    popt, pcov = curve_fit(
        log_diode_equation,
        V_oc_other,
        ln_Jgen_other,
        p0=[ln_J0_guess, n_id_guess],
        bounds=([-50, 0.5], [-10, 5.0])
    )
    
    ln_J0_fit, n_id_fit = popt
    J0_fit = np.exp(ln_J0_fit)  # Convert back to linear scale
    
    # Calculate R² in log space (for excluded data only)
    ln_Jgen_pred = log_diode_equation(V_oc_other, ln_J0_fit, n_id_fit)
    ss_res = np.sum((ln_Jgen_other - ln_Jgen_pred)**2)
    ss_tot = np.sum((ln_Jgen_other - np.mean(ln_Jgen_other))**2)
    R2 = 1 - ss_res / ss_tot if ss_tot > 0 else np.nan
    
    # Calculate third n_id from slope of shifted curve at J=0
    V_zero = (n_id_fit * kB * temp_K / q) * np.log(Jgen_1sun / J0_fit + 1)
    slope_at_zero = J0_fit * (q / (n_id_fit * kB * temp_K)) * np.exp(q * V_zero / (n_id_fit * kB * temp_K))
    n_id_slope = q * (Jgen_1sun + J0_fit) / (abs(slope_at_zero) * kB * temp_K)
    
    # Load 1-sun JV data for plotting
    df_1sun, _ = read_jv_excel(one_sun_file, cfg)
    
    # Create plot
    V_plot = np.linspace(-1, 0.85, 400)
    
    # Two fitted curves:
    J_diode_original = J0_fit * (np.exp(q * V_plot / (n_id_fit * kB * temp_K)) - 1)
    J_diode_offset = J_diode_original - Jgen_1sun
    
    plt.figure(figsize=(8, 6))
    
    # Plot 1-sun JV curve in red
    plt.plot(df_1sun["V"], df_1sun["J_mAcm2"], linewidth=2, color='red',
             label=f"{one_sun_intensity} sun JV curve")
    
    # Plot data points from OTHER intensities (used in fitting)
    colors = plt.cm.viridis(np.linspace(0, 1, len(other_data)))
    for i, (_, row) in enumerate(other_data.iterrows()):
        plt.scatter(row["Voc_V"], row["Jgen_mAcm2"], s=60, color=colors[i],
                    label=f"{row['intensity']} sun: Jgen={row['Jgen_mAcm2']:.2f}mA/cm²")
    
    # Plot 1-sun data point separately
    plt.scatter(one_sun_row["Voc_V"], Jgen_1sun, s=80, color='red', marker='s',
                label=f"{one_sun_intensity} sun: Jgen={Jgen_1sun:.2f}mA/cm² (not in fit)")
    
    # Plot fitted curves
    plt.plot(V_plot, J_diode_original, linewidth=2, color='black', linestyle='-',
             label=f"$J_0 \\cdot (e^{{qV/n_{{id}}kT}} - 1)$   $R^2={R2:.4f}$")
    
    plt.plot(V_plot, J_diode_offset, linewidth=2, color='green', linestyle='--',
             label=f"Above - $J_{{gen,1sun}}$ = {Jgen_1sun:.2f}mA/cm²")
    
    # Mark the zero-crossing point and show slope
    plt.scatter([V_zero], [0], s=100, color='orange', marker='*', zorder=5,
                label=f"Zero crossing: V={V_zero:.3f}V")
    
    # Draw tangent line at zero crossing to show slope
    V_tangent = np.linspace(V_zero - 0.1, V_zero + 0.1, 50)
    J_tangent = slope_at_zero * (V_tangent - V_zero)
    plt.plot(V_tangent, J_tangent, linewidth=2, color='orange', linestyle=':',
             label=f"Slope at J=0: $n_{{id,slope}}$={n_id_slope:.2f}")
    
    plt.xlabel("Voltage (V)")
    plt.ylabel("Current density (mA/cm²)")
    plt.title("Diode Equation Fit: With & Without 1-Sun Offset + Slope Analysis")
    plt.legend(loc="best", fontsize=8)
    plt.grid(True, alpha=0.3)
    plt.xlim(-1, 1)
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=160, bbox_inches="tight")
    plt.show()
    
    return {
        "n_id_nonlinear": float(n_id_fit),
        "J0_nonlinear_mAcm2": float(J0_fit),
        "R2_nonlinear": float(R2),
        "ln_J0_fit": float(ln_J0_fit),
        "Jgen_1sun_ref": float(Jgen_1sun),
        "n_id_from_slope": float(n_id_slope),
        "V_zero_crossing": float(V_zero),
        "slope_at_zero": float(slope_at_zero),
        "method": "logarithmic_fitting_excluding_1sun_with_slope_analysis"
    }


def fit_parallel_resistance_fixed_params(
    df_dark: pd.DataFrame,
    J0_fixed: float,
    n_id_fixed: float,
    Rs_fixed: float,
    temp_K: float,
    area_cm2: float,
    save_path: Optional[str] = None
) -> Dict[str, Any]:
    """
    Fit parallel resistance using dark JV curve with J0, n_id, Rs fixed from previous steps.
    """
    V_data = df_dark["V"].values
    J_data_mA = df_dark["J_mAcm2"].values
    
    # Convert J0 from mA/cm² to A/cm² for calculations
    J0_A = J0_fixed * 1e-3
    
    def dark_current_residual(J_mA, V, Rp_Ohm):
        """Residual function for implicit equation."""
        J_A = J_mA * 1e-3  # Convert to A/cm²
        V_diode = V - J_A * Rs_fixed * area_cm2
        exp_term = np.exp(q * V_diode / (n_id_fixed * kB * temp_K))
        J_diode = J0_A * (exp_term - 1)
        J_shunt = V_diode / (Rp_Ohm * area_cm2)
        J_total_A = J_diode + J_shunt
        return J_total_A * 1e3
    
    def objective(params):
        Rp_Ohm = params[0]
        if Rp_Ohm <= 0:
            return 1e10
        residuals = []
        for V, J_meas in zip(V_data, J_data_mA):
            J_calc = dark_current_residual(J_meas, V, Rp_Ohm)
            residuals.append((J_calc - J_meas)**2)
        return np.sum(residuals)
    
    def approx_dark_model(V, Rp_Ohm):
        """Approximate dark model assuming J*Rs is small for initial fitting."""
        results = []
        for v in V:
            J_guess = -J0_A * 1e3  # Initial guess in mA/cm²
            for _ in range(20):  # Newton iteration
                J_A = J_guess * 1e-3
                V_diode = v - J_A * Rs_fixed * area_cm2
                exp_term = np.exp(q * V_diode / (n_id_fixed * kB * temp_K))
                J_diode_A = J0_A * (exp_term - 1)
                J_shunt_A = V_diode / (Rp_Ohm * area_cm2)
                J_new_mA = (J_diode_A + J_shunt_A) * 1e3
                if abs(J_new_mA - J_guess) < 1e-6:
                    break
                J_guess = J_new_mA
            results.append(J_new_mA)
        return np.array(results)
    
    Rp_guess = 1000.0
    
    try:
        popt, pcov = curve_fit(
            approx_dark_model,
            V_data,
            J_data_mA,
            p0=[Rp_guess],
            bounds=([1.0], [1e6]),
            maxfev=5000
        )
        Rp_fit = popt[0]
        fit_success = True
    except Exception as e:
        print(f"Curve fitting failed: {e}")
        print("Attempting optimization fallback...")
        result = minimize(
            objective,
            x0=[Rp_guess],
            bounds=[(1.0, 1e6)],
            method='L-BFGS-B'
        )
        Rp_fit = result.x[0]
        fit_success = result.success
    
    # Calculate R² and fitted curve
    J_fitted = approx_dark_model(V_data, Rp_fit)
    ss_res = np.sum((J_data_mA - J_fitted)**2)
    ss_tot = np.sum((J_data_mA - np.mean(J_data_mA))**2)
    R2 = 1 - ss_res / ss_tot if ss_tot > 0 else np.nan
    
    # Plot results
    plt.figure(figsize=(8, 6))
    plt.scatter(V_data, J_data_mA, s=30, alpha=0.6, label='Dark JV data')
    plt.plot(V_data, J_fitted, linewidth=2, color='red',
             label=f'Fit: Rp={Rp_fit:.1f}Ω   $R^2$={R2:.4f}')
    plt.xlabel("Voltage (V)")
    plt.ylabel("Current density (mA/cm²)")
    plt.title(f"Dark JV Fit with Fixed J₀={J0_fixed:.2e}mA/cm², n_id={n_id_fixed:.2f}, Rs={Rs_fixed:.2f}Ω")
    plt.legend(loc="best")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=160, bbox_inches="tight")
    plt.show()
    
    return {
        "Rp_Ohm": float(Rp_fit),
        "R2_dark_fit": float(R2),
        "J0_fixed_mAcm2": float(J0_fixed),
        "n_id_fixed": float(n_id_fixed),
        "Rs_fixed_Ohm": float(Rs_fixed),
        "fit_success": fit_success,
        "method": "fixed_params_fit_Rp_only"
    }


def fit_full_dark_model_all_params(
        df_dark: pd.DataFrame,
        J0_guess: float,
        n_id_guess: float,
        Rs_guess: float,
        Rp_guess: float,
        temp_K: float,
        area_cm2: float,
        save_path: Optional[str] = None
) -> Dict[str, Any]:
    """
    Fit all parameters (J0, n_id, Rs, Rp) simultaneously using dark JV curve.
    """
    V_data = np.asarray(df_dark["V"].values, dtype=np.float64)
    J_data_mA = np.asarray(df_dark["J_mAcm2"].values, dtype=np.float64)

    if area_cm2 <= 0:
        raise ValueError("area_cm2 must be > 0")

    # Warm-start storage across voltages
    last_J_A = 0.0  # A/cm^2

    def solve_dark_current(V, J0_mA, n_id, Rs_Ohm, Rp_Ohm):
        """Solve implicit dark current equation for J at given V and parameters."""
        nonlocal last_J_A
        J0_A = float(J0_mA) * 1e-3  # mA/cm^2 -> A/cm^2

        if n_id <= 0:
            return np.nan

        def implicit_equation(J_A):
            V_diode = V - J_A * Rs_Ohm * area_cm2
            exp_arg = np.clip(q * V_diode / (n_id * kB * temp_K), -100.0, 100.0)
            J_diode = J0_A * np.expm1(exp_arg)
            J_shunt = V_diode / (Rp_Ohm * area_cm2)
            return J_A - (J_diode + J_shunt)

        J_init = last_J_A
        J_solution_A = np.nan
        
        try:
            sol, infodict, ier, _ = fsolve(implicit_equation, J_init, full_output=True, xtol=1e-12, maxfev=200)
            if ier == 1 and np.isfinite(sol[0]):
                J_solution_A = sol[0]
            else:
                raise RuntimeError("fsolve did not converge")
        except Exception:
            # Fallback: damped fixed-point iteration
            J = J_init
            for _ in range(200):
                V_diode = V - J * Rs_Ohm * area_cm2
                exp_arg = np.clip(q * V_diode / (n_id * kB * temp_K), -100.0, 100.0)
                J_diode = J0_A * np.expm1(exp_arg)
                J_shunt = V_diode / (Rp_Ohm * area_cm2)
                J_new = J_diode + J_shunt
                J_new = 0.5 * J + 0.5 * J_new  # Damping
                if not np.isfinite(J_new):
                    break
                if abs(J_new - J) < 1e-10:
                    J = J_new
                    break
                J = J_new
            J_solution_A = J

        last_J_A = J_solution_A
        return float(J_solution_A * 1e3)  # back to mA/cm^2

    def model_function(V_array, J0_mA, n_id, Rs_Ohm, Rp_Ohm):
        nonlocal last_J_A
        last_J_A = 0.0  # reset warm start
        out = np.empty_like(V_array, dtype=np.float64)
        for i, V in enumerate(V_array):
            out[i] = solve_dark_current(float(V), J0_mA, n_id, Rs_Ohm, Rp_Ohm)
        return out

    p0 = [float(J0_guess), float(n_id_guess), float(Rs_guess), float(Rp_guess)]
    bounds_lower = [1e-17, 0.5, 0.0, 1.0]
    bounds_upper = [1e-3, 5.0, 1e3, 1e9]

    print("Starting full 4-parameter fitting on dark JV curve...")
    print(f"Initial guesses: J0={p0[0]:.2e} mA/cm², n_id={p0[1]:.2f}, Rs={p0[2]:.2f} Ω, Rp={p0[3]:.1f} Ω")

    fit_method = "curve_fit"
    fit_success = True
    J0_fit = n_id_fit = Rs_fit = Rp_fit = np.nan
    J0_err = n_id_err = Rs_err = Rp_err = np.nan

    try:
        popt, pcov = curve_fit(
            model_function,
            V_data,
            J_data_mA,
            p0=p0,
            bounds=(bounds_lower, bounds_upper),
            maxfev=20000,
            ftol=1e-10,
            xtol=1e-10
        )
        J0_fit, n_id_fit, Rs_fit, Rp_fit = [float(x) for x in popt]
        perr = np.sqrt(np.maximum(np.diag(pcov), 0.0))
        J0_err, n_id_err, Rs_err, Rp_err = [float(e) for e in perr]
    except Exception as e:
        print(f"curve_fit failed: {e}")
        print("Attempting least_squares fallback...")
        fit_method = "least_squares"
        fit_success = False

        def residuals(params):
            J0_mA, n_id, Rs_Ohm, Rp_Ohm = params
            return model_function(V_data, J0_mA, n_id, Rs_Ohm, Rp_Ohm) - J_data_mA

        ls = least_squares(
            residuals,
            x0=p0,
            bounds=(bounds_lower, bounds_upper),
            ftol=1e-10, xtol=1e-10, gtol=1e-10,
            max_nfev=50000,
            loss="soft_l1"
        )
        fit_success = ls.success
        J0_fit, n_id_fit, Rs_fit, Rp_fit = [float(x) for x in ls.x]

    print(f"Fitting complete: J0={J0_fit:.2e} mA/cm², n_id={n_id_fit:.2f}, Rs={Rs_fit:.2f} Ω, Rp={Rp_fit:.1f} Ω")

    J_fitted = model_function(V_data, J0_fit, n_id_fit, Rs_fit, Rp_fit)
    residuals = J_data_mA - J_fitted
    ss_res = float(np.sum(residuals**2))
    ss_tot = float(np.sum((J_data_mA - np.mean(J_data_mA))**2))
    R2 = float(1 - ss_res / ss_tot) if ss_tot > 0 else np.nan
    rmse = float(np.sqrt(np.mean(residuals**2)))

    # Plotting
    plt.figure(figsize=(10, 8))
    plt.scatter(V_data, J_data_mA, s=30, alpha=0.6, label='Dark JV data')
    idx = np.argsort(V_data)
    plt.plot(V_data[idx], np.asarray(J_fitted)[idx], linewidth=2, label=f'Full model fit\n$R^2$={R2:.4f}')
    plt.xlabel("Voltage (V)")
    plt.ylabel("Current density (mA/cm²)")
    plt.title("Full 4-Parameter Dark JV Fit")
    plt.legend(loc="best")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    if save_path:
        os.makedirs(os.path.dirname(save_path), exist_ok=True)
        plt.savefig(save_path, dpi=160, bbox_inches="tight")
    plt.show()
    plt.close()

    return {
        "J0_full_fit_mAcm2": J0_fit,
        "n_id_full_fit": n_id_fit,
        "Rs_full_fit_Ohm": Rs_fit,
        "Rp_full_fit_Ohm": Rp_fit,
        "J0_std_err": None if np.isnan(J0_err) else J0_err,
        "n_id_std_err": None if np.isnan(n_id_err) else n_id_err,
        "Rs_std_err": None if np.isnan(Rs_err) else Rs_err,
        "Rp_std_err": None if np.isnan(Rp_err) else Rp_err,
        "R2_full_fit": R2,
        "RMSE_mAcm2": rmse,
        "fit_method": fit_method,
        "fit_success": bool(fit_success),
        "initial_guesses": {
            "J0": float(J0_guess),
            "n_id": float(n_id_guess),
            "Rs": float(Rs_guess),
            "Rp": float(Rp_guess)
        },
        "method": "full_4param_simultaneous_fit"
    }

