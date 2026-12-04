from __future__ import annotations

from PySide6.QtCore import QPoint, QPointF, QRect, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QColor,
    QGuiApplication,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
)
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

BUBBLE_W = 312
TAIL_H = 13
RADIUS = 16
PAD_X = 18
PAD_Y = 13

CARD_STYLE = """
QLabel#title {
    color: #1b1b1f;
    font-family: "Microsoft YaHei UI", "Microsoft YaHei", sans-serif;
    font-size: 13px;
    font-weight: 600;
}
QLabel#detail {
    color: #6f6f76;
    font-family: "Microsoft YaHei UI", "Microsoft YaHei", sans-serif;
    font-size: 11px;
}
QLabel#pop {
    color: #1b1b1f;
    font-family: "Microsoft YaHei UI", "Microsoft YaHei", sans-serif;
    font-size: 15px;
    font-weight: 700;
}
QPushButton {
    font-family: "Microsoft YaHei UI", "Microsoft YaHei", sans-serif;
    font-size: 12px;
    border: none;
    border-radius: 9px;
    padding: 6px 16px;
}
QPushButton#primary {
    background: #f6a623;
    color: #ffffff;
    font-weight: 600;
}
QPushButton#primary:hover { background: #ffb63f; }
QPushButton#primary:pressed { background: #e0941a; }
QPushButton#secondary {
    background: rgba(0, 0, 0, 0.06);
    color: #3a3a3f;
}
QPushButton#secondary:hover { background: rgba(0, 0, 0, 0.10); }
"""


class Bubble(QWidget):
    """奶蛙头顶的对话气泡，独立置顶窗口，避免点击穿透区域挡住桌面。"""

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.NoDropShadowWindowHint,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setFixedWidth(BUBBLE_W)
        self.setStyleSheet(CARD_STYLE)

        self._lay = QVBoxLayout(self)
        self._lay.setSpacing(7)
        self._tail_bottom = True
        self._tail_x = BUBBLE_W // 2
        self._anchor: QRect | None = None
        self._compact = False
        self._apply_margins()

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)
        self._token = 0

    # ---------- 外观 ----------

    def _apply_margins(self) -> None:
        if self._tail_bottom:
            self._lay.setContentsMargins(PAD_X, PAD_Y, PAD_X, PAD_Y + TAIL_H)
        else:
            self._lay.setContentsMargins(PAD_X, PAD_Y + TAIL_H, PAD_X, PAD_Y)

    def _clear(self) -> None:
        while self._lay.count():
            item = self._lay.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
            else:
                child = item.layout()
                if child is not None:
                    while child.count():
                        sub = child.takeAt(0)
                        if sub.widget() is not None:
                            sub.widget().deleteLater()
                    child.deleteLater()

    def _label(self, text: str, name: str) -> QLabel:
        label = QLabel(text, self)
        label.setObjectName(name)
        label.setWordWrap(True)
        label.setFixedWidth(BUBBLE_W - PAD_X * 2)
        label.setTextFormat(Qt.TextFormat.PlainText)
        return label

    def _finish(self) -> None:
        self._lay.activate()
        self.adjustSize()

    # ---------- 对外接口 ----------

    def _normal_width(self) -> None:
        if self._compact:
            self._compact = False
            self.setFixedWidth(BUBBLE_W)
            self._apply_margins()

    def pop(self, text: str, ms: int = 1400) -> None:
        """只说一两个字的短气泡：宽度跟着字走，不再占一整个卡片。"""
        self._token += 1
        token = self._token
        self._timer.stop()
        self._clear()
        self._compact = True
        label = QLabel(text, self)
        label.setObjectName("pop")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lay.addWidget(label)
        self._lay.setContentsMargins(14, 8, 14, 8 + TAIL_H)
        width = max(66, label.fontMetrics().horizontalAdvance(text) + 34)
        self.setFixedWidth(width)
        self._finish()
        self._place()
        self.show()
        self.raise_()
        if ms > 0:
            self._timer.start(ms)

    def ask(self, title: str, detail: str, on_ok, on_cancel, ok_text="吃掉", cancel_text="算了") -> None:
        self._normal_width()
        self._token += 1
        self._timer.stop()
        self._clear()
        self._lay.addWidget(self._label(title, "title"))
        if detail:
            self._lay.addWidget(self._label(detail, "detail"))

        row = QHBoxLayout()
        row.setContentsMargins(0, 4, 0, 0)
        row.setSpacing(8)
        row.addStretch(1)
        cancel = QPushButton(cancel_text, self)
        cancel.setObjectName("secondary")
        cancel.setCursor(Qt.CursorShape.PointingHandCursor)
        cancel.clicked.connect(lambda: (self.hide(), on_cancel and on_cancel()))
        ok = QPushButton(ok_text, self)
        ok.setObjectName("primary")
        ok.setCursor(Qt.CursorShape.PointingHandCursor)
        ok.clicked.connect(lambda: (self.hide(), on_ok and on_ok()))
        row.addWidget(cancel)
        row.addWidget(ok)
        self._lay.addLayout(row)

        self._finish()
        self._place()
        self.show()
        self.raise_()

    def info(self, text: str, ms: int = 2600, detail: str = "") -> None:
        self._normal_width()
        self._token += 1
        token = self._token
        self._timer.stop()
        self._clear()
        self._lay.addWidget(self._label(text, "title"))
        if detail:
            self._lay.addWidget(self._label(detail, "detail"))
        self._finish()
        self._place()
        self.show()
        self.raise_()
        if ms > 0:
            self._timer.start(ms)

    def warn(self, text: str, detail: str = "", ms: int = 4600) -> None:
        self._normal_width()
        self._token += 1
        self._timer.stop()
        self._clear()
        title = self._label(text, "title")
        title.setStyleSheet("color:#c0392b;")
        self._lay.addWidget(title)
        if detail:
            self._lay.addWidget(self._label(detail, "detail"))
        self._finish()
        self._place()
        self.show()
        self.raise_()
        if ms > 0:
            self._timer.start(ms)

    def set_always_on_top(self, enabled: bool) -> None:
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, enabled)
        if self.isVisible():
            self.show()

    def attach(self, pet_rect: QRect) -> None:
        self._anchor = QRect(pet_rect)
        self._place()

    def _place(self) -> None:
        pet_rect = self._anchor
        if pet_rect is None:
            return
        screen = QGuiApplication.screenAt(pet_rect.center()) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()

        self._tail_bottom = True
        self._apply_margins()
        self._finish()
        height = self.height()

        if pet_rect.top() - area.top() < height + 6:
            self._tail_bottom = False
            self._apply_margins()
            self._finish()
            height = self.height()
            y = pet_rect.bottom() - 12
        else:
            y = pet_rect.top() - height + 10

        x = pet_rect.center().x() - self.width() // 2
        x = max(area.left() + 6, min(area.right() - self.width() - 6, x))
        y = max(area.top() + 4, min(area.bottom() - height - 4, y))

        self._tail_x = max(26, min(self.width() - 26, pet_rect.center().x() - x))
        self.move(QPoint(x, y))
        self.update()

    def follow(self, pet_rect: QRect) -> None:
        if self.isVisible():
            self.attach(pet_rect)

    # ---------- 绘制 ----------

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

        width = self.width()
        body_h = self.height() - TAIL_H

        painter.translate(0, 0 if self._tail_bottom else TAIL_H)

        body = QRectF(0.6, 0.6, width - 1.2, body_h - 1.2)
        path = QPainterPath()
        path.addRoundedRect(body, RADIUS, RADIUS)

        if self._tail_bottom:
            tail_points = [
                QPointF(self._tail_x - 12, body_h - 2),
                QPointF(self._tail_x, body_h + TAIL_H - 1),
                QPointF(self._tail_x + 12, body_h - 2),
            ]
        else:
            tail_points = [
                QPointF(self._tail_x - 12, 2),
                QPointF(self._tail_x, -TAIL_H + 1),
                QPointF(self._tail_x + 12, 2),
            ]

        tail = QPainterPath()
        tail.addPolygon(QPolygonF(tail_points))
        tail.closeSubpath()
        shape = path.united(tail)

        # 轻微投影，让气泡从壁纸上浮起来
        shadow = QColor(0, 0, 0, 16)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(shadow)
        for offset in (4, 3, 2):
            painter.save()
            painter.translate(0, offset)
            painter.drawPath(shape)
            painter.restore()

        painter.setBrush(QColor(255, 255, 255, 248))
        painter.setPen(QPen(QColor(0, 0, 0, 26), 1.0))
        painter.drawPath(shape)
