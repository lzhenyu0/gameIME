from __future__ import annotations

from typing import override

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QLineEdit, QVBoxLayout, QWidget

from gameime.core.window_tracker import WindowRect


class GameChatInputWindow(QWidget):
    """临时获取焦点的中文输入盒。"""

    submitted = Signal(str)
    canceled = Signal()

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool,
        )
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
        self.resize(500, 52)

    def open_for_target(self, target_rect: WindowRect | None) -> None:
        self._edit.clear()
        self.move(_anchor_point(target_rect))
        self.show()
        self.raise_()
        self.activateWindow()
        self._edit.setFocus(Qt.FocusReason.ShortcutFocusReason)

    def close_input(self) -> None:
        self._edit.clear()
        self.hide()

    def hide_preserving_text(self) -> None:
        self.hide()

    def restore_input_focus(self) -> None:
        self.show()
        self.raise_()
        self.activateWindow()
        self._edit.setFocus(Qt.FocusReason.ShortcutFocusReason)

    @override
    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if event.key() == Qt.Key.Key_Escape:
            self.canceled.emit()
            return
        super().keyPressEvent(event)

    def _submit(self) -> None:
        self.submitted.emit(self._edit.text())


def _anchor_point(target_rect: WindowRect | None) -> QPoint:
    if target_rect is None:
        return QPoint(120, 120)
    return QPoint(target_rect.left + 80, target_rect.top + 80)
