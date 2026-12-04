from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetrics, QGuiApplication, QPainter, QPen
from PySide6.QtWidgets import QWidget


class PointPicker(QWidget):
    """全屏点选层：让用户指出文件图标在屏幕上的位置，奶蛙好走过去。"""

    chosen = Signal(QPoint)
    skipped = Signal()
    in_place = Signal()

    def __init__(self, title: str, hint: str) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.NoDropShadowWindowHint,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self._title = title
        self._hint = hint

    # ---------- 生命周期 ----------

    def start(self) -> None:
        screen = QGuiApplication.primaryScreen()
        self.setGeometry(screen.virtualGeometry())
        self.show()
        self.raise_()
        self.activateWindow()
        self.setFocus(Qt.FocusReason.OtherFocusReason)
        self.grabKeyboard()

    def closeEvent(self, event) -> None:
        self.releaseKeyboard()
        super().closeEvent(event)

    # ---------- 交互 ----------

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.chosen.emit(event.globalPosition().toPoint())
            self.close()
        elif event.button() == Qt.MouseButton.RightButton:
            self.skipped.emit()
            self.close()

    def keyPressEvent(self, event) -> None:
        key = event.key()
        if key == Qt.Key.Key_Escape:
            self.skipped.emit()
            self.close()
        elif key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.in_place.emit()
            self.close()
        else:
            super().keyPressEvent(event)

    # ---------- 绘制 ----------

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 32))

        screen = QGuiApplication.screenAt(self.cursor().pos()) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        local = self.mapFromGlobal(area.topLeft())

        font = QFont("Microsoft YaHei UI", 10)
        small = QFont("Microsoft YaHei UI", 9)
        metrics = QFontMetrics(font)
        small_metrics = QFontMetrics(small)

        line1 = self._title
        if metrics.horizontalAdvance(line1) > 520:
            line1 = metrics.elidedText(line1, Qt.TextElideMode.ElideMiddle, 520)
        line2 = self._hint

        width = max(metrics.horizontalAdvance(line1), small_metrics.horizontalAdvance(line2)) + 52
        height = 74
        x = local.x() + (area.width() - width) // 2
        y = local.y() + 46

        card = QRectF(x, y, width, height)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(0, 0, 0, 40))
        painter.drawRoundedRect(card.translated(0, 4), 18, 18)
        painter.setBrush(QColor(255, 255, 255, 246))
        painter.setPen(QPen(QColor(0, 0, 0, 24), 1))
        painter.drawRoundedRect(card, 18, 18)

        painter.setPen(QColor(28, 28, 32))
        painter.setFont(font)
        painter.drawText(
            QRectF(x, y + 12, width, 24),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
            line1,
        )
        painter.setPen(QColor(120, 120, 128))
        painter.setFont(small)
        painter.drawText(
            QRectF(x, y + 38, width, 24),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
            line2,
        )
