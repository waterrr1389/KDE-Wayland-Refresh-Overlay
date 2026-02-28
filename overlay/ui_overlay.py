"""Overlay UI widget."""

from __future__ import annotations

from PyQt6 import QtCore, QtGui, QtWidgets

from overlay.display_info import get_mode_refresh_hz
from overlay.refresh_sampler import RefreshSampler


class OverlayWindow(QtWidgets.QWidget):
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
        )
        self.setWindowFlags(flags)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.resize(500, 94)
        self.move(screen.geometry().x() + 24, screen.geometry().y() + 24)

        self._screen_name = screen.name()
        self._style = style
        self._click_through = False
        self._drag_anchor: QtCore.QPoint | None = None
        self._drag_start: QtCore.QPoint | None = None
        self._sampler = RefreshSampler(window_sec=smoothing_window_sec)
        self._live_hz: float | None = None
        self._mode_hz: float | None = get_mode_refresh_hz(self._screen_name)

        self._sample_timer = QtCore.QTimer(self)
        self._sample_timer.setTimerType(QtCore.Qt.TimerType.PreciseTimer)
        self._sample_timer.timeout.connect(self._on_sample_tick)
        self._retune_sample_timer()
        self._sample_timer.start()

        self._mode_timer = QtCore.QTimer(self)
        self._mode_timer.timeout.connect(self._refresh_mode_hz)
        self._mode_timer.start(max(100, int(poll_modehz_sec * 1000)))

        self.set_click_through(True)

    def _target_sample_hz(self) -> float:
        candidates: list[float] = []
        if self._mode_hz is not None:
            candidates.append(self._mode_hz)
        screen_rate = self.screen().refreshRate()
        if screen_rate > 0:
            candidates.append(screen_rate)
        for hz in candidates:
            if 24 <= hz <= 500:
                return hz
        return 60.0

    def _retune_sample_timer(self) -> None:
        interval_ms = max(1, round(1000.0 / self._target_sample_hz()))
        self._sample_timer.setInterval(interval_ms)

    def _on_sample_tick(self) -> None:
        sampled = self._sampler.add_frame()
        if sampled is not None:
            self._live_hz = sampled
        self.update()

    def _refresh_mode_hz(self) -> None:
        self._mode_hz = get_mode_refresh_hz(self._screen_name)
        self._retune_sample_timer()

    def set_click_through(self, enabled: bool) -> None:
        if self._click_through == enabled:
            return
        self._click_through = enabled
        self.setWindowFlag(QtCore.Qt.WindowType.WindowTransparentForInput, enabled)
        if self.isVisible():
            self.show()

    def is_click_through(self) -> bool:
        return self._click_through

    def mousePressEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
        if self._click_through:
            event.ignore()
            return
        if event.button() == QtCore.Qt.MouseButton.LeftButton:
            self._drag_anchor = event.globalPosition().toPoint()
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
            self.move(self._drag_start + offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QtGui.QMouseEvent) -> None:  # noqa: N802
        if self._click_through:
            event.ignore()
            return
        self._drag_anchor = None
        self._drag_start = None
        super().mouseReleaseEvent(event)

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802
        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        rect = self.rect()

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
        live = "LIVE --.- Hz" if self._live_hz is None else f"LIVE {self._live_hz:5.1f} Hz"
        mode = "MODE N/A" if self._mode_hz is None else f"MODE {self._mode_hz:5.1f} Hz"
        input_mode = "PASS" if self._click_through else "DRAG"
        top_line = live
        bottom_line = f"{mode}   |   {input_mode}   |   {self._screen_name}"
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
        super().paintEvent(event)
