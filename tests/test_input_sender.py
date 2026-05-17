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
    def __init__(self) -> None:
        self.calls: list[tuple[str, int | None]] = []

    def activate_window(self, hwnd: int) -> None:
        self.calls.append(("activate", hwnd))

    def send_ctrl_v(self) -> None:
        self.calls.append(("ctrl_v", None))

    def send_enter(self) -> None:
        self.calls.append(("enter", None))

    def send_escape(self) -> None:
        self.calls.append(("escape", None))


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

    sender.send_text(target_hwnd=100, text="你好")

    assert clipboard.values == ["你好", "原剪贴板"]
    assert input_api.calls == [
        ("activate", 100),
        ("ctrl_v", None),
        ("enter", None),
    ]
    assert sleeper.delays == [0.08, 0.05, 0.2]


def test_sender_ignores_empty_text() -> None:
    clipboard = FakeClipboard()
    input_api = FakeInputApi()
    sleeper = FakeSleeper()
    sender = GameTextSender(clipboard=clipboard, input_api=input_api, sleeper=sleeper)

    sender.send_text(target_hwnd=100, text="")

    assert clipboard.values == []
    assert input_api.calls == []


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
