from enum import StrEnum, auto


class Quality(StrEnum):
    """Quality categories for weather data measurements."""

    HIGH = auto()
    """High-quality measurement."""
    MEDIUM = auto()
    """Medium-quality measurement."""
    LOW = auto()
    """Low-quality measurement."""
    UNKNOWN = auto()
    """Unknown quality measurement."""
