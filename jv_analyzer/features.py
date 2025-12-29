"""
Feature extraction functions for JV curves.
"""

from typing import Tuple, Dict, Any

import numpy as np
import pandas as pd


def estimate_voc(df: pd.DataFrame) -> Tuple[float, float]:
    """
    Estimate open-circuit voltage (Voc) where current density crosses zero.
    
    Returns:
        Tuple of (Voc, slope) where Voc is in V and slope is in mA/cm²/V
    """
    V = df["V"].values
    J = df["J_mAcm2"].values
    sign = np.sign(J)
    idx_cross = np.where(np.diff(sign) != 0)[0]
    
    if len(idx_cross) == 0:
        i0 = int(np.argmin(np.abs(J)))
        i_lo = max(0, i0 - 2)
        i_hi = min(len(V) - 1, i0 + 2)
    else:
        candidates = []
        for i in idx_cross:
            v_mid = 0.5 * (V[i] + V[i + 1])
            if -0.2 <= v_mid <= 2.5:
                candidates.append(i)
        i_cross = candidates[0] if candidates else idx_cross[0]
        i_lo = max(0, i_cross - 2)
        i_hi = min(len(V) - 1, i_cross + 3)
    
    coeffs = np.polyfit(V[i_lo:i_hi + 1], J[i_lo:i_hi + 1], 1)
    slope = coeffs[0]
    intercept = coeffs[1]
    Voc = -intercept / slope
    
    return float(Voc), float(slope)


def estimate_jgen_simple(df: pd.DataFrame) -> Tuple[float, Dict[str, Any]]:
    """
    Simple Jgen estimation: use J at minimum voltage.
    
    Returns:
        Tuple of (Jgen, info_dict) where Jgen is in mA/cm²
    """
    V = df["V"].values
    J = df["J_mAcm2"].values
    
    # Find index of minimum voltage
    min_v_idx = np.argmin(V)
    min_voltage = V[min_v_idx]
    j_at_min_v = J[min_v_idx]
    
    # Jgen should be positive (generation current)
    Jgen = -float(j_at_min_v)
    
    info = {
        "method": "min_voltage",
        "V_window": (float(min_voltage), float(min_voltage)),
        "min_voltage_V": float(min_voltage)
    }
    
    return Jgen, info


def real_slope_at_voc(df: pd.DataFrame, Voc: float, window_pts: int = 9) -> float:
    """
    Calculate the actual slope of the J-V curve at Voc.
    
    Parameters:
        df: DataFrame with V and J_mAcm2 columns
        Voc: Open-circuit voltage in V
        window_pts: Number of points to use for linear fit (default: 9)
    
    Returns:
        Slope in mA/cm²/V
    """
    V = df["V"].values
    J = df["J_mAcm2"].values
    idx = int(np.argmin(np.abs(V - Voc)))
    half = max(2, window_pts // 2)
    i0 = max(0, idx - half)
    i1 = min(len(V) - 1, idx + half)
    coeffs = np.polyfit(V[i0:i1 + 1], J[i0:i1 + 1], 1)
    return float(coeffs[0])

