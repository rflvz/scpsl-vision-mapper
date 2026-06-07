"""Windows helpers for finding physical capture bounds.

Windows DPI scaling can return logical window coordinates to non-DPI-aware
processes. ``mss`` captures physical desktop pixels, so mixing logical bounds
with physical capture coordinates cuts the image on QHD/4K setups.
"""

from __future__ import annotations


def looks_dpi_scaled(
    width: int,
    height: int,
    expected_width: int,
    expected_height: int,
    tolerance: float = 0.02,
) -> bool:
    """Return true when a rect looks like a uniformly DPI-scaled native size."""
    if width <= 0 or height <= 0:
        return False

    scale_x = expected_width / width
    scale_y = expected_height / height
    if scale_x <= 1.0 or scale_y <= 1.0:
        return False

    return abs(scale_x - scale_y) <= tolerance


def enable_process_dpi_awareness() -> None:
    """Ask Windows to return physical pixels for window bounds.

    Safe to call repeatedly. On unsupported platforms/APIs, it silently falls
    back; capture can still work, but bounds may be logical under display
    scaling.
    """
    try:
        import ctypes

        # Prefer per-monitor DPI awareness when available (Windows 8.1+).
        shcore = ctypes.windll.shcore
        result = shcore.SetProcessDpiAwareness(2)  # PROCESS_PER_MONITOR_DPI_AWARE
        if result == 0:
            return
    except Exception:
        pass

    try:
        import ctypes

        ctypes.windll.user32.SetProcessDPIAware()
    except Exception:
        pass
