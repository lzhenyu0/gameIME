from pathlib import Path

from PySide6.QtWidgets import QApplication

from gameime.ui.tray import TRAY_TOOLTIP, GameIMETray, create_tray_icon


def _qt_app() -> QApplication:
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


def test_tray_icon_is_available() -> None:
    _qt_app()

    icon = create_tray_icon()

    assert not icon.isNull()


def test_tray_menu_exposes_status_log_and_exit_actions() -> None:
    _qt_app()
    tray = GameIMETray(log_file=Path("gameime.log"), quit_callback=lambda: None)

    actions = tray.menu_actions()

    assert tray.tooltip == TRAY_TOOLTIP
    assert actions[0].text() == "运行中"
    assert actions[0].isEnabled() is False
    assert actions[1].text() == "打开日志"
    assert actions[-1].text() == "退出"


def test_open_log_action_uses_configured_log_path() -> None:
    _qt_app()
    opened_paths: list[Path] = []
    tray = GameIMETray(
        log_file=Path("gameime.log"),
        quit_callback=lambda: None,
        open_path=opened_paths.append,
    )

    tray.open_log()

    assert opened_paths == [Path("gameime.log")]


def test_exit_action_invokes_quit_callback() -> None:
    _qt_app()
    exits: list[bool] = []
    tray = GameIMETray(log_file=Path("gameime.log"), quit_callback=lambda: exits.append(True))

    tray.exit()

    assert exits == [True]
