"""目标文件身上的高亮圈：奶蛙跑过去问「吃掉吗」的时候，圈住那个图标。"""

from __future__ import annotations

import math

from PySide6.QtCore import QPoint, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QWidget

SIZE = 132
PERIOD_MS = 1100


class Spotlight(QWidget):
    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowTransparentForInput
            | Qt.WindowType.NoDropShadowWindowHint,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setFixedSize(SIZE, SIZE)
        self._phase = 0.0
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)

    def _tick(self) -> None:
        self._phase = (self._phase + 33 / PERIOD_MS) % 1.0
        self.update()

    def show_at(self, point: QPoint) -> None:
        self.move(point - QPoint(SIZE // 2, SIZE // 2))
        self._phase = 0.0
        self.show()
        self.raise_()
        if not self._timer.isActive():
            self._timer.start()

    def hide_spot(self) -> None:
        self._timer.stop()
        self.hide()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        center = QRectF(0, 0, SIZE, SIZE).center()

        pulse = (math.sin(self._phase * math.tau) + 1.0) / 2.0
        base = SIZE * 0.5
        radius = base * (0.56 + 0.10 * pulse)

        glow = QColor(246, 166, 35, int(26 + 22 * pulse))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(glow)
        painter.drawEllipse(center, radius, radius)

        pen = QPen(QColor(246, 166, 35, int(150 + 90 * pulse)), 2.6)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(center, radius, radius)

        # 四个小刻度，让它看起来像「锁定」而不是普通圆圈
        tick = QPen(QColor(255, 255, 255, int(120 + 80 * pulse)), 2.0)
        painter.setPen(tick)
        for angle in (45, 135, 225, 315):
            rad = math.radians(angle)
            inner = radius + 4
            outer = radius + 11
            painter.drawLine(
                int(center.x() + math.cos(rad) * inner),
                int(center.y() + math.sin(rad) * inner),
                int(center.x() + math.cos(rad) * outer),
                int(center.y() + math.sin(rad) * outer),
            )
