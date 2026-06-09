"""Window-bound discovery for visible Windows applications."""

from __future__ import annotations

import ctypes
from ctypes import wintypes

from scpsl_vision.capture.screen_grabber import CaptureRegion
from scpsl_vision.capture.window_bounds import enable_process_dpi_awareness


class _Rect(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


def find_window_for_process(process_name: str) -> tuple[int, CaptureRegion] | None:
    """Find the first visible top-level window for ``process_name`` on Windows."""
    enable_process_dpi_awareness()

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    psapi = ctypes.windll.psapi

    enum_windows_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    matches: list[tuple[int, CaptureRegion]] = []

    def callback(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True

        process_id = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id))
        process = kernel32.OpenProcess(0x0410, False, process_id.value)
        if not process:
            return True

        try:
            buffer = ctypes.create_unicode_buffer(260)
            if psapi.GetModuleBaseNameW(process, None, buffer, len(buffer)) == 0:
                return True
            exe_name = buffer.value
        finally:
            kernel32.CloseHandle(process)

        if exe_name.lower().removesuffix(".exe") != process_name.lower():
            return True

        rect = _Rect()
        if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return True

        width = int(rect.right - rect.left)
        height = int(rect.bottom - rect.top)
        if width <= 0 or height <= 0:
            return True

        matches.append(
            (
                int(hwnd),
                CaptureRegion(
                    left=int(rect.left),
                    top=int(rect.top),
                    width=width,
                    height=height,
                ),
            )
        )
        return False

    user32.EnumWindows(enum_windows_proc(callback), 0)
    return matches[0] if matches else None


def find_window_title_for_process(process_name: str) -> str | None:
    """Find the visible top-level window title for ``process_name``."""
    enable_process_dpi_awareness()

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    psapi = ctypes.windll.psapi

    enum_windows_proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    matches: list[str] = []

    def callback(hwnd: int, _lparam: int) -> bool:
        if not user32.IsWindowVisible(hwnd):
            return True

        process_id = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process_id))
        process = kernel32.OpenProcess(0x0410, False, process_id.value)
        if not process:
            return True

        try:
            buffer = ctypes.create_unicode_buffer(260)
            if psapi.GetModuleBaseNameW(process, None, buffer, len(buffer)) == 0:
                return True
            exe_name = buffer.value
        finally:
            kernel32.CloseHandle(process)

        if exe_name.lower().removesuffix(".exe") != process_name.lower():
            return True

        title_length = user32.GetWindowTextLengthW(hwnd)
        title_buffer = ctypes.create_unicode_buffer(title_length + 1)
        user32.GetWindowTextW(hwnd, title_buffer, len(title_buffer))
        title = title_buffer.value
        if title:
            matches.append(title)
            return False
        return True

    user32.EnumWindows(enum_windows_proc(callback), 0)
    return matches[0] if matches else None


def try_focus_window(hwnd: int) -> None:
    """Best-effort bring a window to the foreground before desktop capture."""
    user32 = ctypes.windll.user32
    user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    user32.SetForegroundWindow(hwnd)
