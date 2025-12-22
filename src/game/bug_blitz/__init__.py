"""
Bug Blitz - A Galaga-style game with a hungry frog catching bugs!

Control a frog with your finger and catch descending bug swarms with your tongue.
"""

from .bug import Bug, BugType
from .bug_manager import BugManager
from .frog import Frog
from .renderer import BugBlitzRenderer
from .tongue import Tongue
from .ui_manager import BugBlitzUI

__all__ = [
    "Frog",
    "Tongue",
    "Bug",
    "BugType",
    "BugManager",
    "BugBlitzRenderer",
    "BugBlitzUI",
]
