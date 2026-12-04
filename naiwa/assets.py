from __future__ import annotations

import math
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QPixmap, QTransform

BASE_W = 110          # 角色身体的设计宽度（各帧原始画布）
CANVAS_W = 126        # 实际窗口画布，两侧各留 8px 给举手这类宽姿势
BASE_H = 158

WALK_FRAMES = 8
RUN_FRAMES = 8
SPIN_FRAMES = 4
LAUGH_FRAMES = 60


class Assets:
    """加载并缓存角色帧，按缩放比例预缩放，避免每帧重复计算。"""

    def __init__(self, root: Path) -> None:
        self.root = root
        self._raw: dict[str, QPixmap] = {}
        self._scaled: dict[tuple[str, float], list[QPixmap]] = {}
        self._mirrored: dict[tuple[str, float, int], QPixmap] = {}
        self._rotated: dict[tuple[str, int, int, int], QPixmap] = {}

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
        if kind == "spin":
            return [f"Spin/spin_{i:03d}.png" for i in range(SPIN_FRAMES)]
        if kind == "laugh":
            return [f"Laugh/laugh_{i:03d}.png" for i in range(LAUGH_FRAMES)]
        return [f"{kind}.png"]

    def frames(self, kind: str, scale: float) -> list[QPixmap]:
        key = (kind, scale)
        if key not in self._scaled:
            width = round(CANVAS_W * scale)
            height = round(BASE_H * scale)
            scaled: list[QPixmap] = []
            for name in self._frame_names(kind):
                # 高清帧只在缩放时用一次，不常驻内存
                pixmap = self._load_raw(name, cache=False).scaledToHeight(
                    height, Qt.TransformationMode.SmoothTransformation
                )
                canvas = QPixmap(width, height)
                canvas.fill(Qt.GlobalColor.transparent)
                painter = QPainter(canvas)
                painter.drawPixmap((width - pixmap.width()) // 2, height - pixmap.height(), pixmap)
                painter.end()
                scaled.append(canvas)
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

    def rotated(self, kind: str, index: int, scale: float, facing: int, angle: float) -> QPixmap:
        """按角度旋转的帧：先在放大的画布上转，再缩回窗口大小，避免转出去被切掉。"""
        step = int(round(angle))
        if step == 0:
            return self.frame(kind, index, scale, facing)
        key = (kind, index, facing, step)
        if key in self._rotated:
            return self._rotated[key]

        base = self.frame(kind, index, scale, facing)
        width, height = base.width(), base.height()
        diag = int(math.hypot(width, height)) + 6
        canvas = QPixmap(diag, diag)
        canvas.fill(Qt.GlobalColor.transparent)
        painter = QPainter(canvas)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.translate(diag / 2.0, diag / 2.0)
        painter.rotate(step)
        painter.drawPixmap(-width // 2, -height // 2, base)
        painter.end()

        self._rotated[key] = canvas
        return canvas

    def preload(self, scale: float) -> None:
        for kind in ("idle", "mouth", "chew", "swallow", "point", "cheer", "walk", "run", "spin", "laugh"):
            self.frames(kind, scale)

    def icon(self) -> QPixmap:
        return self._load_raw("icon.png")
