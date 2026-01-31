"""
claude-session-compactor

Compress Claude Code conversation logs, save 60-98% storage space
while preserving what matters.
"""

__version__ = "0.1.0"
__author__ = "Kevin Liu"

from .compactor import SessionCompactor
from .analyzer import SessionAnalyzer
from .stats import TokenStats

__all__ = ["SessionCompactor", "SessionAnalyzer", "TokenStats", "__version__"]
