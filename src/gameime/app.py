from __future__ import annotations

import logging
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from gameime.config import AppConfig
from gameime.core.ime_probe import IMEProbe
from gameime.core.overlay_state import OverlayState
from gameime.core.single_instance import SingleInstanceGuard
from gameime.core.window_tracker import WindowSnapshot, WindowTracker
from gameime.logging_setup import setup_logging
from gameime.ui.overlay_window import OverlayWindow

logger = logging.getLogger(__name__)


class GameIMEApp:
    """连接窗口追踪、输入法探测和悬浮窗渲染。"""

    def __init__(self, config: AppConfig) -> None:
        self._config = config
        self._tracker = WindowTracker(config)
        self._probe = IMEProbe()
        self._window = OverlayWindow()
        self._last_diagnostics: str | None = None
        self._timer = QTimer()
        self._timer.setInterval(config.refresh_interval_ms)
        self._timer.timeout.connect(self.refresh)

    def start(self) -> None:
        self._window.initialize_native_styles()
        self._timer.start()
        logger.info("游戏输入法悬浮窗已启动，目标进程=%s", ",".join(self._config.target_processes))

    def refresh(self) -> None:
        snapshot = self._tracker.capture()
        is_target = self._tracker.is_target(snapshot)
        if not is_target:
            logger.debug("前台窗口不是目标游戏，隐藏悬浮窗")
            self._window.show_state(OverlayState.hidden(), None)
            return

        assert snapshot is not None
        state = self._read_overlay_state(snapshot)
        self._window.show_state(state, snapshot.rect)

    def _read_overlay_state(self, snapshot: WindowSnapshot) -> OverlayState:
        probe_result = self._probe.probe_windows(
            [
                ("focus", snapshot.focus_hwnd),
                ("foreground", snapshot.hwnd),
            ]
        )
        if probe_result.diagnostics and probe_result.diagnostics != self._last_diagnostics:
            logger.debug("输入法探测诊断：%s", probe_result.diagnostics)
        self._last_diagnostics = probe_result.diagnostics

        return OverlayState.from_probe(
            is_target_window=True,
            composition=probe_result.composition,
            candidates=probe_result.candidates[: self._config.max_candidates],
            selected_index=probe_result.selected_index,
            diagnostics=probe_result.diagnostics,
            debug=self._config.debug,
        )


def main() -> int:
    config = AppConfig()
    setup_logging(config.log_file, config.debug)
    with SingleInstanceGuard("Local\\GameIMEOverlay") as guard:
        if not guard.acquired:
            logger.info("已有游戏输入法悬浮窗实例正在运行，本次启动退出")
            return 0

        qt_app = QApplication(sys.argv)
        gameime_app = GameIMEApp(config)
        gameime_app.start()
        return qt_app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
