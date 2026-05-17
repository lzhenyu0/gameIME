from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication

from gameime.core.window_tracker import WindowRect
from gameime.ui.input_window import (
    CHAT_INPUT_HEIGHT,
    CHAT_INPUT_WIDTH,
    GameChatInputWindow,
    _anchor_point,
)


class FakeFocusScheduler:
    def __init__(self) -> None:
        self.jobs: list[tuple[int, object]] = []

    def schedule(self, delay_ms: int, callback) -> None:  # noqa: ANN001
        self.jobs.append((delay_ms, callback))

    def run_next(self) -> int:
        delay_ms, callback = self.jobs.pop(0)
        callback()
        return delay_ms


def _qt_app() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_input_window_emits_focus_lost_when_deactivated() -> None:
    _qt_app()
    window = GameChatInputWindow()
    emitted: list[bool] = []
    window.focus_lost.connect(lambda: emitted.append(True))

    try:
        window.open_for_target(None)
        QApplication.sendEvent(window, QEvent(QEvent.Type.WindowDeactivate))

        assert emitted == [True]
    finally:
        window.close()


def test_programmatic_hide_does_not_emit_focus_lost() -> None:
    _qt_app()
    window = GameChatInputWindow()
    emitted: list[bool] = []
    window.focus_lost.connect(lambda: emitted.append(True))

    try:
        window.open_for_target(None)
        window.hide_preserving_text()
        QApplication.sendEvent(window, QEvent(QEvent.Type.WindowDeactivate))

        assert emitted == []
    finally:
        window.close()


def test_input_window_emits_focus_restored_after_deactivate_and_activate() -> None:
    _qt_app()
    window = GameChatInputWindow()
    emitted: list[bool] = []
    window.focus_restored.connect(lambda: emitted.append(True))

    try:
        window.open_for_target(None)
        QApplication.sendEvent(window, QEvent(QEvent.Type.WindowDeactivate))
        QApplication.sendEvent(window, QEvent(QEvent.Type.WindowActivate))

        assert emitted == [True]
    finally:
        window.close()


def test_open_for_target_uses_native_activation_for_first_focus_request() -> None:
    _qt_app()
    activated_hwnds: list[int] = []
    window = GameChatInputWindow(
        window_activator=lambda hwnd: activated_hwnds.append(hwnd) or True,
        focus_retry_delays_ms=(),
    )

    try:
        window.open_for_target(None)

        assert activated_hwnds == [int(window.winId())]
    finally:
        window.close()


def test_stale_focus_retry_is_ignored_after_input_closes() -> None:
    _qt_app()
    scheduler = FakeFocusScheduler()
    activated_hwnds: list[int] = []
    window = GameChatInputWindow(
        window_activator=lambda hwnd: activated_hwnds.append(hwnd) or True,
        focus_retry_delays_ms=(80,),
        schedule=scheduler.schedule,
    )

    try:
        window.open_for_target(None)
        window.close_input()

        assert scheduler.run_next() == 80
        assert activated_hwnds == [int(window.winId())]
    finally:
        window.close()


def test_anchor_point_places_input_near_center_and_bottom_fifth() -> None:
    rect = WindowRect(left=0, top=0, right=1920, bottom=1080)

    point = _anchor_point(rect, qt_desktop_rect=rect, win32_desktop_rect=rect)

    assert point.x() == (1920 - CHAT_INPUT_WIDTH) // 2
    assert point.y() == int(1080 * 0.8) - CHAT_INPUT_HEIGHT // 2


def test_anchor_point_clamps_inside_target_window() -> None:
    rect = WindowRect(left=100, top=100, right=700, bottom=260)
    desktop_rect = WindowRect(left=0, top=0, right=1920, bottom=1080)

    point = _anchor_point(
        rect,
        qt_desktop_rect=desktop_rect,
        win32_desktop_rect=desktop_rect,
    )

    assert point.x() >= rect.left + 16
    assert point.y() >= rect.top + 16
    assert point.x() + CHAT_INPUT_WIDTH <= rect.right - 16
    assert point.y() + CHAT_INPUT_HEIGHT <= rect.bottom - 16


def test_anchor_point_converts_win32_physical_rect_to_qt_logical_rect() -> None:
    target_rect = WindowRect(left=0, top=0, right=2560, bottom=1440)
    win32_desktop_rect = WindowRect(left=0, top=0, right=2560, bottom=1440)
    qt_desktop_rect = WindowRect(left=0, top=0, right=2048, bottom=1152)

    point = _anchor_point(
        target_rect,
        qt_desktop_rect=qt_desktop_rect,
        win32_desktop_rect=win32_desktop_rect,
    )

    assert point.x() == (2048 - CHAT_INPUT_WIDTH) // 2
    assert point.y() == int(1152 * 0.8) - CHAT_INPUT_HEIGHT // 2
