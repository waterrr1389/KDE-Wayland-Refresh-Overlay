"""System tray integration for overlay controls."""

from __future__ import annotations

from collections.abc import Callable

from PyQt6 import QtGui, QtWidgets


class OverlayTray(QtWidgets.QSystemTrayIcon):
    """Tray icon with controls for input mode and visibility."""

    def __init__(
        self,
        parent: QtWidgets.QApplication,
        toggle_input_mode: Callable[[], bool],
        toggle_visibility: Callable[[], bool],
    ) -> None:
        icon = QtGui.QIcon.fromTheme("video-display")
        if icon.isNull():
            pix = QtGui.QPixmap(32, 32)
            pix.fill(QtGui.QColor(0, 0, 0, 0))
            painter = QtGui.QPainter(pix)
            painter.setRenderHint(QtGui.QPainter.RenderHint.Antialiasing, True)
            painter.setBrush(QtGui.QColor(157, 245, 156))
            painter.setPen(QtGui.QColor(18, 28, 19))
            painter.drawEllipse(2, 2, 28, 28)
            painter.end()
            icon = QtGui.QIcon(pix)

        super().__init__(icon, parent)
        self._toggle_input_mode = toggle_input_mode
        self._toggle_visibility = toggle_visibility

        menu = QtWidgets.QMenu()
        self._input_action = menu.addAction("Switch to Drag Mode")
        self._visibility_action = menu.addAction("Hide Overlay")
        menu.addSeparator()
        quit_action = menu.addAction("Quit")

        self._input_action.triggered.connect(self._on_toggle_input)
        self._visibility_action.triggered.connect(self._on_toggle_visibility)
        quit_action.triggered.connect(parent.quit)

        self.setContextMenu(menu)
        self.setToolTip("Refresh Overlay")
        self.show()

    def _on_toggle_input(self) -> None:
        click_through = self._toggle_input_mode()
        self._input_action.setText(
            "Switch to Drag Mode" if click_through else "Switch to Click-Through"
        )

    def _on_toggle_visibility(self) -> None:
        visible = self._toggle_visibility()
        self._visibility_action.setText("Hide Overlay" if visible else "Show Overlay")
