#!/usr/bin/env python3
"""Overlay app entrypoint."""

from __future__ import annotations

import sys

from PyQt6 import QtCore, QtGui, QtWidgets

from overlay.tray import OverlayTray
from overlay.ui_overlay import OverlayWindow


class OverlayApp(QtCore.QObject):
    """Manage one overlay per screen."""

    def __init__(self, app: QtWidgets.QApplication) -> None:
        super().__init__()
        self._app = app
        self._overlays: dict[int, tuple[QtGui.QScreen, OverlayWindow]] = {}
        self._click_through = True
        self._visible = True

        for screen in app.screens():
            self._add_screen(screen)

        app.screenAdded.connect(self._add_screen)
        app.screenRemoved.connect(self._remove_screen)
        self._tray = OverlayTray(
            app,
            toggle_input_mode=self.toggle_input_mode,
            toggle_visibility=self.toggle_visibility,
        )

    @QtCore.pyqtSlot(QtGui.QScreen)
    def _add_screen(self, screen: QtGui.QScreen) -> None:
        key = id(screen)
        if key in self._overlays:
            return
        overlay = OverlayWindow(screen)
        overlay.set_click_through(self._click_through)
        self._overlays[key] = (screen, overlay)
        if self._visible:
            overlay.show()

    @QtCore.pyqtSlot(QtGui.QScreen)
    def _remove_screen(self, screen: QtGui.QScreen) -> None:
        removed = [k for k, (current, _) in self._overlays.items() if current is screen]
        if not removed:
            removed = [k for k, (current, _) in self._overlays.items() if current.name() == screen.name()]
        for key in removed:
            _, overlay = self._overlays.pop(key)
            overlay.close()

    def toggle_input_mode(self) -> bool:
        self._click_through = not self._click_through
        for _, overlay in self._overlays.values():
            overlay.set_click_through(self._click_through)
        return self._click_through

    def toggle_visibility(self) -> bool:
        self._visible = not self._visible
        for _, overlay in self._overlays.values():
            overlay.setVisible(self._visible)
        return self._visible


def main() -> int:
    app = QtWidgets.QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    if not app.screens():
        return 1

    overlay_app = OverlayApp(app)
    app.setProperty("overlay_app", overlay_app)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
