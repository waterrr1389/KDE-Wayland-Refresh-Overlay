#!/usr/bin/env python3
"""Overlay app entrypoint."""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass

from PyQt6 import QtCore, QtGui, QtWidgets

from overlay.tray import OverlayTray
from overlay.ui_overlay import OverlayWindow


@dataclass(slots=True)
class AppConfig:
    all_screens: bool
    smoothing_window_sec: float
    poll_modehz_sec: float
    style: str
    start_clickthrough: bool


class OverlayApp(QtCore.QObject):
    """Manage one overlay per screen."""

    def __init__(self, app: QtWidgets.QApplication, config: AppConfig) -> None:
        super().__init__()
        self._app = app
        self._config = config
        self._overlays: dict[int, tuple[QtGui.QScreen, OverlayWindow]] = {}
        self._click_through = config.start_clickthrough
        self._visible = True

        if config.all_screens:
            for screen in app.screens():
                self._add_screen(screen)
            app.screenAdded.connect(self._add_screen)
            app.screenRemoved.connect(self._remove_screen)
        else:
            primary = app.primaryScreen()
            if primary is not None:
                self._add_screen(primary)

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
        overlay = OverlayWindow(
            screen,
            smoothing_window_sec=self._config.smoothing_window_sec,
            poll_modehz_sec=self._config.poll_modehz_sec,
            style=self._config.style,
        )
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


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="KDE Wayland refresh-rate overlay")
    parser.add_argument("--smoothing-window-sec", type=float, default=1.0)
    parser.add_argument("--poll-modehz-sec", type=float, default=2.0)
    parser.add_argument("--style", choices=["dashboard"], default="dashboard")
    parser.add_argument(
        "--all-screens",
        action="store_true",
        default=True,
        help="Show overlays on all screens (default).",
    )
    parser.add_argument(
        "--primary-only",
        action="store_true",
        help="Show overlay only on the primary screen.",
    )
    parser.add_argument(
        "--start-clickthrough",
        action="store_true",
        default=True,
        help="Start in click-through mode (default).",
    )
    parser.add_argument(
        "--start-draggable",
        action="store_true",
        help="Start in draggable mode.",
    )
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args(sys.argv[1:])
    app = QtWidgets.QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    if not app.screens():
        return 1

    config = AppConfig(
        all_screens=not args.primary_only,
        smoothing_window_sec=max(0.2, args.smoothing_window_sec),
        poll_modehz_sec=max(0.1, args.poll_modehz_sec),
        style=args.style,
        start_clickthrough=not args.start_draggable,
    )
    overlay_app = OverlayApp(app, config)
    app.setProperty("overlay_app", overlay_app)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
