from __future__ import annotations

import json
import os
import sys
import traceback
from datetime import datetime

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QCursor,
    QDesktopServices,
    QGuiApplication,
    QIcon,
)
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox, QSystemTrayIcon

from .assets import Assets
from .config import (
    APP_NAME,
    APP_TITLE,
    PROJECT_URL,
    VERSION,
    Config,
    assets_dir,
    data_dir,
    is_autostart_enabled,
    is_context_menu_enabled,
    set_autostart,
    set_context_menu,
)
from .i18n import I18n
from .pet import PetWindow
from .settings import SettingsDialog
from .sound import Sound

SERVER_NAME = "NaiwaFileDeleter.Windows.SingleInstance"


class NaiwaApp:
    def __init__(self, app: QApplication, paths: list[str]) -> None:
        self.app = app
        self.paths = paths
        self.config = Config()
        self.i18n = I18n(self.config.get("lang", "zh"))

        self.assets = Assets(assets_dir())
        self.sound = Sound(assets_dir(), muted=bool(self.config.get("muted", False)))
        self.pet = PetWindow(self.config, self.assets, self.sound, self.i18n)
        self.pet.restore_position()

        self.icon = QIcon(str(assets_dir() / "icon.png"))
        app.setWindowIcon(self.icon)

        self.tray = QSystemTrayIcon(self.icon, app)
        self.tray.setToolTip(self.i18n.t("app.title"))
        self.tray.activated.connect(self._on_tray)

        self.menu: QMenu | None = None
        self.build_menu()

        self.server = QLocalServer()
        QLocalServer.removeServer(SERVER_NAME)
        self.server.listen(SERVER_NAME)
        self.server.newConnection.connect(self._on_connection)

        self.pet.show()
        self.pet.raise_()

        QTimer.singleShot(1200, lambda: self.assets.preload(self.pet.scale))

        if not self.config.get("welcome_shown", False):
            QTimer.singleShot(700, self.pet.welcome)
            self.config.set("welcome_shown", True)

        if not self.config.get("tray_tip_shown", False):
            QTimer.singleShot(1600, self._tray_hint)
            self.config.set("tray_tip_shown", True)

        if self.paths:
            QTimer.singleShot(500, lambda: self.pet.offer(self.paths))

    # ---------- 菜单 ----------

    def build_menu(self) -> None:
        t = self.i18n.t
        old = self.menu
        menu = QMenu()

        menu.addAction(t("menu.feed_file")).triggered.connect(
            lambda: self.pet.choose_file(False)
        )
        menu.addAction(t("menu.feed_dir")).triggered.connect(
            lambda: self.pet.choose_file(True)
        )
        menu.addSeparator()

        menu.addAction(t("menu.laugh")).triggered.connect(self.pet.laugh_now)
        menu.addAction(t("menu.stop_laugh")).triggered.connect(self.pet.stop_laugh)
        menu.addSeparator()

        toggle = menu.addAction(t("menu.hide"))
        toggle.triggered.connect(self.pet.toggle_visible)

        on_top = menu.addAction(t("menu.on_top"))
        on_top.setCheckable(True)
        on_top.setChecked(self.pet._on_top)
        on_top.toggled.connect(self.pet.set_always_on_top)

        fullscreen = menu.addAction(t("menu.hide_fullscreen"))
        fullscreen.setCheckable(True)
        fullscreen.setChecked(bool(self.config.get("hide_fullscreen", True)))
        fullscreen.toggled.connect(self.pet.set_hide_fullscreen)

        sound = menu.addAction(t("menu.sound"))
        sound.setCheckable(True)
        sound.setChecked(not self.sound.muted)
        sound.toggled.connect(lambda checked: self.pet.set_muted(not checked))

        size_menu = menu.addMenu(t("menu.size"))
        group = QActionGroup(size_menu)
        group.setExclusive(True)
        for label, value in (
            (t("menu.size_small"), 1.2),
            (t("menu.size_medium"), 1.5),
            (t("menu.size_large"), 1.9),
        ):
            action = QAction(label, size_menu)
            action.setCheckable(True)
            action.setChecked(abs(self.pet.scale - value) < 0.01)
            action.triggered.connect(lambda _=False, v=value: self._set_scale(v))
            group.addAction(action)
            size_menu.addAction(action)

        autostart = menu.addAction(t("menu.autostart"))
        autostart.setCheckable(True)
        autostart.setChecked(is_autostart_enabled())
        autostart.toggled.connect(self._toggle_autostart)

        context_action = menu.addAction(t("menu.context"))
        context_action.setCheckable(True)
        context_action.setChecked(is_context_menu_enabled())
        context_action.toggled.connect(self._toggle_context)

        menu.addSeparator()

        menu.addAction(t("menu.home")).triggered.connect(self.pet.move_home)
        menu.addAction(t("menu.settings")).triggered.connect(self.open_settings)

        if PROJECT_URL:
            menu.addAction(t("menu.project")).triggered.connect(
                lambda: QDesktopServices.openUrl(QUrl(PROJECT_URL))
            )
            menu.addAction(t("menu.update")).triggered.connect(self.check_update)

        menu.addAction(t("menu.about")).triggered.connect(self.show_about)
        menu.addSeparator()
        menu.addAction(t("menu.quit")).triggered.connect(self.quit)

        def sync() -> None:
            toggle.setText(t("menu.hide") if self.pet.isVisible() else t("menu.show"))
            autostart.setChecked(is_autostart_enabled())
            on_top.setChecked(self.pet._on_top)
            fullscreen.setChecked(bool(self.config.get("hide_fullscreen", True)))
            sound.setChecked(not self.sound.muted)

        menu.aboutToShow.connect(sync)

        self.menu = menu
        self.pet.menu = menu
        self.tray.setContextMenu(menu)
        if old is not None:
            old.deleteLater()

    # ---------- 动作 ----------

    def _set_scale(self, value: float) -> None:
        self.pet.set_scale(value)
        self.build_menu()

    def _toggle_autostart(self, checked: bool) -> None:
        if set_autostart(checked):
            return
        QMessageBox.information(
            None, self.i18n.t("app.title"), self.i18n.t("settings.autostart_failed")
        )
        self.build_menu()

    def _toggle_context(self, checked: bool) -> None:
        if not set_context_menu(checked):
            QMessageBox.information(
                None, self.i18n.t("app.title"), self.i18n.t("settings.autostart_failed")
            )
            self.build_menu()

    def open_settings(self) -> None:
        dialog = SettingsDialog(self.pet, self.i18n)
        if not dialog.exec():
            return

        values = dialog.values()
        if values["autostart"] != is_autostart_enabled():
            if not set_autostart(values["autostart"]):
                QMessageBox.information(
                    None,
                    self.i18n.t("app.title"),
                    self.i18n.t("settings.autostart_failed"),
                )
        self.pet.set_scale(values["scale"])
        self.pet.set_always_on_top(values["on_top"])
        self.pet.set_hide_fullscreen(values["hide_fullscreen"])
        self.pet.set_muted(not values["sound"])

        if values["language"] != self.i18n.lang:
            self.i18n.set_lang(values["language"])
            self.config.set("lang", values["language"])
            self.pet.setWindowTitle(self.i18n.t("app.title"))
            self.tray.setToolTip(self.i18n.t("app.title"))
        self.build_menu()

    def check_update(self) -> None:
        QDesktopServices.openUrl(QUrl(PROJECT_URL.rstrip("/") + "/releases/latest"))

    def show_about(self) -> None:
        QMessageBox.information(
            None,
            f"{self.i18n.t('app.title')} {VERSION}",
            self.i18n.t("about.text"),
        )

    def _tray_hint(self) -> None:
        self.tray.showMessage(
            self.i18n.t("app.title"),
            self.i18n.t("tray.hint"),
            QSystemTrayIcon.MessageIcon.Information,
            6000,
        )

    def _on_tray(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.pet.toggle_visible()
        elif reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.pet.move_home()

    # ---------- 单实例 ----------

    def _on_connection(self) -> None:
        connection = self.server.nextPendingConnection()
        if connection is None:
            return
        connection.readyRead.connect(lambda: self._handle_message(connection))

    def _handle_message(self, connection: QLocalSocket) -> None:
        data = bytes(connection.readAll())
        try:
            message = json.loads(data.decode("utf-8"))
        except Exception:
            message = {"cmd": "show"}

        self.pet.show()
        self.pet.raise_()
        self.pet.activateWindow()

        paths = message.get("paths") or []
        if message.get("cmd") == "feed" and paths:
            QTimer.singleShot(150, lambda: self.pet.offer(paths, drop_point=QCursor.pos()))
        connection.disconnectFromServer()

    # ---------- 退出 ----------

    def quit(self) -> None:
        self.pet.shutdown()
        self.tray.hide()
        self.app.quit()


def _install_error_log() -> None:
    log_path = data_dir() / "error.log"

    def _hook(exc_type, exc, tb) -> None:
        try:
            with open(log_path, "a", encoding="utf-8") as handle:
                stamp = datetime.now().isoformat(timespec="seconds")
                handle.write(f"\n[{stamp}] {exc_type.__name__}: {exc}\n")
                traceback.print_exception(exc_type, exc, tb, file=handle)
        except Exception:
            pass
        sys.__excepthook__(exc_type, exc, tb)

    sys.excepthook = _hook


def _already_running(payload: dict) -> bool:
    socket = QLocalSocket()
    socket.connectToServer(SERVER_NAME)
    if socket.waitForConnected(300):
        socket.write(json.dumps(payload, ensure_ascii=False).encode("utf-8"))
        socket.flush()
        socket.waitForBytesWritten(300)
        socket.disconnectFromServer()
        return True
    return False


def main() -> int:
    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    _install_error_log()
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_TITLE)
    app.setQuitOnLastWindowClosed(False)

    paths = [value for value in sys.argv[1:] if value and os.path.exists(value)]
    payload = {"cmd": "feed", "paths": paths} if paths else {"cmd": "show"}
    if _already_running(payload):
        return 0

    window = NaiwaApp(app, paths)
    exit_code = app.exec()
    window.server.close()
    return exit_code
