#!/usr/bin/env python3
"""Overlay app entrypoint."""

from __future__ import annotations

import sys

from PyQt6 import QtCore, QtGui, QtWidgets

from overlay.ui_overlay import OverlayWindow


class OverlayApp(QtCore.QObject):
    """Manage one overlay per screen."""

    def __init__(self, app: QtWidgets.QApplication) -> None:
        super().__init__()
        self._app = app
        self._overlays: dict[int, tuple[QtGui.QScreen, OverlayWindow]] = {}

        for screen in app.screens():
            self._add_screen(screen)

        app.screenAdded.connect(self._add_screen)
        app.screenRemoved.connect(self._remove_screen)

    @QtCore.pyqtSlot(QtGui.QScreen)
    def _add_screen(self, screen: QtGui.QScreen) -> None:
        key = id(screen)
        if key in self._overlays:
            return
        overlay = OverlayWindow(screen)
        self._overlays[key] = (screen, overlay)
        overlay.show()

    @QtCore.pyqtSlot(QtGui.QScreen)
    def _remove_screen(self, screen: QtGui.QScreen) -> None:
        removed = [k for k, (current, _) in self._overlays.items() if current is screen]
        if not removed:
            removed = [k for k, (current, _) in self._overlays.items() if current.name() == screen.name()]
        for key in removed:
            _, overlay = self._overlays.pop(key)
            overlay.close()


def main() -> int:
    app = QtWidgets.QApplication(sys.argv)
    if not app.screens():
        return 1

    overlay_app = OverlayApp(app)
    app.setProperty("overlay_app", overlay_app)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
