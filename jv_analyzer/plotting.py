"""
Plotting functions for JV curve visualization.
"""

from typing import Dict, Optional

import matplotlib.pyplot as plt
import pandas as pd

from .config import JVConfig
from .io import read_jv_excel


def plot_combined_iv_curves(files_dict: Dict[str, str], cfg: JVConfig, save_path: Optional[str] = None):
    """
    Plot all IV curves together, ordered from lowest to highest light intensity.
    """
    # Sort by numeric value of keys (light intensities)
    sorted_items = sorted(files_dict.items(), key=lambda x: float(x[0]))
    
    plt.figure(figsize=(8, 6))
    
    for intensity, file_path in sorted_items:
        try:
            df, _ = read_jv_excel(file_path, cfg)
            plt.plot(df["V"], df["J_mAcm2"], linewidth=1.8, label=f"{intensity} sun")
        except Exception as e:
            print(f"Warning: Could not plot {file_path}: {e}")
    
    plt.axhline(0, color='black', linewidth=0.8, alpha=0.5)
    plt.axvline(0, color='black', linewidth=0.8, alpha=0.5)
    plt.xlabel("Voltage (V)")
    plt.ylabel("Current density (mA/cm²)")
    plt.title("IV Curves at Different Light Intensities")
    plt.legend(loc="best")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=160, bbox_inches="tight")
    plt.show()


def plot_1sun_iv_with_parameters(one_sun_file: str, valid_summary: pd.DataFrame, cfg: JVConfig, save_path: Optional[str] = None):
    """
    Plot 1 sun IV curve with (Voc, Jgen) parameter points from all intensities.
    """
    # Load 1 sun data
    df_1sun, _ = read_jv_excel(one_sun_file, cfg)
    
    plt.figure(figsize=(8, 6))
    
    # Plot 1 sun IV curve
    plt.plot(df_1sun["V"], df_1sun["J_mAcm2"], linewidth=2.0, color='blue', label="1 sun IV curve")
    
    # Plot (Voc, Jgen) points from all intensities
    # Sort by intensity for consistent coloring
    sorted_summary = valid_summary.sort_values('intensity', key=lambda x: x.astype(float))
    
    colors = plt.cm.viridis(np.linspace(0, 1, len(sorted_summary)))
    for i, (_, row) in enumerate(sorted_summary.iterrows()):
        plt.scatter(row["Voc_V"], row["Jgen_mAcm2"], 
                   s=80, color=colors[i], edgecolor='black', linewidth=1,
                   label=f"{row['intensity']} sun: (Voc={row['Voc_V']:.3f}V, Jgen={row['Jgen_mAcm2']:.2e}mA/cm²)")
    
    plt.axhline(0, color='black', linewidth=0.8, alpha=0.5)
    plt.axvline(0, color='black', linewidth=0.8, alpha=0.5)
    plt.xlabel("Voltage (V)")
    plt.ylabel("Current density (mA/cm²)")
    plt.title("1 Sun IV Curve with Extracted Parameters (Voc, Jgen)")
    plt.legend(loc="best", fontsize=9)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    
    if save_path:
        plt.savefig(save_path, dpi=160, bbox_inches="tight")
    plt.show()

