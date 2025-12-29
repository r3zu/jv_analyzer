"""
Configuration dataclass for JV curve analysis.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class JVConfig:
    """Configuration for JV curve analysis."""
    area_cm2: float
    temperature_K: float
    thickness_cm: float
    sheet_name: Optional[object] = 0

