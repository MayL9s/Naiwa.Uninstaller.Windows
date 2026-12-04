"""测量从启动到窗口出现的时间，用于对比 onefile / onedir。"""
from __future__ import annotations

import ctypes
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

TITLE = "奶蛙文件删除器"
user32 = ctypes.WinDLL("user32", use_last_error=True)
EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def visible_titled_window(title: str) -> bool:
    found = []

    def callback(hwnd, _):
        if not user32.IsWindowVisible(hwnd):
            return True
        buffer = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(hwnd, buffer, 256)
        if buffer.value == title:
            found.append(hwnd)
            return False
        return True

    user32.EnumWindows(EnumWindowsProc(callback), 0)
    return bool(found)


def measure(exe: Path, runs: int = 3) -> list[float]:
    results = []
    for _ in range(runs):
        subprocess.run(
            ["taskkill", "/F", "/T", "/IM", exe.name],
            capture_output=True,
        )
        time.sleep(0.8)

        started = time.perf_counter()
        process = subprocess.Popen([str(exe)], cwd=str(exe.parent))
        deadline = started + 20
        while time.perf_counter() < deadline:
            if visible_titled_window(TITLE):
                results.append((time.perf_counter() - started) * 1000)
                break
            time.sleep(0.02)
        else:
            results.append(float("nan"))

        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(process.pid)],
            capture_output=True,
        )
        time.sleep(0.6)
    return results


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: bench_startup.py <exe> [runs]")
        return 1
    exe = Path(sys.argv[1]).resolve()
    runs = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    samples = measure(exe, runs)
    shown = ", ".join(f"{value:.0f}" for value in samples)
    print(f"{exe}: {shown} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
