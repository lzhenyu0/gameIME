from __future__ import annotations

from typing import override

from PySide6.QtCore import QEvent, QPoint, Qt, Signal
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication, QLineEdit, QVBoxLayout, QWidget

from gameime.core.window_tracker import WindowRect
from gameime.win32 import user32

CHAT_INPUT_WIDTH = 500
CHAT_INPUT_HEIGHT = 52
CHAT_INPUT_MARGIN = 16
CHAT_INPUT_VERTICAL_RATIO = 0.8


class GameChatInputWindow(QWidget):
    """临时获取焦点的中文输入盒。"""

    submitted = Signal(str)
    canceled = Signal()
    focus_lost = Signal()
    focus_restored = Signal()

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool,
        )
        self._close_on_deactivate = False
        self._deactivate_reported = False
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self._edit = QLineEdit()
        self._edit.setPlaceholderText("输入中文")
        self._edit.returnPressed.connect(self._submit)
        self._edit.setMinimumWidth(460)
        self._edit.setStyleSheet(
            """
            QLineEdit {
                background: rgba(24, 26, 32, 238);
                border: 1px solid rgba(92, 97, 110, 220);
                border-radius: 6px;
                color: #f0f4ff;
                font: 16px "Microsoft YaHei UI";
                padding: 12px 14px;
                selection-background-color: #3868be;
            }
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._edit)
        self.resize(CHAT_INPUT_WIDTH, CHAT_INPUT_HEIGHT)

    def open_for_target(self, target_rect: WindowRect | None) -> None:
        self._edit.clear()
        self.move(_anchor_point(target_rect))
        self.show()
        self.raise_()
        self.activateWindow()
        self._edit.setFocus(Qt.FocusReason.ShortcutFocusReason)
        self._close_on_deactivate = True
        self._deactivate_reported = False

    def close_input(self) -> None:
        self._close_on_deactivate = False
        self._deactivate_reported = False
        self._edit.clear()
        self.hide()

    def hide_preserving_text(self) -> None:
        self._close_on_deactivate = False
        self._deactivate_reported = False
        self.hide()

    def restore_input_focus(self) -> None:
        self.show()
        self.raise_()
        self.activateWindow()
        self._edit.setFocus(Qt.FocusReason.ShortcutFocusReason)
        self._close_on_deactivate = True
        self._deactivate_reported = False

    @override
    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_Escape:
            self.canceled.emit()
            return
        super().keyPressEvent(event)

    @override
    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.WindowDeactivate and self._close_on_deactivate:
            self._close_on_deactivate = False
            self._deactivate_reported = True
            self.focus_lost.emit()
        elif event.type() == QEvent.Type.WindowActivate and self._deactivate_reported:
            self._deactivate_reported = False
            self._close_on_deactivate = True
            self.focus_restored.emit()
        return super().event(event)

    def _submit(self) -> None:
        self.submitted.emit(self._edit.text())


def _anchor_point(
    target_rect: WindowRect | None,
    *,
    qt_desktop_rect: WindowRect | None = None,
    win32_desktop_rect: WindowRect | None = None,
) -> QPoint:
    if target_rect is None:
        return QPoint(120, 120)

    normalized_rect = _normalize_win32_rect_to_qt(
        target_rect,
        qt_desktop_rect=qt_desktop_rect or _qt_virtual_desktop_rect(),
        win32_desktop_rect=win32_desktop_rect or _win32_virtual_desktop_rect(),
    )
    desired_x = normalized_rect.left + (normalized_rect.width - CHAT_INPUT_WIDTH) // 2
    desired_y = (
        normalized_rect.top
        + int(normalized_rect.height * CHAT_INPUT_VERTICAL_RATIO)
        - CHAT_INPUT_HEIGHT // 2
    )
    return QPoint(
        _clamp(
            desired_x,
            normalized_rect.left + CHAT_INPUT_MARGIN,
            normalized_rect.right - CHAT_INPUT_WIDTH - CHAT_INPUT_MARGIN,
        ),
        _clamp(
            desired_y,
            normalized_rect.top + CHAT_INPUT_MARGIN,
            normalized_rect.bottom - CHAT_INPUT_HEIGHT - CHAT_INPUT_MARGIN,
        ),
    )


def _normalize_win32_rect_to_qt(
    rect: WindowRect,
    *,
    qt_desktop_rect: WindowRect | None,
    win32_desktop_rect: WindowRect | None,
) -> WindowRect:
    if (
        qt_desktop_rect is None
        or win32_desktop_rect is None
        or win32_desktop_rect.width <= 0
        or win32_desktop_rect.height <= 0
    ):
        return rect

    scale_x = qt_desktop_rect.width / win32_desktop_rect.width
    scale_y = qt_desktop_rect.height / win32_desktop_rect.height
    if abs(scale_x - 1.0) < 0.01 and abs(scale_y - 1.0) < 0.01:
        return rect

    return WindowRect(
        left=qt_desktop_rect.left + round((rect.left - win32_desktop_rect.left) * scale_x),
        top=qt_desktop_rect.top + round((rect.top - win32_desktop_rect.top) * scale_y),
        right=qt_desktop_rect.left + round((rect.right - win32_desktop_rect.left) * scale_x),
        bottom=qt_desktop_rect.top + round((rect.bottom - win32_desktop_rect.top) * scale_y),
    )


def _qt_virtual_desktop_rect() -> WindowRect | None:
    app = QApplication.instance()
    if app is None:
        return None

    screens = app.screens()
    if not screens:
        return None

    left = min(screen.geometry().left() for screen in screens)
    top = min(screen.geometry().top() for screen in screens)
    right = max(screen.geometry().right() + 1 for screen in screens)
    bottom = max(screen.geometry().bottom() + 1 for screen in screens)
    return WindowRect(left=left, top=top, right=right, bottom=bottom)


def _win32_virtual_desktop_rect() -> WindowRect | None:
    rect = user32.get_virtual_screen_rect()
    return WindowRect(
        left=int(rect.left),
        top=int(rect.top),
        right=int(rect.right),
        bottom=int(rect.bottom),
    )


def _clamp(value: int, minimum: int, maximum: int) -> int:
    if maximum < minimum:
        return minimum
    return max(minimum, min(value, maximum))
