from collections.abc import Callable

from gameime.win32.input_sender import AsyncGameTextSender, GameTextSender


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
    def __init__(
        self,
        *,
        activate_result: bool = True,
        foreground_result: bool = True,
        window_result: bool = True,
    ) -> None:
        self.calls: list[tuple[str, int | None]] = []
        self.activate_result = activate_result
        self.foreground_result = foreground_result
        self.window_result = window_result

    def is_window(self, hwnd: int) -> bool:
        self.calls.append(("is_window", hwnd))
        return self.window_result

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


class FakeScheduler:
    def __init__(self) -> None:
        self.jobs: list[tuple[int, Callable[[], None]]] = []

    def schedule(self, delay_ms: int, callback: Callable[[], None]) -> None:
        self.jobs.append((delay_ms, callback))

    def run_next(self) -> int:
        delay_ms, callback = self.jobs.pop(0)
        callback()
        return delay_ms


def test_sender_sets_clipboard_pastes_enters_and_restores() -> None:
    clipboard = FakeClipboard()
    input_api = FakeInputApi()
    sleeper = FakeSleeper()
    sender = GameTextSender(clipboard=clipboard, input_api=input_api, sleeper=sleeper)

    result = sender.send_text(target_hwnd=100, text="你好")

    assert result is True
    assert clipboard.values == ["你好", "原剪贴板"]
    assert input_api.calls == [
        ("is_window", 100),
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
    assert input_api.calls == [("is_window", 100), ("activate", 100)]


def test_sender_aborts_when_game_does_not_become_foreground() -> None:
    clipboard = FakeClipboard()
    input_api = FakeInputApi(foreground_result=False)
    sleeper = FakeSleeper()
    sender = GameTextSender(clipboard=clipboard, input_api=input_api, sleeper=sleeper)

    result = sender.send_text(target_hwnd=100, text="你好")

    assert result is False
    assert clipboard.values == ["你好", "原剪贴板"]
    assert input_api.calls == [
        ("is_window", 100),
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
        ("is_window", 100),
        ("activate", 100),
        ("escape", None),
    ]
    assert clipboard.values == []


def test_async_sender_schedules_paste_enter_and_clipboard_restore() -> None:
    clipboard = FakeClipboard()
    input_api = FakeInputApi()
    scheduler = FakeScheduler()
    results: list[bool] = []
    sender = AsyncGameTextSender(
        clipboard=clipboard,
        input_api=input_api,
        schedule=scheduler.schedule,
    )

    accepted = sender.send_text(target_hwnd=100, text="你好", finished=results.append)

    assert accepted is True
    assert clipboard.values == ["你好"]
    assert input_api.calls == [("is_window", 100), ("activate", 100)]
    assert results == []

    assert scheduler.run_next() == 150
    assert input_api.calls == [
        ("is_window", 100),
        ("activate", 100),
        ("foreground", 100),
        ("ctrl_v", None),
    ]
    assert results == []

    assert scheduler.run_next() == 80
    assert input_api.calls == [
        ("is_window", 100),
        ("activate", 100),
        ("foreground", 100),
        ("ctrl_v", None),
        ("enter", None),
    ]
    assert results == []

    assert scheduler.run_next() == 600
    assert clipboard.values == ["你好", "原剪贴板"]
    assert results == [True]


def test_async_sender_restores_clipboard_when_game_does_not_become_foreground() -> None:
    clipboard = FakeClipboard()
    input_api = FakeInputApi(foreground_result=False)
    scheduler = FakeScheduler()
    results: list[bool] = []
    sender = AsyncGameTextSender(
        clipboard=clipboard,
        input_api=input_api,
        schedule=scheduler.schedule,
    )

    accepted = sender.send_text(target_hwnd=100, text="你好", finished=results.append)

    assert accepted is True
    assert scheduler.run_next() == 150
    assert clipboard.values == ["你好", "原剪贴板"]
    assert input_api.calls == [
        ("is_window", 100),
        ("activate", 100),
        ("foreground", 100),
    ]
    assert results == [False]


def test_async_sender_rejects_second_send_while_busy() -> None:
    clipboard = FakeClipboard()
    input_api = FakeInputApi()
    scheduler = FakeScheduler()
    sender = AsyncGameTextSender(
        clipboard=clipboard,
        input_api=input_api,
        schedule=scheduler.schedule,
    )

    first = sender.send_text(target_hwnd=100, text="你好", finished=lambda _: None)
    second = sender.send_text(target_hwnd=100, text="再见", finished=lambda _: None)

    assert first is True
    assert second is False
    assert clipboard.values == ["你好"]


def test_async_sender_ignores_stale_callbacks_from_previous_generation() -> None:
    clipboard = FakeClipboard()
    input_api = FakeInputApi()
    scheduler = FakeScheduler()
    results: list[bool] = []
    sender = AsyncGameTextSender(
        clipboard=clipboard,
        input_api=input_api,
        schedule=scheduler.schedule,
    )

    sender.send_text(target_hwnd=100, text="第一条", finished=results.append)
    scheduler.run_next()
    _, stale_enter_callback = scheduler.jobs.pop(0)
    sender._finish(False)
    input_api.calls.clear()
    results.clear()

    sender.send_text(target_hwnd=200, text="第二条", finished=results.append)
    stale_enter_callback()

    assert input_api.calls == [("is_window", 200), ("activate", 200)]
    assert results == []


def test_async_sender_does_not_overwrite_user_clipboard_change() -> None:
    clipboard = FakeClipboard()
    input_api = FakeInputApi()
    scheduler = FakeScheduler()
    results: list[bool] = []
    sender = AsyncGameTextSender(
        clipboard=clipboard,
        input_api=input_api,
        schedule=scheduler.schedule,
    )

    sender.send_text(target_hwnd=100, text="你好", finished=results.append)
    scheduler.run_next()
    scheduler.run_next()
    clipboard.value = "用户新复制"
    scheduler.run_next()

    assert clipboard.value == "用户新复制"
    assert clipboard.values == ["你好"]
    assert results == [True]


def test_async_sender_rejects_invalid_target_window() -> None:
    clipboard = FakeClipboard()
    input_api = FakeInputApi(window_result=False)
    scheduler = FakeScheduler()
    results: list[bool] = []
    sender = AsyncGameTextSender(
        clipboard=clipboard,
        input_api=input_api,
        schedule=scheduler.schedule,
    )

    accepted = sender.send_text(target_hwnd=100, text="你好", finished=results.append)

    assert accepted is False
    assert input_api.calls == [("is_window", 100)]
    assert clipboard.values == []
    assert scheduler.jobs == []
    assert results == []


def test_cancel_chat_ignores_invalid_target_window() -> None:
    clipboard = FakeClipboard()
    input_api = FakeInputApi(window_result=False)
    sleeper = FakeSleeper()
    sender = GameTextSender(clipboard=clipboard, input_api=input_api, sleeper=sleeper)

    sender.cancel_chat(target_hwnd=100)

    assert input_api.calls == [("is_window", 100)]
    assert sleeper.delays == []
