"""找桌面图标在哪：奶蛙要「跑到文件旁边」，就得知道图标的屏幕坐标。

只查桌面（Progman / WorkerW 里的 SysListView32），其它位置返回 None，
调用方自己决定退化成「就在原地问」。
"""

from __future__ import annotations

import ctypes
import os
from ctypes import wintypes

from PySide6.QtCore import QPoint
from PySide6.QtGui import QGuiApplication

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

PROCESS_VM = 0x0008 | 0x0010 | 0x0020 | 0x0400  # OPERATION | READ | WRITE | QUERY_INFORMATION
MEM_COMMIT = 0x1000
MEM_RESERVE = 0x2000
MEM_RELEASE = 0x8000
PAGE_READWRITE = 0x04

LVM_FIRST = 0x1000
LVM_GETITEMCOUNT = LVM_FIRST + 4
LVM_GETITEMPOSITION = LVM_FIRST + 16
LVM_GETITEMRECT = LVM_FIRST + 14
LVM_GETITEMTEXTW = LVM_FIRST + 115
LVIF_TEXT = 0x0001
LVIR_ICON = 1
MAX_TEXT = 260


class LVITEMW(ctypes.Structure):
    _fields_ = [
        ("mask", wintypes.UINT),
        ("iItem", ctypes.c_int),
        ("iSubItem", ctypes.c_int),
        ("state", wintypes.UINT),
        ("stateMask", wintypes.UINT),
        ("pszText", ctypes.c_void_p),
        ("cchTextMax", ctypes.c_int),
        ("iImage", ctypes.c_int),
        ("lParam", wintypes.LPARAM),
        ("iIndent", ctypes.c_int),
        ("iGroupId", ctypes.c_int),
        ("cColumns", wintypes.UINT),
        ("puColumns", ctypes.c_void_p),
        ("piColFmt", ctypes.c_void_p),
        ("iGroup", ctypes.c_int),
    ]


def _bind() -> None:
    """64 位下必须显式声明 argtypes，否则指针参数会被截成 32 位。"""
    user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
    user32.FindWindowW.restype = wintypes.HWND
    user32.FindWindowExW.argtypes = [
        wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR
    ]
    user32.FindWindowExW.restype = wintypes.HWND
    user32.EnumWindows.argtypes = [ctypes.c_void_p, wintypes.LPARAM]
    user32.EnumWindows.restype = wintypes.BOOL
    user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetClassNameW.restype = ctypes.c_int
    user32.GetWindowThreadProcessId.argtypes = [
        wintypes.HWND, ctypes.POINTER(wintypes.DWORD)
    ]
    user32.SendMessageW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM
    ]
    user32.SendMessageW.restype = ctypes.c_ssize_t
    user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
    user32.ClientToScreen.restype = wintypes.BOOL

    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.VirtualAllocEx.argtypes = [
        wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD
    ]
    kernel32.VirtualAllocEx.restype = ctypes.c_void_p
    kernel32.VirtualFreeEx.argtypes = [
        wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD
    ]
    kernel32.WriteProcessMemory.argtypes = [
        wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p,
        ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t),
    ]
    kernel32.WriteProcessMemory.restype = wintypes.BOOL
    kernel32.ReadProcessMemory.argtypes = [
        wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p,
        ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t),
    ]
    kernel32.ReadProcessMemory.restype = wintypes.BOOL


_bind()


def _defview() -> int:
    progman = user32.FindWindowW("Progman", None)
    if progman:
        view = user32.FindWindowExW(progman, 0, "SHELLDLL_DefView", None)
        if view:
            return view

    # 开了「显示桌面图标」之后，DefView 常被挪到某个 WorkerW 下面
    found: list[int] = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def _enum(hwnd, _):
        buf = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(hwnd, buf, 64)
        if buf.value == "WorkerW":
            view = user32.FindWindowExW(hwnd, 0, "SHELLDLL_DefView", None)
            if view:
                found.append(view)
        return True

    user32.EnumWindows(_enum, 0)
    return found[0] if found else 0


def _physical_to_logical(x: int, y: int) -> QPoint:
    """Win32 给的是物理像素；Qt 这边是逻辑像素，高 DPI 下要除一下。"""
    ratio = 1.0
    for screen in QGuiApplication.screens():
        geo = screen.geometry()
        dpr = screen.devicePixelRatio()
        if (
            geo.x() * dpr <= x < (geo.x() + geo.width()) * dpr
            and geo.y() * dpr <= y < (geo.y() + geo.height()) * dpr
        ):
            ratio = dpr
            break
    return QPoint(round(x / ratio), round(y / ratio))


def _item_center(process, listview, remote_pt, index: int):
    """先试图标矩形，取不到就退回单元格左上角。"""
    rect = wintypes.RECT()
    rect.left = LVIR_ICON
    if kernel32.WriteProcessMemory(
        process, ctypes.c_void_p(remote_pt), ctypes.byref(rect),
        ctypes.sizeof(rect), None,
    ):
        user32.SendMessageW(listview, LVM_GETITEMRECT, index, remote_pt)
        if kernel32.ReadProcessMemory(
            process, ctypes.c_void_p(remote_pt), ctypes.byref(rect),
            ctypes.sizeof(rect), None,
        ):
            return ((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)

    pos = wintypes.POINT()
    if not kernel32.WriteProcessMemory(
        process, ctypes.c_void_p(remote_pt), ctypes.byref(pos),
        ctypes.sizeof(pos), None,
    ):
        return None
    user32.SendMessageW(listview, LVM_GETITEMPOSITION, index, remote_pt)
    if not kernel32.ReadProcessMemory(
        process, ctypes.c_void_p(remote_pt), ctypes.byref(pos),
        ctypes.sizeof(pos), None,
    ):
        return None
    return (pos.x + 24, pos.y + 32)


def desktop_icon_center(path: str) -> QPoint | None:
    """返回桌面图标中心的逻辑坐标；找不到就 None。"""
    try:
        if not path or not os.path.exists(path):
            return None
        base = os.path.basename(path.rstrip("\\/"))
        if not base:
            return None
        # 桌面会把 .lnk / .url 的扩展名藏起来，两种写法都要认
        targets = {base.casefold(): 2}
        stem, _ext = os.path.splitext(base)
        if stem and stem.casefold() != base.casefold():
            # 资源管理器默认隐藏已知类型的扩展名，带扩展名对不上就退回纯名字
            targets[stem.casefold()] = 1

        view = _defview()
        if not view:
            return None
        listview = user32.FindWindowExW(view, 0, "SysListView32", None)
        if not listview:
            return None

        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(listview, ctypes.byref(pid))
        if not pid.value:
            return None

        process = kernel32.OpenProcess(PROCESS_VM, False, pid.value)
        if not process:
            return None

        remote = None
        try:
            size = ctypes.sizeof(LVITEMW) + MAX_TEXT * ctypes.sizeof(ctypes.c_wchar) + 64
            remote = kernel32.VirtualAllocEx(
                process, None, size, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE
            )
            if not remote:
                return None
            remote_item = remote
            remote_text = remote + ctypes.sizeof(LVITEMW) + 0
            remote_pt = remote + ctypes.sizeof(LVITEMW) + MAX_TEXT * 2 + 32

            count = user32.SendMessageW(listview, LVM_GETITEMCOUNT, 0, 0)
            if count <= 0 or count > 4096:
                return None

            best: tuple[int, int] | None = None
            item = LVITEMW()
            for index in range(count):
                ctypes.memset(ctypes.byref(item), 0, ctypes.sizeof(item))
                item.mask = LVIF_TEXT
                item.iItem = index
                item.iSubItem = 0
                item.pszText = ctypes.c_void_p(remote_text)
                item.cchTextMax = MAX_TEXT
                if not kernel32.WriteProcessMemory(
                    process, ctypes.c_void_p(remote_item), ctypes.byref(item),
                    ctypes.sizeof(item), None,
                ):
                    continue
                length = user32.SendMessageW(
                    listview, LVM_GETITEMTEXTW, index, remote_item
                )
                if length <= 0:
                    continue
                buffer = ctypes.create_unicode_buffer(MAX_TEXT)
                if not kernel32.ReadProcessMemory(
                    process, ctypes.c_void_p(remote_text), buffer,
                    MAX_TEXT * 2, None,
                ):
                    continue
                score = targets.get(buffer.value.casefold(), 0)
                if not score:
                    continue
                center = _item_center(process, listview, remote_pt, index)
                if center is None:
                    continue
                if score >= 2:
                    best = center
                    break
                if best is None:
                    best = center

            if best is None:
                return None
            point = wintypes.POINT(best[0], best[1])
            user32.ClientToScreen(listview, ctypes.byref(point))
            return _physical_to_logical(point.x, point.y)
        finally:
            if remote:
                kernel32.VirtualFreeEx(process, ctypes.c_void_p(remote), 0, MEM_RELEASE)
            kernel32.CloseHandle(process)
    except Exception:
        return None
