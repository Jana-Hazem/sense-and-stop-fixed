"""Compatibility import for code written against the former ``src.data`` path.

New code should import sensor utilities from ``src.forward.sensors``. This
module intentionally contains no machine-specific paths or duplicate logic.
"""
from src.forward.sensors import make_sensors

__all__ = ["make_sensors"]
