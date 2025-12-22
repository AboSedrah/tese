"""
Point detection modules for tracking finger position in Frog Feast.
Uses index finger tip position to control horizontal movement.
"""

from .frame_preprocessor import FramePreprocessor
from .point_tracker import PointTracker

__all__ = ["PointTracker", "FramePreprocessor"]
