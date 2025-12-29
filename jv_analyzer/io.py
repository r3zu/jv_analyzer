"""
I/O functions for reading JV data from Excel files.
"""

import re
from typing import Tuple, Dict, Any

import numpy as np
import pandas as pd

from .config import JVConfig


def read_jv_excel(excel_path: str, cfg: JVConfig) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """
    Read JV data from an Excel file with possible header metadata.
    
    Returns DataFrame with V, I_A, J_mAcm2 and metadata dictionary.
    """
    df_raw = pd.read_excel(excel_path, sheet_name=cfg.sheet_name, header=None, engine="openpyxl")
    
    # Detect numeric table start in first two columns
    # Use map() (pandas 2.1.0+) with fallback to applymap() for older versions
    try:
        numeric_mask = df_raw.iloc[:, :2].map(lambda x: isinstance(x, (int, float, np.floating)))
    except AttributeError:
        # Fallback for older pandas versions
        numeric_mask = df_raw.iloc[:, :2].applymap(lambda x: isinstance(x, (int, float, np.floating)))
    
    run, start_idx = 0, None
    for i in range(len(df_raw)):
        if bool(numeric_mask.iloc[i, 0]) and bool(numeric_mask.iloc[i, 1]):
            run += 1
            if run >= 10 and start_idx is None:
                start_idx = i - run + 1
        else:
            run = 0
    
    if start_idx is None:
        raise ValueError(f"Could not locate numeric JV table in file: {excel_path}")
    
    data = df_raw.iloc[start_idx:, :2].copy()
    data.columns = ["Voltage (V)", "Current (A)"]
    data = data.dropna().reset_index(drop=True)

    # Basic metadata parsing
    meta_rows = df_raw.iloc[:start_idx, :].astype(str).fillna("")
    meta_text = " ".join([" ".join([str(x) for x in row if str(x).strip() != ""]) for row in meta_rows.values])
    md = {"file": excel_path}
    
    m = re.search(r"Sample:\s*([^\s]+)", meta_text)
    md["sample"] = m.group(1) if m else None
    
    m = re.search(r"Measured:\s*([0-9\.\-/: ]+)", meta_text)
    md["measured"] = m.group(1).strip() if m else None
    
    m = re.search(r"Selected\s*Cell:\s*([^\n\r]+?)($|\s{2,})", meta_text)
    md["selected_cell"] = m.group(1).strip() if m else None

    df = pd.DataFrame({
        "V": pd.to_numeric(data["Voltage (V)"], errors="coerce"),
        "I_A": pd.to_numeric(data["Current (A)"], errors="coerce"),
    }).dropna().reset_index(drop=True)
    df["J_mAcm2"] = (df["I_A"] / cfg.area_cm2) * 1e3  # mA/cm²
    
    return df, md

