from __future__ import annotations

import ctypes
import os
from ctypes import wintypes

FO_DELETE = 3

FOF_SILENT = 0x0004
FOF_NOCONFIRMATION = 0x0010
FOF_ALLOWUNDO = 0x0040
FOF_NOERRORUI = 0x0400
FOF_NOCONFIRMMKDIR = 0x0200


class SHFILEOPSTRUCTW(ctypes.Structure):
    _fields_ = [
        ("hwnd", wintypes.HWND),
        ("wFunc", wintypes.UINT),
        ("pFrom", wintypes.LPCWSTR),
        ("pTo", wintypes.LPCWSTR),
        ("fFlags", ctypes.c_uint16),
        ("fAnyOperationsAborted", wintypes.BOOL),
        ("hNameMappings", ctypes.c_void_p),
        ("lpszProgressTitle", wintypes.LPCWSTR),
    ]


def _norm(path: str) -> str:
    return os.path.abspath(path).rstrip("\\/")


def _protected_roots() -> list[str]:
    roots: list[str] = []
    for env in ("SystemRoot", "ProgramFiles", "ProgramFiles(x86)", "ProgramData"):
        value = os.environ.get(env)
        if value:
            roots.append(_norm(value))
    return roots


def guard_reason(path: str) -> str | None:
    """返回拒绝删除的原因代码；None 表示可以吃掉。"""
    target = _norm(path)
    drive, tail = os.path.splitdrive(target)
    if tail in ("", "\\"):
        return "drive_root"
    for root in _protected_roots():
        if target == root or target.startswith(root + os.sep):
            return "protected"
    home = os.environ.get("USERPROFILE")
    if home:
        if target.lower() == _norm(home).lower():
            return "home"
        for name in (
            "Desktop", "Downloads", "Documents", "Pictures", "Music", "Videos",
            "桌面", "下载", "文档", "图片", "音乐", "视频",
        ):
            if target.lower() == _norm(os.path.join(home, name)).lower():
                return "important"
    if os.getcwd().lower().startswith(target.lower() + os.sep):
        return "cwd"
    return None


def delete_to_recycle_bin(path: str) -> tuple[bool, str]:
    """用 Shell 的 FO_DELETE + FOF_ALLOWUNDO 删除，等价于资源管理器里按 Delete。"""
    if not os.path.exists(path):
        return False, "not_found"

    source = _norm(path)
    buffer = ctypes.create_unicode_buffer(source + "\0", len(source) + 2)

    operation = SHFILEOPSTRUCTW()
    operation.hwnd = None
    operation.wFunc = FO_DELETE
    operation.pFrom = ctypes.cast(buffer, wintypes.LPCWSTR)
    operation.pTo = None
    operation.fFlags = (
        FOF_ALLOWUNDO
        | FOF_NOCONFIRMATION
        | FOF_SILENT
        | FOF_NOERRORUI
        | FOF_NOCONFIRMMKDIR
    )

    try:
        shell = ctypes.windll.shell32
        shell.SHFileOperationW.argtypes = [
            ctypes.POINTER(SHFILEOPSTRUCTW)
        ]
        shell.SHFileOperationW.restype = ctypes.c_int
        result = shell.SHFileOperationW(ctypes.byref(operation))
    except Exception as exc:  # pragma: no cover - 极端环境
        return False, "exception"

    if result != 0:
        return False, f"shell:{result}"
    if operation.fAnyOperationsAborted:
        return False, "aborted"
    if os.path.exists(source):
        return False, "still_there"
    return True, ""


def is_network_path(path: str) -> bool:
    """网络位置通常不进回收站，删掉就找不回来了，需要提前提醒。"""
    absolute = os.path.abspath(path)
    if absolute.startswith("\\\\"):
        return True
    drive = os.path.splitdrive(absolute)[0]
    if not drive:
        return False
    try:
        return ctypes.windll.kernel32.GetDriveTypeW(drive + "\\") == 4
    except Exception:
        return False
