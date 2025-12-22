"""
Frog Feast - A Galaga-style game with a hungry frog catching bugs!

Control a frog with your finger and catch descending bug swarms with your tongue.
"""

from .bug import Bug, BugType
from .bug_manager import BugManager
from .frog import Frog
from .renderer import FrogFeastRenderer
from .tongue import Tongue
from .ui_manager import FrogFeastUI

__all__ = [
    "Frog",
    "Tongue",
    "Bug",
    "BugType",
    "BugManager",
    "FrogFeastRenderer",
    "FrogFeastUI",
]
