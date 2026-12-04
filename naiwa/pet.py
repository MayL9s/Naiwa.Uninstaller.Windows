from __future__ import annotations

import ctypes
import math
import os
import random
import time
from ctypes import wintypes

from PySide6.QtCore import (
    QElapsedTimer,
    QPoint,
    QPointF,
    QRect,
    QStandardPaths,
    Qt,
    QThread,
    QTimer,
    Signal
)
from PySide6.QtGui import (
    QColor,
    QCursor,
    QGuiApplication,
    QPainter,
    QPolygonF,
)
from PySide6.QtWidgets import QApplication, QFileDialog, QMenu, QWidget

from .assets import BASE_H, BASE_W, Assets
from .bubble import Bubble
from .config import Config
from .desktop import desktop_icon_center
from .i18n import I18n
from .sound import Sound
from .spotlight import Spotlight
from .trash import delete_to_recycle_bin, guard_reason, is_network_path

IDLE_BEFORE_WANDER = (18000, 42000)
FULLSCREEN_POLL_MS = 1500


class _MONITORINFOEXW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
        ("szDevice", wintypes.WCHAR * 32),
    ]


class _DeleteWorker(QThread):
    """删除放进线程里做，大文件夹不会把界面卡住。"""

    done = Signal(int, bool, str)

    def __init__(self, token: int, path: str, parent=None) -> None:
        super().__init__(parent)
        self._token = token
        self._path = path

    def run(self) -> None:
        try:
            ctypes.windll.ole32.CoInitialize(None)
        except Exception:
            pass
        ok, error = delete_to_recycle_bin(self._path)
        self.done.emit(self._token, ok, error)


class PetWindow(QWidget):
    def __init__(
        self, config: Config, assets: Assets, sound: Sound, i18n: I18n
    ) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.NoDropShadowWindowHint,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setWindowTitle(i18n.t("app.title"))

        self.config = config
        self.assets = assets
        self.sound = sound
        self.i18n = i18n
        self.scale = float(config.get("scale", 2.0))
        self.bubble = Bubble()
        self.menu: QMenu | None = None

        self.state = "idle"
        self.busy = False
        self.facing = 1
        self._kind = "idle"
        self._index = 0
        self._loop = False

        self.pending: str | None = None
        self._drop_point: QPoint | None = None
        self._in_place = False
        self._queue: list[str] = []
        self._batch_total = 0
        self._worker: _DeleteWorker | None = None
        self._meal_token = 0

        # 「跑到文件旁边问一句」用到的状态
        self.spotlight = Spotlight()
        self._point_to: QPoint | None = None
        self._food_hint: QPoint | None = None
        self._home: QPoint | None = None
        self._pulse = 0.0
        self._pulse_timer = QTimer(self)
        self._pulse_timer.setInterval(90)
        self._pulse_timer.timeout.connect(self._on_pulse)

        self._press_global: QPoint | None = None
        self._press_origin = QPoint()
        self._dragging = False

        self._on_top = bool(config.get("on_top", True))
        self._user_hidden = False
        self._hidden_for_fullscreen = False
        self._manual_laugh = False

        self._click_timer = QTimer(self)
        self._click_timer.setSingleShot(True)
        self._click_timer.setInterval(QApplication.doubleClickInterval())
        self._click_timer.timeout.connect(self.choose_file)

        self._fullscreen_timer = QTimer(self)
        self._fullscreen_timer.setInterval(FULLSCREEN_POLL_MS)
        self._fullscreen_timer.timeout.connect(self._watch_fullscreen)
        self._fullscreen_timer.start()

        self._arrive_cb = None
        self._walk_from = QPoint()
        self._walk_to = QPoint()
        self._walk_duration = 1.0
        self._walk_clock = QElapsedTimer()

        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._on_anim_tick)

        self._move_timer = QTimer(self)
        self._move_timer.setInterval(16)
        self._move_timer.timeout.connect(self._on_move_tick)

        self._chew_timer = QTimer(self)
        self._chew_timer.setInterval(165)
        self._chew_timer.timeout.connect(self._on_chew_tick)
        self._chew_on = False
        self._chew_end = 0.0

        self._wander_timer = QTimer(self)
        self._wander_timer.setSingleShot(True)
        self._wander_timer.timeout.connect(self._maybe_wander)

        self.setFixedSize(round(BASE_W * self.scale), round(BASE_H * self.scale))
        self._set_frame("idle")

    # ---------- 基础 ----------

    def _set_frame(self, kind: str, index: int = 0) -> None:
        self._anim_timer.stop()
        if kind != self._kind:
            self._kind = kind
        self._index = index
        self.update()

    def _play(self, kind: str, fps: float = 8.0, loop: bool = True) -> None:
        self._kind = kind
        self._index = 0
        self._loop = loop
        self._anim_timer.start(max(16, int(1000 / fps)))
        self.update()

    def _on_anim_tick(self) -> None:
        frames = self.assets.frames(self._kind, self.scale)
        self._index += 1
        if self._index >= len(frames):
            if self._loop:
                self._index = 0
            else:
                self._index = len(frames) - 1
                self._anim_timer.stop()
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.drawPixmap(
            0, 0, self.assets.frame(self._kind, self._index, self.scale, self.facing)
        )
        if self._point_to is not None and self.state != "eat":
            self._paint_pointer(painter)

    def _paint_pointer(self, painter: QPainter) -> None:
        """在身体朝目标那一侧画三个呼吸的小箭头，当作「指着它」。"""
        center = self.geometry().center()
        dx = self._point_to.x() - center.x()
        dy = self._point_to.y() - center.y()
        if abs(dx) < 1 and abs(dy) < 1:
            return
        norm = math.hypot(dx, dy) or 1.0
        ux, uy = dx / norm, dy / norm

        inset = max(9.0, 7.0 * self.scale)
        edge_x = self.width() - inset if ux >= 0 else inset
        base_y = self.height() * 0.54
        forward = 1 if ux >= 0 else -1
        painter.setPen(Qt.PenStyle.NoPen)
        for i in range(3):
            phase = (self._pulse + i * 0.16) % 1.0
            alpha = int(90 + 140 * max(0.0, math.sin(phase * math.tau)))
            painter.setBrush(QColor(255, 190, 40, min(235, max(45, alpha))))
            cy = base_y + (i - 1) * (self.height() * 0.075)
            size = 3.6 + self.scale * 2.0
            painter.drawPolygon(
                QPolygonF(
                    [
                        QPointF(edge_x + forward * size * 0.5, cy),
                        QPointF(edge_x - forward * size * 0.9, cy - size),
                        QPointF(edge_x - forward * size * 0.9, cy + size),
                    ]
                )
            )

    def moveEvent(self, event) -> None:
        super().moveEvent(event)
        if self.bubble.isVisible():
            self.bubble.attach(self.geometry())

    def closeEvent(self, event) -> None:
        self._save_position()
        self.bubble.close()
        self.sound.stop()
        super().closeEvent(event)

    def _save_position(self) -> None:
        self.config.set("x", self.x())
        self.config.set("y", self.y())

    def _screen_area(self) -> QRect:
        screen = QGuiApplication.screenAt(self.geometry().center()) or QGuiApplication.primaryScreen()
        return screen.availableGeometry()

    def _clamp(self, pos: QPoint) -> QPoint:
        area = self._screen_area()
        x = max(area.left(), min(area.right() - self.width() + 1, pos.x()))
        y = max(area.top(), min(area.bottom() - self.height() + 1, pos.y()))
        return QPoint(x, y)

    def restore_position(self) -> None:
        x = self.config.get("x")
        y = self.config.get("y")
        if x is None or y is None:
            area = QGuiApplication.primaryScreen().availableGeometry()
            self.move(area.right() - self.width() - 60, area.bottom() - self.height() - 20)
        else:
            self.move(self._clamp(QPoint(int(x), int(y))))
        self._schedule_wander()

    # ---------- 行走 ----------

    def _walk_to_position(
        self, dest: QPoint, on_arrive, speed: float = 360.0, run: bool = False
    ) -> None:
        if self.busy:
            return
        dest = self._clamp(dest)
        start = self.pos()
        distance = math.hypot(dest.x() - start.x(), dest.y() - start.y())

        self._arrive_cb = on_arrive
        if distance < 8:
            self.move(dest)
            self.state = "idle"
            self._set_frame("idle")
            if on_arrive:
                QTimer.singleShot(60, on_arrive)
            return

        self.state = "walk"
        self.facing = 1 if dest.x() >= start.x() else -1
        self._walk_from = start
        self._walk_to = dest
        self._walk_duration = max(0.32, min(4.2, distance / speed))
        self._walk_clock.restart()
        if run:
            self._play("run", fps=16, loop=True)
        else:
            self._play("walk", fps=10, loop=True)
        self._move_timer.start()

    def _on_move_tick(self) -> None:
        t = min(1.0, self._walk_clock.elapsed() / 1000.0 / self._walk_duration)
        eased = t * t * (3 - 2 * t)
        x = self._walk_from.x() + (self._walk_to.x() - self._walk_from.x()) * eased
        y = self._walk_from.y() + (self._walk_to.y() - self._walk_from.y()) * eased
        self.move(round(x), round(y))
        if t >= 1.0:
            self._move_timer.stop()
            self.move(self._walk_to)
            self.state = "idle"
            self._set_frame("idle")
            callback = self._arrive_cb
            self._arrive_cb = None
            if callback:
                QTimer.singleShot(80, callback)
            else:
                self._schedule_wander()

    def _stop_walk(self) -> None:
        self._move_timer.stop()
        self._arrive_cb = None
        self.state = "idle"
        self._set_frame("idle")

    # ---------- 闲逛 ----------

    def _schedule_wander(self) -> None:
        if self.busy:
            return
        self._wander_timer.start(random.randint(*IDLE_BEFORE_WANDER))

    def _maybe_wander(self) -> None:
        if self.busy or self._dragging or self.state != "idle":
            self._schedule_wander()
            return
        if self.bubble.isVisible() or self._point_to is not None:
            self._schedule_wander()
            return
        area = self._screen_area()
        dx = random.choice((-1, 1)) * random.randint(80, 240)
        target = self._clamp(QPoint(self.x() + dx, self.y() + random.randint(-26, 26)))
        if abs(target.x() - self.x()) < 40:
            self._schedule_wander()
            return
        self._walk_to_position(target, self._schedule_wander, speed=170.0)

    # ---------- 喂食流程 ----------

    def offer(
        self,
        paths: list[str],
        drop_point: QPoint | None = None,
        in_place: bool = False,
    ) -> None:
        if self.busy:
            self.bubble.info(self.i18n.t("bubble.busy"), 1800)
            return
        if not paths:
            return

        self._set_frame("idle")
        valid: list[str] = []
        rejected: list[str] = []
        for path in paths:
            if not os.path.exists(path) or guard_reason(path):
                rejected.append(path)
            else:
                valid.append(path)

        if not valid:
            code = guard_reason(paths[0])
            reason = (
                self.i18n.t(f"reason.{code}")
                if code
                else self.i18n.t("bubble.missing")
            )
            self.bubble.warn(reason, self.i18n.t("bubble.try_another"))
            return

        self._wander_timer.stop()
        self._home = self.pos()
        self._queue = valid[1:]
        self._batch_total = len(valid)
        self.pending = valid[0]
        self._drop_point = drop_point
        self._in_place = in_place

        # 知道文件在哪儿就先跑过去，站定了再问；不知道就原地问
        target = None if in_place else self._locate(valid[0], drop_point)
        self._food_hint = target
        if target is not None:
            self._travel_to(target, self._ask_beside)
        else:
            self._ask_beside()

    def _locate(self, path: str, drop_point: QPoint | None) -> QPoint | None:
        """先查桌面图标；查不到就用拖放落点（且落点不在自己身上时）。"""
        point = desktop_icon_center(path)
        if point is not None:
            return point
        if drop_point is not None and not self.geometry().contains(drop_point):
            return drop_point
        return None

    def _travel_to(self, point: QPoint, on_arrive) -> None:
        """跑到目标旁边站好，转身面向它。"""
        area = self._screen_area()
        if not area.contains(point):
            self._point_to = None
            on_arrive()
            return

        width, height = self.width(), self.height()
        # 留出图标本身的宽度，别踩在图标上
        gap = max(26, int(width * 0.22))
        from_left = self.x() + width // 2 <= point.x()
        if from_left:
            dest = QPoint(point.x() - width - gap, point.y() - int(height * 0.66))
            self.facing = 1
        else:
            dest = QPoint(point.x() + gap, point.y() - int(height * 0.66))
            self.facing = -1

        self._point_to = point
        distance = math.hypot(dest.x() - self.x(), dest.y() - self.y())
        run = distance > 200
        self._walk_to_position(
            dest, on_arrive, speed=560.0 if run else 300.0, run=run
        )

    def _ask_beside(self) -> None:
        if not self.pending:
            return
        if self._point_to is not None:
            self.spotlight.show_at(self._point_to)
            self._pulse_timer.start()
        self._set_frame("mouth")

        name = os.path.basename(self.pending.rstrip("\\/")) or self.pending
        if len(name) > 26:
            name = name[:12] + "…" + name[-10:]

        if self._batch_total > 1:
            title = self.i18n.t("bubble.eat_many", n=self._batch_total)
            detail = self.i18n.t("bubble.detail_batch")
        else:
            title = self.i18n.t("bubble.eat_one", name=name)
            if is_network_path(self.pending):
                detail = self.i18n.t("bubble.detail_network")
            elif os.path.isdir(self.pending):
                detail = self.i18n.t("bubble.detail_folder")
            else:
                detail = self.i18n.t("bubble.detail_file")

        self.bubble.attach(self.geometry())
        self.bubble.ask(title, detail, self._confirmed, self._cancelled)

    def _on_pulse(self) -> None:
        self._pulse = (self._pulse + 0.12) % 1.0
        self.update()

    def _clear_point(self) -> None:
        self._pulse_timer.stop()
        self._pulse = 0.0
        self._point_to = None
        self.spotlight.hide_spot()
        self.update()

    def _error_text(self, code: str) -> str:
        if not code:
            return self.i18n.t("bubble.fail_hint")
        if code.startswith("shell:"):
            return self.i18n.t("error.shell", n=code.split(":", 1)[1])
        return self.i18n.t(f"error.{code}")

    def _cancelled(self) -> None:
        self.pending = None
        self._drop_point = None
        self._in_place = False
        self._queue = []
        self._batch_total = 0
        self._clear_point()
        self._set_frame("idle")
        self._go_home()

    def _confirmed(self) -> None:
        if not self.pending:
            return
        self._drop_point = None
        self._in_place = False
        self._begin_eat()

    def _go_home(self) -> None:
        """吃完、或者被拒绝之后，跑回原来待的地方继续晃。"""
        home = self._home
        self._home = None
        if home is None:
            self._schedule_wander()
            return
        if math.hypot(home.x() - self.x(), home.y() - self.y()) < 30:
            self._schedule_wander()
            return
        distance = math.hypot(home.x() - self.x(), home.y() - self.y())
        self._walk_to_position(
            home, self._schedule_wander, speed=540.0, run=distance > 200
        )

    # ---------- 进食演出 ----------

    def _begin_eat(self) -> None:
        if not self.pending or self.busy:
            return
        self.busy = True
        self.state = "eat"
        self._meal_token += 1
        token = self._meal_token
        self._stop_walk()
        self._clear_point()
        self.bubble.hide()
        # 站在图标左边就朝右吃，站右边就朝左吃
        if self._drop_point is None and self._food_hint is not None:
            self.facing = 1 if self._food_hint.x() >= self.geometry().center().x() else -1
        self._set_frame("mouth")
        QTimer.singleShot(300, lambda: self._chew(token))

    def _chew(self, token: int) -> None:
        if token != self._meal_token:
            return
        self._chew_on = False
        self._chew_end = time.monotonic() + (1.15 if self._queue else 1.9)
        self.sound.play("baji.wav", loop=True)
        self._chew_timer.start()

    def _on_chew_tick(self) -> None:
        self._chew_on = not self._chew_on
        self._set_frame("chew" if self._chew_on else "mouth")
        if time.monotonic() >= self._chew_end:
            self._chew_timer.stop()
            self._swallow(self._meal_token)

    def _swallow(self, token: int) -> None:
        if token != self._meal_token:
            return
        self.sound.stop()
        self._set_frame("swallow")
        self.sound.play("gulp.wav")
        QTimer.singleShot(420, lambda: self._digest(token))

    def _digest(self, token: int) -> None:
        if token != self._meal_token:
            return
        path = self.pending
        self.pending = None
        if not path:
            self._finish_batch()
            return
        self._worker = _DeleteWorker(token, path, self)
        self._worker.done.connect(self._on_deleted)
        self._worker.start()

    def _on_deleted(self, token: int, ok: bool, error: str) -> None:
        if token != self._meal_token:
            return
        if not ok:
            self._queue = []
            self._batch_total = 0
            self._end_meal()
            self.bubble.attach(self.geometry())
            self.bubble.warn(self.i18n.t("bubble.fail"), self._error_text(error))
            self._go_home()
            return
        if self._queue:
            self._finish_batch()
        else:
            self._laugh(token)

    def _finish_batch(self) -> None:
        """还有下一口就接着吃，没有就笑一场收尾。"""
        if self._queue:
            self.busy = False
            self.state = "idle"
            self._set_frame("idle")
            QTimer.singleShot(240, self._eat_next)
            return
        self._meal_token += 1
        self._laugh(self._meal_token)

    def _eat_next(self) -> None:
        while self._queue:
            path = self._queue.pop(0)
            if not os.path.exists(path) or guard_reason(path):
                continue
            self.pending = path
            self.busy = False
            target = self._locate(path, None)
            self._food_hint = target
            if target is not None and math.hypot(
                target.x() - self.geometry().center().x(),
                target.y() - self.geometry().center().y(),
            ) > 120:
                self._travel_to(target, self._begin_eat)
            else:
                self._begin_eat()
            return
        self._meal_token += 1
        self._laugh(self._meal_token)

    def _laugh(self, token: int, manual: bool = False) -> None:
        self._manual_laugh = manual
        self.busy = True
        self.state = "laugh"
        self._set_frame("laugh")
        self._play("laugh", fps=14, loop=True)
        self.sound.play("laugh.wav")
        QTimer.singleShot(3800, lambda: self._after_laugh(token))

    def _after_laugh(self, token: int) -> None:
        if token != self._meal_token:
            return
        self.sound.stop()
        if self._manual_laugh:
            self._end_meal()
            return
        count = self._batch_total
        self._end_meal()
        self.bubble.attach(self.geometry())
        hint = self.i18n.t("bubble.done_hint")
        if count > 1:
            self.bubble.info(self.i18n.t("bubble.done_many", n=count), 2800, hint)
        else:
            self.bubble.info(self.i18n.t("bubble.done_one"), 2600, hint)
        self._burp()

    def _burp(self) -> None:
        """吃饱之后的小动作：仰头吞一口空气，抖一下，再跑回原位踱步。"""
        self._set_frame("swallow")
        QTimer.singleShot(260, self._set_frame_idle)
        QTimer.singleShot(520, lambda: self._hop(2))
        QTimer.singleShot(900, self._go_home)

    def _set_frame_idle(self) -> None:
        if not self.busy:
            self._set_frame("idle")

    def _hop(self, times: int) -> None:
        """原地小跳一下，表示「嗝」。"""
        if times <= 0 or self.state != "idle":
            return
        origin = self.pos()
        step = max(3, int(4 * self.scale))
        self.move(origin.x(), origin.y() - step)
        QTimer.singleShot(90, lambda: self.move(origin.x(), origin.y()))
        QTimer.singleShot(220, lambda: self._hop(times - 1))

    def _end_meal(self) -> None:
        self._manual_laugh = False
        self.busy = False
        self.state = "idle"
        self._batch_total = 0
        self._queue = []
        self._food_hint = None
        self._clear_point()
        self._set_frame("idle")
        self._schedule_wander()

    # ---------- 桌面行为 ----------

    def _foreground_fullscreen_on_my_screen(self) -> bool:
        """前台窗口是否正好铺满奶蛙所在的那块屏幕。"""
        try:
            user32 = ctypes.WinDLL("user32", use_last_error=True)
            user32.GetForegroundWindow.restype = wintypes.HWND
            user32.GetWindowThreadProcessId.argtypes = [
                wintypes.HWND,
                ctypes.POINTER(wintypes.DWORD),
            ]
            user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
            user32.GetWindowRect.argtypes = [
                wintypes.HWND,
                ctypes.POINTER(wintypes.RECT),
            ]
            user32.GetWindowRect.restype = wintypes.BOOL
            user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
            user32.MonitorFromWindow.restype = ctypes.c_void_p
            user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
            user32.GetMonitorInfoW.restype = wintypes.BOOL

            hwnd = user32.GetForegroundWindow()
            if not hwnd:
                return False

            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == os.getpid():
                return False

            class_name = ctypes.create_unicode_buffer(64)
            user32.GetClassNameW(hwnd, class_name, 64)
            if class_name.value in ("Progman", "WorkerW", "Shell_TrayWnd"):
                return False

            rect = wintypes.RECT()
            if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                return False

            info = _MONITORINFOEXW()
            info.cbSize = ctypes.sizeof(_MONITORINFOEXW)
            monitor = user32.MonitorFromWindow(hwnd, 2)
            if not monitor or not user32.GetMonitorInfoW(monitor, ctypes.byref(info)):
                return False

            mon = info.rcMonitor
            covered = (
                abs(rect.left - mon.left) <= 1
                and abs(rect.top - mon.top) <= 1
                and abs(rect.right - mon.right) <= 1
                and abs(rect.bottom - mon.bottom) <= 1
            )
            if not covered:
                return False

            own_monitor = user32.MonitorFromWindow(
                wintypes.HWND(int(self.winId())), 2
            )
            return bool(own_monitor) and own_monitor == monitor
        except Exception:
            return False

    def _watch_fullscreen(self) -> None:
        if not self.config.get("hide_fullscreen", True):
            if self._hidden_for_fullscreen:
                self._restore_from_fullscreen()
            return
        if self._hidden_for_fullscreen:
            if not self._foreground_fullscreen_on_my_screen():
                self._restore_from_fullscreen()
            return
        if self._user_hidden or self.busy or self._dragging or self._press_global is not None:
            return
        if self._foreground_fullscreen_on_my_screen() and self.isVisible():
            self._hidden_for_fullscreen = True
            self.bubble.hide()
            self.spotlight.hide_spot()
            self.hide()

    def _restore_from_fullscreen(self) -> None:
        self._hidden_for_fullscreen = False
        if not self._user_hidden:
            self.show()
            self.raise_()
            if self._point_to is not None and self.bubble.isVisible():
                self.spotlight.show_at(self._point_to)

    def set_hide_fullscreen(self, enabled: bool) -> None:
        self.config.set("hide_fullscreen", enabled)
        if not enabled:
            self._restore_from_fullscreen()

    def set_always_on_top(self, enabled: bool) -> None:
        if enabled == self._on_top:
            return
        self._on_top = enabled
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, enabled)
        self.bubble.set_always_on_top(enabled)
        self.config.set("on_top", enabled)
        if self.isVisible():
            self.show()

    def move_home(self) -> None:
        screen = QGuiApplication.screenAt(QCursor.pos()) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        self.move(area.right() - self.width() - 60, area.bottom() - self.height() - 20)
        self._save_position()
        self._user_hidden = False
        self._hidden_for_fullscreen = False
        self.show()
        self.raise_()

    def laugh_now(self) -> None:
        if self.busy:
            return
        self._click_timer.stop()
        self.bubble.hide()
        self._meal_token += 1
        self._laugh(self._meal_token, manual=True)

    def stop_laugh(self) -> None:
        if self.state != "laugh":
            return
        self.sound.stop()
        self._end_meal()

    # ---------- 交互 ----------

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and not self.busy:
            self._click_timer.stop()
            self._press_global = event.globalPosition().toPoint()
            self._press_origin = self.pos()
            self._dragging = False
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._press_global is None:
            return
        delta = event.globalPosition().toPoint() - self._press_global
        if not self._dragging and delta.manhattanLength() > 4:
            self._dragging = True
            self._click_timer.stop()
            self.bubble.hide()
            self._wander_timer.stop()
            self._stop_walk()
        if self._dragging:
            self.move(self._press_origin + delta)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton or self._press_global is None:
            return
        was_dragging = self._dragging
        self._press_global = None
        self._dragging = False
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        if was_dragging:
            self.move(self._clamp(self.pos()))
            self._save_position()
            self._schedule_wander()
        else:
            # 等一下下，双击就当成「捧腹大笑」
            self._click_timer.start()

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() != Qt.MouseButton.LeftButton:
            return
        self._click_timer.stop()
        self.laugh_now()

    def contextMenuEvent(self, event) -> None:
        if self.menu is not None:
            self.menu.popup(event.globalPos())

    def dragEnterEvent(self, event) -> None:
        if self.busy:
            return
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self._set_frame("mouth")

    def dragLeaveEvent(self, event) -> None:
        if not self.busy:
            self._set_frame("idle")

    def dragMoveEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        paths = [
            url.toLocalFile()
            for url in event.mimeData().urls()
            if url.isLocalFile()
        ]
        point = event.position().toPoint()
        self.offer(paths, drop_point=self.mapToGlobal(point))
        event.acceptProposedAction()

    def choose_file(self, folder: bool = False) -> None:
        if self.busy:
            self.bubble.info(self.i18n.t("bubble.wait"), 1600)
            return
        start = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DesktopLocation
        ) or os.path.expanduser("~")
        if folder:
            path = QFileDialog.getExistingDirectory(
                self, self.i18n.t("dialog.pick_folder"), start
            )
        else:
            path, _ = QFileDialog.getOpenFileName(
                self,
                self.i18n.t("dialog.pick_file"),
                start,
                self.i18n.t("dialog.all_files"),
            )
        if path:
            self.offer([path])

    # ---------- 设置 ----------

    def set_scale(self, scale: float) -> None:
        if abs(scale - self.scale) < 0.01:
            return
        bottom_center = QPoint(self.x() + self.width() // 2, self.y() + self.height())
        self.scale = scale
        self.setFixedSize(round(BASE_W * scale), round(BASE_H * scale))
        self.move(
            self._clamp(
                QPoint(
                    bottom_center.x() - self.width() // 2,
                    bottom_center.y() - self.height(),
                )
            )
        )
        self._set_frame("idle")
        self.config.set("scale", scale)

    def set_muted(self, muted: bool) -> None:
        self.sound.muted = muted
        if muted:
            self.sound.stop()
        self.config.set("muted", muted)

    def toggle_visible(self) -> None:
        if self.isVisible():
            self.bubble.hide()
            self.spotlight.hide_spot()
            self.hide()
            self._user_hidden = True
            self._hidden_for_fullscreen = False
        else:
            self._user_hidden = False
            self._hidden_for_fullscreen = False
            self.show()
            self.raise_()

    def welcome(self) -> None:
        self.bubble.attach(self.geometry())
        self.bubble.info(
            self.i18n.t("welcome.title"),
            6000,
            self.i18n.t("welcome.detail"),
        )

    def shutdown(self) -> None:
        self._meal_token += 1
        self._click_timer.stop()
        self._fullscreen_timer.stop()
        self._pulse_timer.stop()
        worker = self._worker
        if worker is not None and worker.isRunning():
            worker.wait(2500)
        self._save_position()
        self.sound.stop()
        self.spotlight.close()
        self.bubble.close()
        self.close()
