from __future__ import annotations

import winsound
from pathlib import Path


class Sound:
    """用 winsound 播放随包的 WAV，避免为音效引入额外依赖。"""

    def __init__(self, root: Path, muted: bool = False) -> None:
        self.root = root
        self.muted = muted

    def play(self, name: str, loop: bool = False) -> None:
        if self.muted:
            return
        path = self.root / name
        if not path.exists():
            return
        try:
            flags = winsound.SND_FILENAME | winsound.SND_ASYNC
            if loop:
                flags |= winsound.SND_LOOP
            winsound.PlaySound(str(path), flags)
        except Exception:
            pass

    def stop(self) -> None:
        try:
            winsound.PlaySound(None, winsound.SND_PURGE)
        except Exception:
            pass
