from __future__ import annotations

from dataclasses import dataclass
from pathlib import PureWindowsPath

from gameime.config import AppConfig
from gameime.win32 import user32


@dataclass(frozen=True)
class WindowRect:
    left: int
    top: int
    right: int
    bottom: int

    @property
    def width(self) -> int:
        return max(0, self.right - self.left)

    @property
    def height(self) -> int:
        return max(0, self.bottom - self.top)


@dataclass(frozen=True)
class WindowSnapshot:
    hwnd: int
    focus_hwnd: int | None
    process_id: int | None
    process_name: str | None
    rect: WindowRect | None


def normalize_process_name(process_name: str | None) -> str | None:
    if not process_name:
        return None
    return PureWindowsPath(process_name).name.casefold()


def is_target_process(process_name: str | None, target_processes: tuple[str, ...]) -> bool:
    normalized_name = normalize_process_name(process_name)
    if normalized_name is None:
        return False

    normalized_targets = {normalize_process_name(target) for target in target_processes}
    return normalized_name in normalized_targets


class WindowTracker:
    """读取当前前台窗口快照。"""

    def __init__(self, config: AppConfig) -> None:
        self._config = config

    def capture(self) -> WindowSnapshot | None:
        hwnd = user32.get_foreground_window()
        if not hwnd:
            return None

        thread_id, process_id = user32.get_window_thread_process_id(hwnd)
        focus_hwnd = user32.get_focus_window_for_thread(thread_id) if thread_id else None
        rect = _convert_rect(user32.get_window_rect(hwnd))
        process_name = user32.get_process_image_path(process_id) if process_id else None

        return WindowSnapshot(
            hwnd=hwnd,
            focus_hwnd=focus_hwnd,
            process_id=process_id,
            process_name=normalize_process_name(process_name),
            rect=rect,
        )

    def is_target(self, snapshot: WindowSnapshot | None) -> bool:
        if snapshot is None:
            return False
        return is_target_process(snapshot.process_name, self._config.target_processes)


def _convert_rect(rect: user32.RECT | None) -> WindowRect | None:
    if rect is None:
        return None
    return WindowRect(
        left=int(rect.left),
        top=int(rect.top),
        right=int(rect.right),
        bottom=int(rect.bottom),
    )
