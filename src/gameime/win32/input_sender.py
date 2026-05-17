from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

from gameime.win32 import user32

logger = logging.getLogger(__name__)


class ClipboardApi(Protocol):
    def text(self) -> str: ...

    def set_text(self, text: str) -> None: ...


class InputApi(Protocol):
    def is_window(self, hwnd: int) -> bool: ...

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


@dataclass(frozen=True)
class SendTimings:
    after_activate_ms: int = 150
    after_paste_ms: int = 80
    after_enter_ms: int = 600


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
        if not self._input.is_window(target_hwnd):
            logger.warning("目标游戏窗口已失效 hwnd=%s", target_hwnd)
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
        if not self._input.is_window(target_hwnd):
            logger.warning("目标游戏窗口已失效，跳过取消聊天 hwnd=%s", target_hwnd)
            return

        self._input.activate_window(target_hwnd)
        self._sleeper.sleep(0.05)
        self._input.send_escape()


class AsyncGameTextSender:
    """用主事件循环分步发送文本，避免 sleep 卡住 Qt UI。"""

    def __init__(
        self,
        *,
        clipboard: ClipboardApi,
        schedule: Callable[[int, Callable[[], None]], None],
        input_api: InputApi = user32,
        timings: SendTimings | None = None,
    ) -> None:
        self._clipboard = clipboard
        self._input = input_api
        self._schedule = schedule
        self._timings = timings or SendTimings()
        self._busy = False
        self._target_hwnd: int | None = None
        self._previous_text = ""
        self._sent_text = ""
        self._finished: Callable[[bool], None] | None = None
        self._generation = 0

    def send_text(
        self,
        *,
        target_hwnd: int,
        text: str,
        finished: Callable[[bool], None],
    ) -> bool:
        if self._busy:
            logger.warning("发送器正忙，拒绝新的提交 hwnd=%s", target_hwnd)
            return False
        if not text:
            return False
        if not self._input.is_window(target_hwnd):
            logger.warning("目标游戏窗口已失效 hwnd=%s", target_hwnd)
            return False

        self._generation += 1
        generation = self._generation
        self._busy = True
        self._target_hwnd = target_hwnd
        self._finished = finished
        self._previous_text = self._clipboard.text()
        self._sent_text = text
        self._clipboard.set_text(text)

        if not self._input.activate_window(target_hwnd):
            logger.warning("激活游戏窗口失败 hwnd=%s", target_hwnd)
            self._finish(False, generation)
            return True

        self._schedule(
            self._timings.after_activate_ms,
            lambda: self._paste_after_activation(generation),
        )
        return True

    def _paste_after_activation(self, generation: int) -> None:
        if not self._is_current_generation(generation):
            return

        target_hwnd = self._target_hwnd
        if target_hwnd is None:
            self._finish(False, generation)
            return

        if not self._input.is_foreground_window(target_hwnd):
            logger.warning("游戏窗口未回到前台 hwnd=%s", target_hwnd)
            self._finish(False, generation)
            return

        if not self._input.send_ctrl_v():
            logger.warning("发送 Ctrl+V 失败 hwnd=%s", target_hwnd)
            self._finish(False, generation)
            return

        self._schedule(
            self._timings.after_paste_ms,
            lambda: self._enter_after_paste(generation),
        )

    def _enter_after_paste(self, generation: int) -> None:
        if not self._is_current_generation(generation):
            return

        target_hwnd = self._target_hwnd
        if target_hwnd is None:
            self._finish(False, generation)
            return

        if not self._input.send_enter():
            logger.warning("发送 Enter 失败 hwnd=%s", target_hwnd)
            self._finish(False, generation)
            return

        self._schedule(self._timings.after_enter_ms, lambda: self._finish(True, generation))

    def _finish(self, success: bool, generation: int | None = None) -> None:
        if generation is not None and not self._is_current_generation(generation):
            return

        finished = self._finished
        previous_text = self._previous_text
        sent_text = self._sent_text
        self._busy = False
        self._target_hwnd = None
        self._previous_text = ""
        self._sent_text = ""
        self._finished = None
        if self._clipboard.text() == sent_text:
            self._clipboard.set_text(previous_text)
        else:
            logger.debug("剪贴板已被用户修改，跳过恢复")
        if finished is not None:
            finished(success)

    def _is_current_generation(self, generation: int) -> bool:
        return self._busy and generation == self._generation
