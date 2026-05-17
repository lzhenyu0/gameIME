from __future__ import annotations

import ctypes
import logging
from ctypes import wintypes
from typing import ClassVar

from PySide6.QtCore import QObject, Signal

from gameime.win32.constants import (
    LLKHF_INJECTED,
    LLKHF_LOWER_IL_INJECTED,
    VK_RETURN,
    WH_KEYBOARD_LL,
    WM_KEYDOWN,
    WM_SYSKEYDOWN,
)

logger = logging.getLogger(__name__)


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_: ClassVar = [
        ("vkCode", wintypes.DWORD),
        ("scanCode", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong)),
    ]


LowLevelKeyboardProc = ctypes.WINFUNCTYPE(
    ctypes.c_long,
    ctypes.c_int,
    wintypes.WPARAM,
    wintypes.LPARAM,
)

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

_user32.SetWindowsHookExW.argtypes = [
    ctypes.c_int,
    LowLevelKeyboardProc,
    wintypes.HINSTANCE,
    wintypes.DWORD,
]
_user32.SetWindowsHookExW.restype = wintypes.HHOOK
_user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
_user32.CallNextHookEx.restype = ctypes.c_long
_user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
_user32.UnhookWindowsHookEx.restype = wintypes.BOOL
_kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
_kernel32.GetModuleHandleW.restype = wintypes.HMODULE


def is_enter_keydown(*, message: int, vk_code: int, flags: int = 0) -> bool:
    if flags & (LLKHF_INJECTED | LLKHF_LOWER_IL_INJECTED):
        return False
    return message in {WM_KEYDOWN, WM_SYSKEYDOWN} and vk_code == VK_RETURN


class GlobalEnterListener(QObject):
    """只观察全局 Enter，不阻止按键继续传给游戏。"""

    enter_pressed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._hook: int | None = None
        self._callback = LowLevelKeyboardProc(self._handle_keyboard_event)

    def start(self) -> None:
        if self._hook is not None:
            return
        module_handle = _kernel32.GetModuleHandleW(None)
        hook = _user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._callback, module_handle, 0)
        if not hook:
            error_code = ctypes.get_last_error()
            logger.error("安装全局 Enter 监听失败，错误码=%s", error_code)
            return
        self._hook = int(hook)
        logger.info("已安装全局 Enter 监听")

    def stop(self) -> None:
        if self._hook is None:
            return
        _user32.UnhookWindowsHookEx(wintypes.HHOOK(self._hook))
        self._hook = None
        logger.info("已卸载全局 Enter 监听")

    def _handle_keyboard_event(self, code: int, w_param: int, l_param: int) -> int:
        if code >= 0:
            keyboard = ctypes.cast(l_param, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
            if is_enter_keydown(
                message=int(w_param),
                vk_code=int(keyboard.vkCode),
                flags=int(keyboard.flags),
            ):
                self.enter_pressed.emit()
        return _user32.CallNextHookEx(wintypes.HHOOK(self._hook or 0), code, w_param, l_param)
