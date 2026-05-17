from __future__ import annotations

import logging
import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from gameime.config import AppConfig
from gameime.core.chat_relay import ChatRelayAction, ChatRelayState
from gameime.core.single_instance import SingleInstanceGuard
from gameime.core.window_tracker import WindowTracker
from gameime.logging_setup import setup_logging
from gameime.ui.clipboard import QtTextClipboard
from gameime.ui.input_window import GameChatInputWindow
from gameime.win32.input_sender import GameTextSender
from gameime.win32.keyboard_hook import GlobalEnterListener

logger = logging.getLogger(__name__)


class GameIMEApp:
    """连接窗口追踪、Enter 监听、输入盒和游戏发送器。"""

    def __init__(self, config: AppConfig) -> None:
        self._config = config
        self._tracker = WindowTracker(config)
        self._relay = ChatRelayState()
        self._input_window = GameChatInputWindow()
        self._sender = GameTextSender(clipboard=QtTextClipboard(QApplication.clipboard()))
        self._enter_listener = GlobalEnterListener()
        self._enter_listener.enter_pressed.connect(self._on_global_enter)
        self._input_window.submitted.connect(self._on_input_submitted)
        self._input_window.canceled.connect(self._on_input_canceled)

    def start(self) -> None:
        self._enter_listener.start()
        logger.info(
            "游戏中文输入中转器已启动，目标进程=%s",
            ",".join(self._config.target_processes),
        )

    def stop(self) -> None:
        self._enter_listener.stop()

    def _on_global_enter(self) -> None:
        if self._input_window.isVisible():
            return

        snapshot = self._tracker.capture()
        result = self._relay.on_game_enter(
            is_target_window=self._tracker.is_target(snapshot),
            foreground_hwnd=snapshot.hwnd if snapshot else None,
        )
        if result.action != ChatRelayAction.OPEN_INPUT:
            return

        assert snapshot is not None
        logger.debug("检测到目标游戏 Enter，准备打开输入盒 hwnd=%s", snapshot.hwnd)
        QTimer.singleShot(
            self._config.input_open_delay_ms,
            lambda: self._input_window.open_for_target(snapshot.rect),
        )

    def _on_input_submitted(self, text: str) -> None:
        result = self._relay.submit(text)
        if result.action == ChatRelayAction.SEND_TEXT and result.target_hwnd:
            self._input_window.hide_preserving_text()
            logger.debug(
                "提交中文到游戏 hwnd=%s text_length=%s",
                result.target_hwnd,
                len(result.text),
            )
            if self._sender.send_text(target_hwnd=result.target_hwnd, text=result.text):
                self._input_window.close_input()
                return

            logger.warning("提交到游戏失败，恢复输入盒 hwnd=%s", result.target_hwnd)
            self._relay.restore_pending_target(result.target_hwnd)
            self._input_window.restore_input_focus()
        elif result.target_hwnd:
            self._input_window.close_input()
            logger.debug("输入为空，取消游戏聊天 hwnd=%s", result.target_hwnd)
            self._sender.cancel_chat(target_hwnd=result.target_hwnd)
        else:
            self._input_window.close_input()

    def _on_input_canceled(self) -> None:
        result = self._relay.cancel()
        self._input_window.close_input()
        if result.target_hwnd:
            logger.debug("取消游戏聊天 hwnd=%s", result.target_hwnd)
            self._sender.cancel_chat(target_hwnd=result.target_hwnd)


def main() -> int:
    config = AppConfig()
    setup_logging(config.log_file, config.debug)
    with SingleInstanceGuard("Local\\GameIMEOverlay") as guard:
        if not guard.acquired:
            logger.info("已有游戏输入法悬浮窗实例正在运行，本次启动退出")
            return 0

        qt_app = QApplication(sys.argv)
        gameime_app = GameIMEApp(config)
        qt_app.aboutToQuit.connect(gameime_app.stop)
        gameime_app.start()
        return qt_app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
