"""
Resistance and conductivity calculations.
"""

from typing import Dict

import numpy as np

from .constants import q, kB


def calculate_series_resistance_from_slope_nid(
    n_id_from_slope: float,
    Jgen_1sun: float,
    S_real: float,
    temp_K: float,
    area_cm2: float,
    thickness_cm: float
) -> Dict[str, float]:
    """
    Calculate series resistance parameters using n_id from shifted curve slope analysis.
    
    Parameters:
        n_id_from_slope: Ideality factor from slope of shifted curve at J=0
        Jgen_1sun: Generation current at 1-sun (mA/cm²)
        S_real: Measured slope at Voc from 1-sun JV curve (mA/cm²/V)
        temp_K: Temperature in Kelvin
        area_cm2: Device area in cm²
        thickness_cm: Device thickness in cm
    
    Returns:
        Dictionary with S0_pseudo, alpha, Rs_int, sigma
    """
    # Calculate pseudo slope using n_id from shifted curve
    # S0 = -(q / (n_id * kB * T)) * Jgen_1sun
    # Note: Jgen_1sun must be converted from mA/cm² to A/cm² for calculation
    Jgen_1sun_A = Jgen_1sun * 1e-3  # Convert mA/cm² to A/cm²
    
    S0_pseudo = -(q / (n_id_from_slope * kB * temp_K)) * Jgen_1sun_A
    
    # Convert S0_pseudo back to mA/cm²/V for consistency
    S0_pseudo_mA = S0_pseudo * 1e3
    
    # Calculate magnitudes for alpha calculation
    S0_mag = abs(S0_pseudo_mA)
    S_real_mag = abs(S_real)
    
    # Calculate alpha (dimensionless)
    alpha = S_real_mag / S0_mag if S0_mag > 0 else np.nan
    
    # Calculate internal series resistance (Ohms)
    # Rs_int = (1/alpha - 1) / (|S0| * area)
    # Need S0 in A/cm²/V for this calculation
    if alpha > 0 and S0_mag > 0:
        Rs_int = (1.0 / alpha - 1.0) / (abs(S0_pseudo) * area_cm2)
    else:
        Rs_int = np.nan
    
    # Calculate conductivity (S/cm)
    if Rs_int and not np.isnan(Rs_int) and Rs_int > 0:
        sigma = thickness_cm / (area_cm2 * Rs_int)
    else:
        sigma = np.nan
    
    return {
        "S0_pseudo_mAcm2_per_V": float(S0_pseudo_mA),
        "S0_pseudo_Acm2_per_V": float(S0_pseudo),
        "alpha_from_slope_nid": float(alpha),
        "Rs_int_from_slope_nid_Ohm": float(Rs_int) if np.isfinite(Rs_int) else np.nan,
        "sigma_from_slope_nid_S_per_cm": float(sigma) if np.isfinite(sigma) else np.nan,
        "n_id_used": float(n_id_from_slope)
    }

