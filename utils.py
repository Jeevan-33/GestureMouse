
"""Reusable utility functions for GestureMouse."""


def clamp(value, minimum, maximum):
    """Keep a value inside a specified range."""

    return max(
        minimum,
        min(value, maximum)
    )
