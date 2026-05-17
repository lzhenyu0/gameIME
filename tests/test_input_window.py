from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication

from gameime.ui.input_window import GameChatInputWindow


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
