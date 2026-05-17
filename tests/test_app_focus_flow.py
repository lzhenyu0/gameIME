from gameime.app import GameIMEApp
from gameime.config import AppConfig
from gameime.core.chat_relay import ChatRelayState
from gameime.core.window_tracker import WindowRect, WindowSnapshot


class FakeScheduler:
    def __init__(self) -> None:
        self.jobs: list[tuple[int, object]] = []

    def schedule(self, delay_ms: int, callback) -> None:  # noqa: ANN001
        self.jobs.append((delay_ms, callback))

    def run_next(self) -> int:
        delay_ms, callback = self.jobs.pop(0)
        callback()
        return delay_ms


class FakeTracker:
    def __init__(self, snapshots: list[WindowSnapshot | None]) -> None:
        self.snapshots = snapshots

    def capture(self) -> WindowSnapshot | None:
        return self.snapshots.pop(0)

    def is_target(self, snapshot: WindowSnapshot | None) -> bool:
        return snapshot is not None and snapshot.process_name == "dota2.exe"


class FakeInputWindow:
    def __init__(self) -> None:
        self.opened_rects: list[WindowRect | None] = []
        self.visible = False

    def isVisible(self) -> bool:  # noqa: N802
        return self.visible

    def open_for_target(self, rect: WindowRect | None) -> None:
        self.opened_rects.append(rect)
        self.visible = True


def _snapshot(hwnd: int, process_name: str = "dota2.exe") -> WindowSnapshot:
    return WindowSnapshot(
        hwnd=hwnd,
        focus_hwnd=hwnd,
        process_id=1,
        process_name=process_name,
        rect=WindowRect(left=10, top=20, right=810, bottom=620),
    )


def _app(*, tracker: FakeTracker, input_window: FakeInputWindow, scheduler: FakeScheduler):
    app = GameIMEApp.__new__(GameIMEApp)
    app._config = AppConfig(input_open_delay_ms=120)
    app._tracker = tracker
    app._relay = ChatRelayState()
    app._input_window = input_window
    app._schedule = scheduler.schedule
    return app


def test_delayed_open_is_ignored_when_foreground_changes_before_timer() -> None:
    scheduler = FakeScheduler()
    input_window = FakeInputWindow()
    app = _app(
        tracker=FakeTracker([_snapshot(100), _snapshot(200, "notepad.exe")]),
        input_window=input_window,
        scheduler=scheduler,
    )

    app._on_global_enter()

    assert scheduler.run_next() == 120
    assert input_window.opened_rects == []


def test_delayed_open_is_ignored_when_foreground_hwnd_changes_before_timer() -> None:
    scheduler = FakeScheduler()
    input_window = FakeInputWindow()
    app = _app(
        tracker=FakeTracker([_snapshot(100), _snapshot(200)]),
        input_window=input_window,
        scheduler=scheduler,
    )

    app._on_global_enter()

    assert scheduler.run_next() == 120
    assert input_window.opened_rects == []
