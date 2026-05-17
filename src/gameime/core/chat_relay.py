from __future__ import annotations

from dataclasses import dataclass
from enum import Enum, auto


class ChatRelayAction(Enum):
    IGNORE = auto()
    OPEN_INPUT = auto()
    SEND_TEXT = auto()
    CANCEL = auto()


class ChatRelayPhase(Enum):
    IDLE = auto()
    OPEN_SCHEDULED = auto()
    INPUT_ACTIVE = auto()
    FOCUS_LOST_PENDING = auto()
    SENDING = auto()
    CANCELING = auto()


@dataclass(frozen=True)
class ChatRelayResult:
    action: ChatRelayAction
    target_hwnd: int | None = None
    text: str = ""


class ChatRelayState:
    """聊天输入中转状态机。"""

    def __init__(self) -> None:
        self.pending_target_hwnd: int | None = None
        self.phase = ChatRelayPhase.IDLE

    @property
    def is_input_open(self) -> bool:
        return self.phase in {
            ChatRelayPhase.OPEN_SCHEDULED,
            ChatRelayPhase.INPUT_ACTIVE,
            ChatRelayPhase.FOCUS_LOST_PENDING,
        }

    @property
    def is_sending(self) -> bool:
        return self.phase == ChatRelayPhase.SENDING

    def on_game_enter(
        self,
        *,
        is_target_window: bool,
        foreground_hwnd: int | None,
    ) -> ChatRelayResult:
        if self.phase != ChatRelayPhase.IDLE or not is_target_window or not foreground_hwnd:
            return ChatRelayResult(ChatRelayAction.IGNORE)

        self.pending_target_hwnd = foreground_hwnd
        self.phase = ChatRelayPhase.OPEN_SCHEDULED
        return ChatRelayResult(ChatRelayAction.OPEN_INPUT, target_hwnd=foreground_hwnd)

    def on_open_timer(
        self,
        *,
        is_target_window: bool,
        foreground_hwnd: int | None,
    ) -> ChatRelayResult:
        target_hwnd = self.pending_target_hwnd
        if self.phase != ChatRelayPhase.OPEN_SCHEDULED or not target_hwnd:
            return ChatRelayResult(ChatRelayAction.IGNORE)

        if is_target_window and foreground_hwnd == target_hwnd:
            self.phase = ChatRelayPhase.INPUT_ACTIVE
            return ChatRelayResult(ChatRelayAction.OPEN_INPUT, target_hwnd=target_hwnd)

        self.pending_target_hwnd = None
        self.phase = ChatRelayPhase.IDLE
        return ChatRelayResult(ChatRelayAction.IGNORE)

    def submit(self, text: str) -> ChatRelayResult:
        target_hwnd = self.pending_target_hwnd
        normalized_text = text.strip()
        self.pending_target_hwnd = None

        if not target_hwnd or not normalized_text:
            self.phase = ChatRelayPhase.CANCELING if target_hwnd else ChatRelayPhase.IDLE
            return ChatRelayResult(ChatRelayAction.CANCEL, target_hwnd=target_hwnd)

        self.phase = ChatRelayPhase.SENDING
        return ChatRelayResult(
            ChatRelayAction.SEND_TEXT,
            target_hwnd=target_hwnd,
            text=normalized_text,
        )

    def cancel(self) -> ChatRelayResult:
        target_hwnd = self.pending_target_hwnd
        self.pending_target_hwnd = None
        self.phase = ChatRelayPhase.CANCELING if target_hwnd else ChatRelayPhase.IDLE
        return ChatRelayResult(ChatRelayAction.CANCEL, target_hwnd=target_hwnd)

    def on_focus_lost(self) -> ChatRelayResult:
        if self.phase == ChatRelayPhase.SENDING:
            return ChatRelayResult(ChatRelayAction.IGNORE)

        if self.phase == ChatRelayPhase.INPUT_ACTIVE:
            self.phase = ChatRelayPhase.FOCUS_LOST_PENDING
        return ChatRelayResult(ChatRelayAction.IGNORE)

    def on_focus_restored(self) -> ChatRelayResult:
        if self.phase == ChatRelayPhase.FOCUS_LOST_PENDING:
            self.phase = ChatRelayPhase.INPUT_ACTIVE
        return ChatRelayResult(ChatRelayAction.IGNORE)

    def on_focus_lost_timer(
        self,
        *,
        is_target_window: bool,
        foreground_hwnd: int | None,
    ) -> ChatRelayResult:
        target_hwnd = self.pending_target_hwnd
        if self.phase != ChatRelayPhase.FOCUS_LOST_PENDING or not target_hwnd:
            return ChatRelayResult(ChatRelayAction.IGNORE)

        self.pending_target_hwnd = None
        if is_target_window and foreground_hwnd == target_hwnd:
            self.phase = ChatRelayPhase.CANCELING
            return ChatRelayResult(ChatRelayAction.CANCEL, target_hwnd=target_hwnd)

        self.phase = ChatRelayPhase.IDLE
        return ChatRelayResult(ChatRelayAction.CANCEL)

    def on_send_finished(self, *, success: bool) -> ChatRelayResult:
        self.pending_target_hwnd = None
        self.phase = ChatRelayPhase.IDLE if success else ChatRelayPhase.INPUT_ACTIVE
        return ChatRelayResult(ChatRelayAction.IGNORE)

    def restore_pending_target(self, target_hwnd: int) -> None:
        self.pending_target_hwnd = target_hwnd
        self.phase = ChatRelayPhase.INPUT_ACTIVE

    def begin_sending(self) -> None:
        self.phase = ChatRelayPhase.SENDING

    def finish_sending(self) -> None:
        self.phase = ChatRelayPhase.IDLE

    def finish_canceling(self) -> None:
        if self.phase == ChatRelayPhase.CANCELING:
            self.phase = ChatRelayPhase.IDLE
