"""无界面冒烟测试：CI 里跑，确认模块能导入、窗口能构造、两套文案齐全。"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from naiwa.assets import Assets
from naiwa.config import Config, assets_dir
from naiwa.i18n import I18n
from naiwa.pet import PetWindow
from naiwa.sound import Sound


def main() -> int:
    app = QApplication([])
    i18n = I18n("zh")
    assets = Assets(assets_dir())
    pet = PetWindow(Config(), assets, Sound(assets_dir(), muted=True), i18n)
    pet.show()

    for lang in ("zh", "en"):
        i18n.set_lang(lang)
        for key in ("app.title", "menu.settings", "settings.language", "bubble.eat_one"):
            assert i18n.t(key), key

    assert len(assets.frames("walk", 1.5)) == 8
    assert len(assets.frames("laugh", 1.5)) == 60

    QTimer.singleShot(250, app.quit)
    app.exec()
    print("smoke ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
