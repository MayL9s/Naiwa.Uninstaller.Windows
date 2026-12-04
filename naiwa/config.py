from __future__ import annotations

import json
import os
import sys
from pathlib import Path

APP_NAME = "NaiwaWin"
APP_TITLE = "奶蛙文件删除器"

# 上传 GitHub 后把这里改成你的仓库地址，右键菜单里就会多出「项目主页」
PROJECT_URL = "https://github.com/MayL9s/Naiwa.Uninstaller.Windows"
VERSION = "1.3"


def bundle_root() -> Path:
    """资源根目录：打包后在 PyInstaller 的临时解包目录，源码运行时是工程根目录。"""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent.parent


def assets_dir() -> Path:
    return bundle_root() / "assets"


def executable_path() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve()
    return Path(sys.argv[0]).resolve()


def data_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    path = Path(base) / APP_NAME
    path.mkdir(parents=True, exist_ok=True)
    return path


CONFIG_PATH = data_dir() / "config.json"

DEFAULTS = {
    "x": None,
    "y": None,
    "scale": 1.5,
    "muted": False,
    "autostart": False,
    "welcome_shown": False,
    "on_top": True,
    "hide_fullscreen": True,
}


class Config:
    def __init__(self) -> None:
        self._data = dict(DEFAULTS)
        try:
            raw = json.loads(CONFIG_PATH.read_text("utf-8"))
            if isinstance(raw, dict):
                self._data.update(raw)
        except Exception:
            pass

    def get(self, key, default=None):
        value = self._data.get(key)
        return DEFAULTS.get(key) if value is None else value

    def set(self, key, value) -> None:
        self._data[key] = value
        self.save()

    def save(self) -> None:
        try:
            CONFIG_PATH.write_text(
                json.dumps(self._data, ensure_ascii=False, indent=2), "utf-8"
            )
        except Exception:
            pass


AUTOSTART_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
AUTOSTART_NAME = "NaiwaFileDeleter"


def set_autostart(enabled: bool) -> bool:
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, AUTOSTART_KEY, 0, winreg.KEY_SET_VALUE
        ) as key:
            if enabled:
                target = executable_path()
                if target.suffix.lower() in (".py", ".pyw"):
                    return False
                winreg.SetValueEx(
                    key, AUTOSTART_NAME, 0, winreg.REG_SZ, f'"{target}"'
                )
            else:
                try:
                    winreg.DeleteValue(key, AUTOSTART_NAME)
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False


def is_autostart_enabled() -> bool:
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, AUTOSTART_KEY) as key:
            winreg.QueryValueEx(key, AUTOSTART_NAME)
        return True
    except Exception:
        return False


CONTEXT_BASES = (
    r"Software\Classes\*\shell\NaiwaFeed",
    r"Software\Classes\Directory\shell\NaiwaFeed",
)


def _delete_tree(root: str) -> None:
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, root, 0, winreg.KEY_ALL_ACCESS) as key:
            while True:
                try:
                    child = winreg.EnumKey(key, 0)
                except OSError:
                    break
                _delete_tree(root + "\\" + child)
    except FileNotFoundError:
        return
    except OSError:
        return
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, root)
    except OSError:
        pass


def set_context_menu(enabled: bool) -> bool:
    """在资源管理器右键菜单里加/去掉「喂给奶蛙」。"""
    import winreg

    exe = executable_path()
    if enabled:
        if exe.suffix.lower() != ".exe":
            return False
        for base in CONTEXT_BASES:
            try:
                with winreg.CreateKey(winreg.HKEY_CURRENT_USER, base) as key:
                    winreg.SetValueEx(key, "MUIVerb", 0, winreg.REG_SZ, "喂给奶蛙")
                    winreg.SetValueEx(key, "Icon", 0, winreg.REG_SZ, f'"{exe}",0')
                with winreg.CreateKey(winreg.HKEY_CURRENT_USER, base + r"\command") as key:
                    winreg.SetValueEx(key, "", 0, winreg.REG_SZ, f'"{exe}" "%1"')
            except OSError:
                return False
        return True

    for base in CONTEXT_BASES:
        _delete_tree(base)
    return True


def is_context_menu_enabled() -> bool:
    import winreg

    exe = executable_path()
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, CONTEXT_BASES[0] + r"\command"
        ) as key:
            value, _ = winreg.QueryValueEx(key, "")
        return str(exe).lower() in value.lower()
    except Exception:
        return False
