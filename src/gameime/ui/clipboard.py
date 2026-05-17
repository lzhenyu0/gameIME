from __future__ import annotations

from PySide6.QtGui import QClipboard


class QtTextClipboard:
    """只保存和恢复文本剪贴板内容。"""

    def __init__(self, clipboard: QClipboard) -> None:
        self._clipboard = clipboard

    def text(self) -> str:
        return self._clipboard.text()

    def set_text(self, text: str) -> None:
        self._clipboard.setText(text)
