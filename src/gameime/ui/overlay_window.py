from __future__ import annotations

import logging

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QWidget

from gameime.core.overlay_state import OverlayState
from gameime.core.window_tracker import WindowRect
from gameime.ui.candidate_view import CandidateView
from gameime.win32.user32 import apply_overlay_window_styles

logger = logging.getLogger(__name__)


class OverlayWindow(QWidget):
    """透明置顶悬浮窗。"""

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setWindowFlag(Qt.WindowType.WindowDoesNotAcceptFocus, True)
        self._view = CandidateView()
        self._view.setParent(self)
        self.resize(self._view.sizeHint())

    def initialize_native_styles(self) -> None:
        hwnd = int(self.winId())
        apply_overlay_window_styles(hwnd)
        logger.info("已应用悬浮窗扩展样式 hwnd=%s", hwnd)

    def show_state(self, state: OverlayState, target_rect: WindowRect | None) -> None:
        if not state.visible:
            if self.isVisible():
                logger.debug("隐藏悬浮窗")
                self.hide()
            return

        self._view.update_state(state)
        self.move(_anchor_point(target_rect))
        if not self.isVisible():
            logger.debug("显示悬浮窗")
            self.show()
        self.raise_()


def _anchor_point(target_rect: WindowRect | None) -> QPoint:
    if target_rect is None:
        return QPoint(120, 120)
    return QPoint(target_rect.left + 80, target_rect.top + 80)
