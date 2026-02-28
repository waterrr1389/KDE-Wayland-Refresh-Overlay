"""Overlay UI widget."""

from __future__ import annotations

from time import perf_counter

from PyQt6 import QtCore, QtGui, QtWidgets
from PyQt6.QtOpenGLWidgets import QOpenGLWidget

from overlay.display_info import get_mode_refresh_hz
from overlay.refresh_sampler import RefreshSampler


class OverlayWindow(QOpenGLWidget):
    """Per-screen overlay that shows live and mode refresh rates."""

    def __init__(
        self,
        screen: QtGui.QScreen,
        smoothing_window_sec: float = 1.0,
        poll_modehz_sec: float = 2.0,
        style: str = "dashboard",
    ) -> None:
        super().__init__()
        flags = (
            QtCore.Qt.WindowType.FramelessWindowHint
            | QtCore.Qt.WindowType.Tool
            | QtCore.Qt.WindowType.WindowStaysOnTopHint
            | QtCore.Qt.WindowType.WindowDoesNotAcceptFocus
            | QtCore.Qt.WindowType.BypassWindowManagerHint
        )
        self.setWindowFlags(flags)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setAutoFillBackground(False)
        self.resize(500, 94)
        self.move(screen.geometry().x() + 24, screen.geometry().y() + 24)

        self._screen_name = screen.name()
        self._style = style
        self._click_through = False
        self._drag_anchor: QtCore.QPoint | None = None
        self._drag_anchor_local: QtCore.QPointF | None = None
        self._drag_start: QtCore.QPoint | None = None
        self._sampler = RefreshSampler(window_sec=smoothing_window_sec)
        self._live_hz: float | None = None
        self._live_hz_raw: float | None = None
        self._mode_hz: float | None = get_mode_refresh_hz(self._screen_name)
        self._last_live_update = perf_counter()
        self._screen_rate_hz = screen.refreshRate() if screen.refreshRate() > 0 else None

        self._mode_timer = QtCore.QTimer(self)
        self._mode_timer.timeout.connect(self._refresh_mode_hz)
        self._mode_timer.start(max(100, int(poll_modehz_sec * 1000)))

        self._raise_timer = QtCore.QTimer(self)
        self._raise_timer.timeout.connect(self._refresh_stacking)
        self._raise_timer.start(1200)

        screen.refreshRateChanged.connect(self._on_screen_refresh_changed)
        self.frameSwapped.connect(self._on_frame_swapped)
        QtCore.QTimer.singleShot(0, self.update)
        self.set_click_through(True)

    def _on_frame_swapped(self) -> None:
        sampled = self._sampler.add_frame()
        if sampled is not None:
            if self._mode_hz is not None:
                sampled = min(sampled, self._mode_hz)
            self._live_hz_raw = sampled
            if self._live_hz is None:
                self._live_hz = sampled
            else:
                delta = sampled - self._live_hz
                if abs(delta) >= 0.3:
                    self._live_hz += delta * 0.18
            self._last_live_update = perf_counter()
        self.update()

    def _on_screen_refresh_changed(self, hz: float) -> None:
        self._screen_rate_hz = hz if hz > 0 else None

    def _refresh_mode_hz(self) -> None:
        self._mode_hz = get_mode_refresh_hz(self._screen_name)
        if self._live_hz is not None and self._mode_hz is not None:
            self._live_hz = min(self._live_hz, self._mode_hz)
        if self._live_hz_raw is not None and self._mode_hz is not None:
            self._live_hz_raw = min(self._live_hz_raw, self._mode_hz)

    def _refresh_stacking(self) -> None:
        if self.isVisible():
            self.raise_()

    def _current_top_left(self) -> QtCore.QPoint:
        window_handle = self.windowHandle()
        if window_handle is not None:
            return window_handle.position()
        return self.frameGeometry().topLeft()

    def _restore_top_left(self, top_left: QtCore.QPoint) -> None:
        if not self.isVisible():
            return
        self.move(top_left)
        self.raise_()

    def set_click_through(self, enabled: bool) -> None:
        if self._click_through == enabled:
            return
        self._click_through = enabled
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TransparentForMouseEvents, enabled)
        self.setCursor(
            QtCore.Qt.CursorShape.ArrowCursor
            if enabled
            else QtCore.Qt.CursorShape.SizeAllCursor
        )
        # On Wayland, dynamically toggling WindowTransparentForInput can remain
        # stuck and keep the window non-interactive. Qt attribute toggle is
        # more reliable for switching PASS <-> DRAG at runtime.
        if self.isVisible():
            top_left = QtCore.QPoint(self._current_top_left())
            self.hide()
            self.show()
            self.move(top_left)
            QtCore.QTimer.singleShot(0, lambda: self._restore_top_left(top_left))
            self.raise_()

    def is_click_through(self) -> bool:
        return self._click_through

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
        if self._click_through:
            event.ignore()
            return
        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            # Prefer compositor-managed move on Wayland.
            window_handle = self.windowHandle()
            if window_handle is not None and window_handle.startSystemMove():
                event.accept()
                return

            # Fallback path for compositors/platforms where system move fails.
            self._drag_anchor = event.globalPosition().toPoint()
            self._drag_anchor_local = event.position()
            self._drag_start = self.frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
        if self._click_through:
            event.ignore()
            return
        if self._drag_anchor is not None and self._drag_start is not None:
            offset = event.globalPosition().toPoint() - self._drag_anchor
            if offset.isNull() and self._drag_anchor_local is not None:
                local_offset = event.position() - self._drag_anchor_local
                offset = QtCore.QPoint(round(local_offset.x()), round(local_offset.y()))
            self.move(self._drag_start + offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
        if self._click_through:
            event.ignore()
            return
        self._drag_anchor = None
        self._drag_anchor_local = None
        self._drag_start = None
        super().mouseReleaseEvent(event)

    def paintGL(self) -> None:  # noqa: N802
        # If frame callbacks stop for too long, hide stale LIVE value.
        now = perf_counter()
        if now - self._last_live_update > 2.0:
            self._live_hz = None
            self._live_hz_raw = None

        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        rect = self.rect()
        painter.setCompositionMode(QtGui.QPainter.CompositionMode.CompositionMode_Source)
        painter.fillRect(rect, QtCore.Qt.GlobalColor.transparent)
        painter.setCompositionMode(QtGui.QPainter.CompositionMode.CompositionMode_SourceOver)

        if self._style == "dashboard":
            painter.setPen(QtCore.Qt.PenStyle.NoPen)
            painter.setBrush(QtGui.QColor(0, 0, 0, 170))
            painter.drawRoundedRect(rect, 12, 12)

            border = QtGui.QPen(QtGui.QColor(157, 245, 156, 180), 1.2)
            painter.setPen(border)
            painter.setBrush(QtCore.Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 12, 12)

        painter.setPen(QtGui.QColor(157, 245, 156))
        font = QtGui.QFont("DejaVu Sans", 13)
        font.setBold(True)
        painter.setFont(font)
        live = "LIVE -- Hz" if self._live_hz is None else f"LIVE {int(self._live_hz + 0.5):3d} Hz (est)"
        mode = "MODE N/A" if self._mode_hz is None else f"MODE {int(self._mode_hz + 0.5):3d} Hz"
        screen_rate = (
            "SCR N/A" if self._screen_rate_hz is None else f"SCR {int(self._screen_rate_hz + 0.5):3d} Hz"
        )
        input_mode = "PASS" if self._click_through else "DRAG"
        top_line = live
        bottom_line = f"{mode}   |   {screen_rate}   |   {input_mode}"
        painter.drawText(
            rect.adjusted(14, 10, -14, -44),
            QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter,
            top_line,
        )
        painter.drawText(
            rect.adjusted(14, 44, -14, -10),
            QtCore.Qt.AlignmentFlag.AlignLeft | QtCore.Qt.AlignmentFlag.AlignVCenter,
            bottom_line,
        )
        painter.end()
