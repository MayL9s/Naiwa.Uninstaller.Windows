from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .config import is_autostart_enabled
from .i18n import LANGUAGES, LANGUAGE_NAMES, I18n

STYLE = """
QDialog { background: #f6f3ed; }
QLabel#title { font-size: 18px; font-weight: 600; color: #1b1b1f; }
QLabel#group { font-size: 11px; font-weight: 600; color: #9a958c; letter-spacing: 1px; }
QLabel#rowTitle { font-size: 13px; color: #232327; }
QLabel#rowHint { font-size: 11px; color: #96918a; }
QFrame#card { background: #ffffff; border: 1px solid rgba(0, 0, 0, 0.07); border-radius: 12px; }
QCheckBox { font-size: 13px; color: #232327; spacing: 7px; }
QComboBox {
    font-size: 13px; color: #232327;
    background: #f2efe9; border: 1px solid rgba(0,0,0,0.07);
    border-radius: 7px; padding: 4px 10px; min-width: 120px;
}
QComboBox::drop-down { border: none; width: 18px; }
QComboBox QAbstractItemView {
    background: #ffffff; selection-background-color: #f6a623;
    selection-color: #ffffff; border: 1px solid rgba(0,0,0,0.08);
}
QPushButton { font-size: 13px; border: none; border-radius: 9px; padding: 7px 20px; }
QPushButton#primary { background: #f6a623; color: #ffffff; font-weight: 600; }
QPushButton#primary:hover { background: #ffb63f; }
QPushButton#secondary { background: rgba(0, 0, 0, 0.06); color: #3a3a3f; }
QPushButton#secondary:hover { background: rgba(0, 0, 0, 0.10); }
"""


class SettingsDialog(QDialog):
    def __init__(self, pet, i18n: I18n, parent=None) -> None:
        super().__init__(
            parent,
            Qt.WindowType.Dialog
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowCloseButtonHint,
        )
        self.pet = pet
        self.i18n = i18n
        self.setWindowTitle(i18n.t("settings.title"))
        self.setStyleSheet(STYLE)
        self.setMinimumWidth(430)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 18, 20, 16)
        root.setSpacing(14)

        title = QLabel(i18n.t("settings.title"), self)
        title.setObjectName("title")
        root.addWidget(title)

        root.addWidget(
            self._card(
                i18n.t("settings.group_general"),
                [
                    self._row(
                        i18n.t("settings.autostart"),
                        i18n.t("settings.autostart_hint"),
                        self._autostart,
                    ),
                    self._row(
                        i18n.t("settings.language"),
                        i18n.t("settings.language_hint"),
                        self._language,
                    ),
                ],
            )
        )

        root.addWidget(
            self._card(
                i18n.t("settings.group_look"),
                [
                    self._row(i18n.t("settings.size"), "", self._size),
                    self._row(
                        i18n.t("settings.on_top"),
                        i18n.t("settings.on_top_hint"),
                        self._on_top,
                    ),
                ],
            )
        )

        root.addWidget(
            self._card(
                i18n.t("settings.group_behavior"),
                [
                    self._row(
                        i18n.t("settings.hide_fullscreen"),
                        i18n.t("settings.hide_fullscreen_hint"),
                        self._fullscreen,
                    ),
                    self._row(
                        i18n.t("settings.sound"),
                        i18n.t("settings.sound_hint"),
                        self._sound,
                    ),
                ],
            )
        )

        root.addStretch(1)

        footer = QHBoxLayout()
        footer.addStretch(1)
        cancel = QPushButton(i18n.t("settings.cancel"), self)
        cancel.setObjectName("secondary")
        cancel.clicked.connect(self.reject)
        save = QPushButton(i18n.t("settings.save"), self)
        save.setObjectName("primary")
        save.setDefault(True)
        save.clicked.connect(self.accept)
        footer.addWidget(cancel)
        footer.addWidget(save)
        root.addLayout(footer)

    # ---------- 构建 ----------

    def _card(self, title: str, rows: list[QWidget]) -> QFrame:
        card = QFrame(self)
        card.setObjectName("card")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(16, 12, 16, 13)
        layout.setSpacing(10)

        label = QLabel(title, card)
        label.setObjectName("group")
        layout.addWidget(label)

        for row in rows:
            layout.addWidget(row)
        return card

    def _row(self, title: str, hint: str, control: QWidget) -> QWidget:
        row = QWidget(self)
        line = QHBoxLayout(row)
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(12)

        texts = QVBoxLayout()
        texts.setContentsMargins(0, 0, 0, 0)
        texts.setSpacing(2)
        name = QLabel(title, row)
        name.setObjectName("rowTitle")
        texts.addWidget(name)
        if hint:
            sub = QLabel(hint, row)
            sub.setObjectName("rowHint")
            texts.addWidget(sub)
        line.addLayout(texts, 1)
        line.addWidget(control, 0, Qt.AlignmentFlag.AlignVCenter)
        return row

    # ---------- 控件 ----------

    @property
    def _autostart(self) -> QCheckBox:
        if not hasattr(self, "_autostart_box"):
            self._autostart_box = QCheckBox(self)
            self._autostart_box.setChecked(is_autostart_enabled())
        return self._autostart_box

    @property
    def _language(self) -> QComboBox:
        if not hasattr(self, "_language_box"):
            box = QComboBox(self)
            for code in LANGUAGES:
                box.addItem(LANGUAGE_NAMES[code], code)
            index = box.findData(self.i18n.lang)
            box.setCurrentIndex(max(0, index))
            self._language_box = box
        return self._language_box

    @property
    def _size(self) -> QComboBox:
        if not hasattr(self, "_size_box"):
            box = QComboBox(self)
            for key, value in (
                ("menu.size_small", 1.2),
                ("menu.size_medium", 1.5),
                ("menu.size_large", 1.9),
            ):
                box.addItem(self.i18n.t(key), value)
            current = min(
                range(box.count()),
                key=lambda i: abs(float(box.itemData(i)) - float(self.pet.scale)),
            )
            box.setCurrentIndex(current)
            self._size_box = box
        return self._size_box

    @property
    def _on_top(self) -> QCheckBox:
        if not hasattr(self, "_on_top_box"):
            self._on_top_box = QCheckBox(self)
            self._on_top_box.setChecked(bool(self.pet._on_top))
        return self._on_top_box

    @property
    def _fullscreen(self) -> QCheckBox:
        if not hasattr(self, "_fullscreen_box"):
            self._fullscreen_box = QCheckBox(self)
            self._fullscreen_box.setChecked(
                bool(self.pet.config.get("hide_fullscreen", True))
            )
        return self._fullscreen_box

    @property
    def _sound(self) -> QCheckBox:
        if not hasattr(self, "_sound_box"):
            self._sound_box = QCheckBox(self)
            self._sound_box.setChecked(not self.pet.sound.muted)
        return self._sound_box

    # ---------- 结果 ----------

    def values(self) -> dict:
        return {
            "autostart": self._autostart.isChecked(),
            "language": self._language.currentData(),
            "scale": float(self._size.currentData()),
            "on_top": self._on_top.isChecked(),
            "hide_fullscreen": self._fullscreen.isChecked(),
            "sound": self._sound.isChecked(),
        }
