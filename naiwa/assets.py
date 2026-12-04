from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap, QTransform

BASE_W = 110
BASE_H = 158

WALK_FRAMES = 8
RUN_FRAMES = 8
LAUGH_FRAMES = 60


class Assets:
    """加载并缓存角色帧，按缩放比例预缩放，避免每帧重复计算。"""

    def __init__(self, root: Path) -> None:
        self.root = root
        self._raw: dict[str, QPixmap] = {}
        self._scaled: dict[tuple[str, float], list[QPixmap]] = {}
        self._mirrored: dict[tuple[str, float, int], QPixmap] = {}

    def _load_raw(self, relative: str, cache: bool = True) -> QPixmap:
        if not cache:
            return QPixmap(str(self.root / relative))
        if relative not in self._raw:
            self._raw[relative] = QPixmap(str(self.root / relative))
        return self._raw[relative]

    @staticmethod
    def _frame_names(kind: str) -> list[str]:
        if kind == "walk":
            return [f"Walk/walk_{i:03d}.png" for i in range(WALK_FRAMES)]
        if kind == "run":
            return [f"Run/run_{i:03d}.png" for i in range(RUN_FRAMES)]
        if kind == "laugh":
            return [f"Laugh/laugh_{i:03d}.png" for i in range(LAUGH_FRAMES)]
        return [f"{kind}.png"]

    def frames(self, kind: str, scale: float) -> list[QPixmap]:
        key = (kind, scale)
        if key not in self._scaled:
            width = round(BASE_W * scale)
            height = round(BASE_H * scale)
            scaled: list[QPixmap] = []
            for name in self._frame_names(kind):
                # 高清帧只在缩放时用一次，不常驻内存
                pixmap = self._load_raw(name, cache=False)
                scaled.append(
                    pixmap.scaled(
                        width,
                        height,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
            self._scaled[key] = scaled
        return self._scaled[key]

    def frame(self, kind: str, index: int, scale: float, facing: int) -> QPixmap:
        frames = self.frames(kind, scale)
        index %= len(frames)
        if facing >= 0:
            return frames[index]
        key = (kind, scale, index)
        if key not in self._mirrored:
            self._mirrored[key] = frames[index].transformed(
                QTransform().scale(-1, 1)
            )
        return self._mirrored[key]

    def preload(self, scale: float) -> None:
        for kind in ("idle", "mouth", "chew", "swallow", "walk", "run", "laugh"):
            self.frames(kind, scale)

    def icon(self) -> QPixmap:
        return self._load_raw("icon.png")
