from gameime.core.chat_relay import ChatRelayAction, ChatRelayState


def test_enter_on_target_window_requests_input_box() -> None:
    state = ChatRelayState()

    result = state.on_game_enter(is_target_window=True, foreground_hwnd=100)

    assert result.action == ChatRelayAction.OPEN_INPUT
    assert result.target_hwnd == 100
    assert state.pending_target_hwnd == 100


def test_enter_on_non_target_window_is_ignored() -> None:
    state = ChatRelayState()

    result = state.on_game_enter(is_target_window=False, foreground_hwnd=100)

    assert result.action == ChatRelayAction.IGNORE
    assert state.pending_target_hwnd is None


def test_enter_is_ignored_when_input_box_is_open() -> None:
    state = ChatRelayState()
    state.on_game_enter(is_target_window=True, foreground_hwnd=100)

    result = state.on_game_enter(is_target_window=True, foreground_hwnd=100)

    assert result.action == ChatRelayAction.IGNORE


def test_enter_is_ignored_while_sending_text() -> None:
    state = ChatRelayState()
    state.begin_sending()

    result = state.on_game_enter(is_target_window=True, foreground_hwnd=100)

    assert result.action == ChatRelayAction.IGNORE
    assert state.pending_target_hwnd is None


def test_submit_text_requests_send_to_original_target() -> None:
    state = ChatRelayState()
    state.on_game_enter(is_target_window=True, foreground_hwnd=100)

    result = state.submit("  你好  ")

    assert result.action == ChatRelayAction.SEND_TEXT
    assert result.text == "你好"
    assert result.target_hwnd == 100
    assert state.pending_target_hwnd is None


def test_submit_empty_text_cancels() -> None:
    state = ChatRelayState()
    state.on_game_enter(is_target_window=True, foreground_hwnd=100)

    result = state.submit("   ")

    assert result.action == ChatRelayAction.CANCEL
    assert result.target_hwnd == 100
    assert state.pending_target_hwnd is None


def test_cancel_clears_pending_target() -> None:
    state = ChatRelayState()
    state.on_game_enter(is_target_window=True, foreground_hwnd=100)

    result = state.cancel()

    assert result.action == ChatRelayAction.CANCEL
    assert result.target_hwnd == 100
    assert state.pending_target_hwnd is None


def test_restore_pending_target_allows_retry_after_send_failure() -> None:
    state = ChatRelayState()

    state.restore_pending_target(100)
    result = state.submit("你好")

    assert result.action == ChatRelayAction.SEND_TEXT
    assert result.target_hwnd == 100
