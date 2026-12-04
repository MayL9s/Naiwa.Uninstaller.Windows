"""记一下鼠标左键按下的位置。

拖文件的时候，源窗口和图标位置都在别的进程里（资源管理器、桌面），
OLE 的拖放数据里只有文件路径，没有坐标。但「按下左键」这一步一定会发生在
文件图标上，所以用个低级鼠标钩子把它记下来，拖到奶蛙身上时再取用。

只记录左键按下的屏幕坐标和时间，不碰键盘、不记录移动轨迹、不落盘。
"""

from __future__ import annotations

import ctypes
import time
from ctypes import wintypes

from PySide6.QtCore import QPoint

from .desktop import _physical_to_logical

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

WH_MOUSE_LL = 14
WM_LBUTTONDOWN = 0x0201


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class _MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("pt", _POINT),
        ("mouseData", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_void_p),
    ]


class ClickTracker:
    """低级鼠标钩子：只留「最后一次左键按下」的坐标。"""

    def __init__(self, max_age: float = 90.0) -> None:
        self.max_age = max_age
        self._last_physical: tuple[int, int, float] | None = None
        self._last_logical: tuple[int, int, float] | None = None
        self._hook = None
        self._proc = None

    # ---------- 生命周期 ----------

    def start(self) -> bool:
        if self._hook:
            return True
        try:
            user32.SetWindowsHookExW.argtypes = [
                ctypes.c_int, ctypes.c_void_p, wintypes.HMODULE, wintypes.DWORD
            ]
            user32.SetWindowsHookExW.restype = ctypes.c_void_p
            user32.CallNextHookEx.argtypes = [
                ctypes.c_void_p, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM
            ]
            user32.CallNextHookEx.restype = ctypes.c_ssize_t
            user32.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]
            user32.UnhookWindowsHookEx.restype = wintypes.BOOL

            hookproc = ctypes.WINFUNCTYPE(
                ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM
            )

            def _callback(code, wparam, lparam):
                if code == 0 and wparam == WM_LBUTTONDOWN:
                    try:
                        info = ctypes.cast(
                            lparam, ctypes.POINTER(_MSLLHOOKSTRUCT)
                        ).contents
                        self._last_physical = (info.pt.x, info.pt.y, time.monotonic())
                    except Exception:
                        pass
                return user32.CallNextHookEx(None, code, wparam, lparam)

            self._proc = hookproc(_callback)
            self._hook = user32.SetWindowsHookExW(WH_MOUSE_LL, self._proc, None, 0)
            return bool(self._hook)
        except Exception:
            self._hook = None
            return False

    def stop(self) -> None:
        if self._hook:
            try:
                user32.UnhookWindowsHookEx(self._hook)
            except Exception:
                pass
        self._hook = None
        self._proc = None

    # ---------- 取值 ----------

    def recent_origin(self) -> QPoint | None:
        """返回最近一次按下的逻辑坐标；太旧就当作没有。"""
        now = time.monotonic()
        candidates = []
        if self._last_physical is not None:
            x, y, stamp = self._last_physical
            candidates.append((stamp, lambda: _physical_to_logical(x, y)))
        if self._last_logical is not None:
            x, y, stamp = self._last_logical
            candidates.append((stamp, lambda: QPoint(x, y)))
        if not candidates:
            return None
        stamp, build = max(candidates, key=lambda item: item[0])
        if now - stamp > self.max_age:
            return None
        return build()

    def clear(self) -> None:
        self._last_physical = None
        self._last_logical = None

    def mark(self, point: QPoint) -> None:
        """外部已知起点时手动写一条，钩子没装上也有个兜底。"""
        self._last_logical = (point.x(), point.y(), time.monotonic())
