from __future__ import annotations

import time
from typing import Protocol

from gameime.win32 import user32


class ClipboardApi(Protocol):
    def text(self) -> str: ...

    def set_text(self, text: str) -> None: ...


class InputApi(Protocol):
    def activate_window(self, hwnd: int) -> None: ...

    def send_ctrl_v(self) -> None: ...

    def send_enter(self) -> None: ...

    def send_escape(self) -> None: ...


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

    def send_text(self, *, target_hwnd: int, text: str) -> None:
        if not text:
            return

        previous_text = self._clipboard.text()
        self._clipboard.set_text(text)
        try:
            self._input.activate_window(target_hwnd)
            self._sleeper.sleep(0.08)
            self._input.send_ctrl_v()
            self._sleeper.sleep(0.05)
            self._input.send_enter()
            self._sleeper.sleep(0.2)
        finally:
            self._clipboard.set_text(previous_text)

    def cancel_chat(self, *, target_hwnd: int) -> None:
        self._input.activate_window(target_hwnd)
        self._sleeper.sleep(0.05)
        self._input.send_escape()
