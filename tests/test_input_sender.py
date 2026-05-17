from gameime.win32.input_sender import GameTextSender


class FakeClipboard:
    def __init__(self) -> None:
        self.value = "原剪贴板"
        self.values: list[str] = []

    def text(self) -> str:
        return self.value

    def set_text(self, text: str) -> None:
        self.value = text
        self.values.append(text)


class FakeInputApi:
    def __init__(self, *, activate_result: bool = True, foreground_result: bool = True) -> None:
        self.calls: list[tuple[str, int | None]] = []
        self.activate_result = activate_result
        self.foreground_result = foreground_result

    def activate_window(self, hwnd: int) -> bool:
        self.calls.append(("activate", hwnd))
        return self.activate_result

    def is_foreground_window(self, hwnd: int) -> bool:
        self.calls.append(("foreground", hwnd))
        return self.foreground_result

    def send_ctrl_v(self) -> bool:
        self.calls.append(("ctrl_v", None))
        return True

    def send_enter(self) -> bool:
        self.calls.append(("enter", None))
        return True

    def send_escape(self) -> bool:
        self.calls.append(("escape", None))
        return True


class FakeSleeper:
    def __init__(self) -> None:
        self.delays: list[float] = []

    def sleep(self, seconds: float) -> None:
        self.delays.append(seconds)


def test_sender_sets_clipboard_pastes_enters_and_restores() -> None:
    clipboard = FakeClipboard()
    input_api = FakeInputApi()
    sleeper = FakeSleeper()
    sender = GameTextSender(clipboard=clipboard, input_api=input_api, sleeper=sleeper)

    result = sender.send_text(target_hwnd=100, text="你好")

    assert result is True
    assert clipboard.values == ["你好", "原剪贴板"]
    assert input_api.calls == [
        ("activate", 100),
        ("foreground", 100),
        ("ctrl_v", None),
        ("enter", None),
    ]
    assert sleeper.delays == [0.15, 0.08, 0.6]


def test_sender_ignores_empty_text() -> None:
    clipboard = FakeClipboard()
    input_api = FakeInputApi()
    sleeper = FakeSleeper()
    sender = GameTextSender(clipboard=clipboard, input_api=input_api, sleeper=sleeper)

    result = sender.send_text(target_hwnd=100, text="")

    assert result is False
    assert clipboard.values == []
    assert input_api.calls == []


def test_sender_aborts_when_game_window_cannot_be_activated() -> None:
    clipboard = FakeClipboard()
    input_api = FakeInputApi(activate_result=False)
    sleeper = FakeSleeper()
    sender = GameTextSender(clipboard=clipboard, input_api=input_api, sleeper=sleeper)

    result = sender.send_text(target_hwnd=100, text="你好")

    assert result is False
    assert clipboard.values == ["你好", "原剪贴板"]
    assert input_api.calls == [("activate", 100)]


def test_sender_aborts_when_game_does_not_become_foreground() -> None:
    clipboard = FakeClipboard()
    input_api = FakeInputApi(foreground_result=False)
    sleeper = FakeSleeper()
    sender = GameTextSender(clipboard=clipboard, input_api=input_api, sleeper=sleeper)

    result = sender.send_text(target_hwnd=100, text="你好")

    assert result is False
    assert clipboard.values == ["你好", "原剪贴板"]
    assert input_api.calls == [
        ("activate", 100),
        ("foreground", 100),
    ]


def test_sender_can_cancel_game_chat() -> None:
    clipboard = FakeClipboard()
    input_api = FakeInputApi()
    sleeper = FakeSleeper()
    sender = GameTextSender(clipboard=clipboard, input_api=input_api, sleeper=sleeper)

    sender.cancel_chat(target_hwnd=100)

    assert input_api.calls == [
        ("activate", 100),
        ("escape", None),
    ]
    assert clipboard.values == []
