from __future__ import annotations

import logging
import time
from typing import Protocol

from gameime.win32 import user32

logger = logging.getLogger(__name__)


class ClipboardApi(Protocol):
    def text(self) -> str: ...

    def set_text(self, text: str) -> None: ...


class InputApi(Protocol):
    def activate_window(self, hwnd: int) -> bool: ...

    def is_foreground_window(self, hwnd: int) -> bool: ...

    def send_ctrl_v(self) -> bool: ...

    def send_enter(self) -> bool: ...

    def send_escape(self) -> bool: ...


class Sleeper(Protocol):
    def sleep(self, seconds: float) -> None: ...


class TimeSleeper:
    def sleep(self, seconds: float) -> None:
        time.sleep(seconds)


class GameTextSender:
    """把输入盒文本粘贴并发送到游戏聊天框。"""

    def __init__(
        self,
        *,
        clipboard: ClipboardApi,
        input_api: InputApi = user32,
        sleeper: Sleeper | None = None,
    ) -> None:
        self._clipboard = clipboard
        self._input = input_api
        self._sleeper = sleeper or TimeSleeper()

    def send_text(self, *, target_hwnd: int, text: str) -> bool:
        if not text:
            return False

        previous_text = self._clipboard.text()
        self._clipboard.set_text(text)
        try:
            if not self._input.activate_window(target_hwnd):
                logger.warning("激活游戏窗口失败 hwnd=%s", target_hwnd)
                return False

            self._sleeper.sleep(0.15)
            if not self._input.is_foreground_window(target_hwnd):
                logger.warning("游戏窗口未回到前台 hwnd=%s", target_hwnd)
                return False

            if not self._input.send_ctrl_v():
                logger.warning("发送 Ctrl+V 失败 hwnd=%s", target_hwnd)
                return False
            self._sleeper.sleep(0.08)

            if not self._input.send_enter():
                logger.warning("发送 Enter 失败 hwnd=%s", target_hwnd)
                return False
            self._sleeper.sleep(0.6)
            return True
        finally:
            self._clipboard.set_text(previous_text)

    def cancel_chat(self, *, target_hwnd: int) -> None:
        self._input.activate_window(target_hwnd)
        self._sleeper.sleep(0.05)
        self._input.send_escape()
