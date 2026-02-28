#!/usr/bin/env python3
"""Basic KDE Wayland overlay window."""

from __future__ import annotations

import sys

from PyQt6 import QtCore, QtGui, QtWidgets

from overlay.display_info import get_mode_refresh_hz
from overlay.refresh_sampler import RefreshSampler


class BasicOverlay(QtWidgets.QWidget):
    """Small always-on-top overlay with live refresh estimate."""

    def __init__(self, screen: QtGui.QScreen) -> None:
        super().__init__()
        flags = (
            QtCore.Qt.WindowType.FramelessWindowHint
            | QtCore.Qt.WindowType.Tool
            | QtCore.Qt.WindowType.WindowStaysOnTopHint
        )
        self.setWindowFlags(flags)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.resize(360, 86)
        self.move(screen.geometry().x() + 24, screen.geometry().y() + 24)
        self._screen_name = screen.name()

        self._sampler = RefreshSampler(window_sec=1.0)
        self._live_hz: float | None = None
        self._mode_hz: float | None = get_mode_refresh_hz(self._screen_name)

        self._tick_timer = QtCore.QTimer(self)
        self._tick_timer.setTimerType(QtCore.Qt.TimerType.PreciseTimer)
        self._tick_timer.timeout.connect(self.update)
        self._tick_timer.start(0)

        self._mode_timer = QtCore.QTimer(self)
        self._mode_timer.timeout.connect(self._refresh_mode_hz)
        self._mode_timer.start(2000)

    def _refresh_mode_hz(self) -> None:
        self._mode_hz = get_mode_refresh_hz(self._screen_name)

    def paintEvent(self, event: QtGui.QPaintEvent) -> None:  # noqa: N802
        self._live_hz = self._sampler.add_frame()

        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
        rect = self.rect()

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
        text = f"{live}   |   {mode}"
        painter.drawText(
            rect.adjusted(14, 10, -14, -10),
            QtCore.Qt.AlignmentFlag.AlignVCenter,
            text,
        )
        super().paintEvent(event)


def main() -> int:
    app = QtWidgets.QApplication(sys.argv)
    primary = app.primaryScreen()
    if primary is None:
        return 1

    overlay = BasicOverlay(primary)
    overlay.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
