#!/usr/bin/env python3
"""Basic KDE Wayland overlay window."""

from __future__ import annotations

import sys

from PyQt6 import QtCore, QtGui, QtWidgets


class BasicOverlay(QtWidgets.QWidget):
    """Small always-on-top overlay with static text."""

    def __init__(self, screen: QtGui.QScreen) -> None:
        super().__init__()
        flags = (
            QtCore.Qt.WindowType.FramelessWindowHint
            | QtCore.Qt.WindowType.Tool
            | QtCore.Qt.WindowType.WindowStaysOnTopHint
        )
        self.setWindowFlags(flags)
        self.setAttribute(QtCore.Qt.WidgetAttribute.WA_TranslucentBackground, True)

        label = QtWidgets.QLabel("Refresh Overlay", self)
        label.setStyleSheet(
            """
            color: #9df59c;
            background-color: rgba(0, 0, 0, 170);
            padding: 8px 12px;
            border: 1px solid rgba(157, 245, 156, 150);
            border-radius: 8px;
            font: 700 16px 'DejaVu Sans';
            """
        )
        label.adjustSize()

        self.resize(label.size())
        self.move(screen.geometry().x() + 24, screen.geometry().y() + 24)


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
