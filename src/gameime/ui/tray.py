from __future__ import annotations

import logging
import os
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

logger = logging.getLogger(__name__)

TRAY_TOOLTIP = "游戏中文输入中转器 - 运行中"


class GameIMETray:
    """系统托盘入口，用于确认程序常驻和退出。"""

    def __init__(
        self,
        *,
        log_file: Path,
        quit_callback: Callable[[], None],
        open_path: Callable[[Path], None] | None = None,
    ) -> None:
        self.tooltip = TRAY_TOOLTIP
        self._log_file = log_file
        self._quit_callback = quit_callback
        self._open_path = open_path or _open_path
        self._menu = QMenu()
        self._status_action = self._menu.addAction("运行中")
        self._status_action.setEnabled(False)
        self._open_log_action = self._menu.addAction("打开日志")
        self._open_log_action.triggered.connect(self.open_log)
        self._menu.addSeparator()
        self._exit_action = self._menu.addAction("退出")
        self._exit_action.triggered.connect(self.exit)

        self._tray = QSystemTrayIcon(create_tray_icon())
        self._tray.setToolTip(self.tooltip)
        self._tray.setContextMenu(self._menu)
        self._tray.activated.connect(self._on_activated)

    def show(self) -> None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            logger.warning("系统托盘不可用，跳过托盘图标显示")
            return
        self._tray.show()
        logger.info("已显示系统托盘图标")

    def hide(self) -> None:
        self._tray.hide()

    def menu_actions(self):
        return self._menu.actions()

    def open_log(self) -> None:
        self._open_path(self._log_file)

    def exit(self) -> None:
        logger.info("通过系统托盘退出程序")
        self._quit_callback()

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self._tray.showMessage(
                "游戏中文输入中转器",
                "程序正在后台运行",
                QSystemTrayIcon.MessageIcon.Information,
                1800,
            )


def create_tray_icon() -> QIcon:
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor("#1f2937"))
    painter.setPen(QPen(QColor("#60a5fa"), 3))
    painter.drawRoundedRect(4, 4, 56, 56, 12, 12)
    painter.setPen(QColor("#f9fafb"))
    font = QFont("Segoe UI", 14, QFont.Weight.Bold)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "IME")
    painter.end()

    return QIcon(pixmap)


def _open_path(path: Path) -> None:
    try:
        os.startfile(path)  # noqa: S606
    except OSError:
        logger.exception("打开日志失败 path=%s", path)
