from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto


class ChatRelayAction(Enum):
    IGNORE = auto()
    OPEN_INPUT = auto()
    SEND_TEXT = auto()
    CANCEL = auto()


@dataclass(frozen=True)
class ChatRelayResult:
    action: ChatRelayAction
    target_hwnd: int | None = None
    text: str = ""


class ChatRelayState:
    """聊天输入中转状态机。"""

    def __init__(self) -> None:
        self.pending_target_hwnd: int | None = None
        self.is_sending = False

    @property
    def is_input_open(self) -> bool:
        return self.pending_target_hwnd is not None

    def on_game_enter(
        self,
        *,
        is_target_window: bool,
        foreground_hwnd: int | None,
    ) -> ChatRelayResult:
        if self.is_sending or self.is_input_open or not is_target_window or not foreground_hwnd:
            return ChatRelayResult(ChatRelayAction.IGNORE)

        self.pending_target_hwnd = foreground_hwnd
        return ChatRelayResult(ChatRelayAction.OPEN_INPUT, target_hwnd=foreground_hwnd)

    def submit(self, text: str) -> ChatRelayResult:
        target_hwnd = self.pending_target_hwnd
        normalized_text = text.strip()
        self.pending_target_hwnd = None

        if not target_hwnd or not normalized_text:
            return ChatRelayResult(ChatRelayAction.CANCEL, target_hwnd=target_hwnd)

        return ChatRelayResult(
            ChatRelayAction.SEND_TEXT,
            target_hwnd=target_hwnd,
            text=normalized_text,
        )

    def cancel(self) -> ChatRelayResult:
        target_hwnd = self.pending_target_hwnd
        self.pending_target_hwnd = None
        return ChatRelayResult(ChatRelayAction.CANCEL, target_hwnd=target_hwnd)

    def restore_pending_target(self, target_hwnd: int) -> None:
        self.pending_target_hwnd = target_hwnd

    def begin_sending(self) -> None:
        self.is_sending = True

    def finish_sending(self) -> None:
        self.is_sending = False
