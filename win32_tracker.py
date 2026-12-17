"""Win32 desktop environment tracker: DPI awareness, cursor, taskbar, and open windows."""

from __future__ import annotations

import ctypes
from ctypes import wintypes
from dataclasses import dataclass

import win32api
import win32con
import win32gui

DWMWA_EXTENDED_FRAME_BOUNDS = 9
DWMWA_CLOAKED = 14

_dwmapi = ctypes.windll.dwmapi
_user32 = ctypes.windll.user32

_IGNORED_CLASSES = frozenset(
    {
        "Progman",
        "WorkerW",
        "Shell_TrayWnd",
        "Shell_SecondaryTrayWnd",
        "NotifyIconOverflowWindow",
        "Windows.UI.Core.CoreWindow",
    }
)


@dataclass(frozen=True)
class WindowRect:
    """Visible screen-space bounds of an open desktop window."""

    hwnd: int
    title: str
    left: int
    top: int
    right: int
    bottom: int
    z_order: int

    @property
    def width(self) -> int:
        return self.right - self.left

    @property
    def height(self) -> int:
        return self.bottom - self.top


def enable_dpi_awareness() -> None:
    """Make screen coordinates match physical pixels across scaled Windows monitors."""
    try:
        # DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = -4
        _user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except Exception:
        try:
            _user32.SetProcessDPIAware()
        except Exception:
            pass


def get_cursor_pos() -> tuple[int, int]:
    """Return global (x, y) mouse cursor coordinates."""
    return win32api.GetCursorPos()


def get_work_area_for_point(x: int, y: int) -> tuple[int, int, int, int]:
    """Return (left, top, right, bottom) work area (excluding taskbar) for the monitor at (x, y)."""
    try:
        hmon = win32api.MonitorFromPoint((int(x), int(y)), win32con.MONITOR_DEFAULTTONEAREST)
        info = win32api.GetMonitorInfo(hmon)
        return tuple(info["Work"])
    except Exception:
        rect = win32gui.SystemParametersInfo(win32con.SPI_GETWORKAREA)
        return tuple(rect)


def get_virtual_screen_bounds() -> tuple[int, int, int, int]:
    """Return (left, top, right, bottom) spanning all monitors."""
    left = win32api.GetSystemMetrics(win32con.SM_XVIRTUALSCREEN)
    top = win32api.GetSystemMetrics(win32con.SM_YVIRTUALSCREEN)
    width = win32api.GetSystemMetrics(win32con.SM_CXVIRTUALSCREEN)
    height = win32api.GetSystemMetrics(win32con.SM_CYVIRTUALSCREEN)
    return left, top, left + width, top + height


def _is_cloaked(hwnd: int) -> bool:
    cloaked = ctypes.c_int(0)
    res = _dwmapi.DwmGetWindowAttribute(
        wintypes.HWND(hwnd),
        DWMWA_CLOAKED,
        ctypes.byref(cloaked),
        ctypes.sizeof(cloaked),
    )
    return res == 0 and cloaked.value != 0


def _get_extended_bounds(hwnd: int) -> tuple[int, int, int, int]:
    rect = wintypes.RECT()
    res = _dwmapi.DwmGetWindowAttribute(
        wintypes.HWND(hwnd),
        DWMWA_EXTENDED_FRAME_BOUNDS,
        ctypes.byref(rect),
        ctypes.sizeof(rect),
    )
    if res == 0:
        return rect.left, rect.top, rect.right, rect.bottom
    return win32gui.GetWindowRect(hwnd)


def get_visible_windows(exclude_hwnds: set[int] | None = None) -> list[WindowRect]:
    """Return visible non-minimized top-level windows ordered front-to-back."""
    excluded = exclude_hwnds or set()
    results: list[WindowRect] = []

    def _enum_cb(hwnd: int, _: int) -> bool:
        if hwnd in excluded:
            return True
        if not win32gui.IsWindowVisible(hwnd) or win32gui.IsIconic(hwnd):
            return True

        ex_style = win32gui.GetWindowLong(hwnd, win32con.GWL_EXSTYLE)
        if ex_style & win32con.WS_EX_TOOLWINDOW:
            return True

        cls_name = win32gui.GetClassName(hwnd)
        if cls_name in _IGNORED_CLASSES:
            return True

        title = win32gui.GetWindowText(hwnd)
        if not title:
            return True

        if _is_cloaked(hwnd):
            return True

        left, top, right, bottom = _get_extended_bounds(hwnd)
        w = right - left
        h = bottom - top
        # Ignore tiny helper windows
        if w < 120 or h < 80:
            return True

        results.append(
            WindowRect(
                hwnd=hwnd,
                title=title,
                left=left,
                top=top,
                right=right,
                bottom=bottom,
                z_order=len(results),
            )
        )
        return True

    win32gui.EnumWindows(_enum_cb, 0)
    return results
