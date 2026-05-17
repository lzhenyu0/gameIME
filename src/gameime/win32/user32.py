from __future__ import annotations

import ctypes
from ctypes import wintypes

from gameime.win32.constants import (
    GWL_EXSTYLE,
    HWND_TOPMOST,
    INPUT_KEYBOARD,
    KEYEVENTF_KEYUP,
    PROCESS_QUERY_LIMITED_INFORMATION,
    SM_CXVIRTUALSCREEN,
    SM_CYVIRTUALSCREEN,
    SM_XVIRTUALSCREEN,
    SM_YVIRTUALSCREEN,
    SW_RESTORE,
    SWP_NOACTIVATE,
    SWP_NOMOVE,
    SWP_NOSIZE,
    SWP_SHOWWINDOW,
    VK_CONTROL,
    VK_ESCAPE,
    VK_RETURN,
    VK_V,
    WS_EX_LAYERED,
    WS_EX_NOACTIVATE,
    WS_EX_TOOLWINDOW,
    WS_EX_TOPMOST,
    WS_EX_TRANSPARENT,
)


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", wintypes.LONG),
        ("top", wintypes.LONG),
        ("right", wintypes.LONG),
        ("bottom", wintypes.LONG),
    ]


class GUITHREADINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("hwndActive", wintypes.HWND),
        ("hwndFocus", wintypes.HWND),
        ("hwndCapture", wintypes.HWND),
        ("hwndMenuOwner", wintypes.HWND),
        ("hwndMoveSize", wintypes.HWND),
        ("hwndCaret", wintypes.HWND),
        ("rcCaret", RECT),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ctypes.c_size_t),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class InputUnion(ctypes.Union):
    _fields_ = [
        ("mi", MOUSEINPUT),
        ("ki", KEYBDINPUT),
        ("hi", HARDWAREINPUT),
    ]


class INPUT(ctypes.Structure):
    _fields_ = [
        ("type", wintypes.DWORD),
        ("union", InputUnion),
    ]


_user32 = ctypes.WinDLL("user32", use_last_error=True)
_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

_user32.GetForegroundWindow.restype = wintypes.HWND
_user32.IsWindow.argtypes = [wintypes.HWND]
_user32.IsWindow.restype = wintypes.BOOL
_user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
_user32.GetWindowThreadProcessId.restype = wintypes.DWORD
_user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(RECT)]
_user32.GetWindowRect.restype = wintypes.BOOL
_user32.GetGUIThreadInfo.argtypes = [wintypes.DWORD, ctypes.POINTER(GUITHREADINFO)]
_user32.GetGUIThreadInfo.restype = wintypes.BOOL
_user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
_user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
_user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
_user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
_user32.SetWindowPos.argtypes = [
    wintypes.HWND,
    wintypes.HWND,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    ctypes.c_int,
    wintypes.UINT,
]
_user32.SetWindowPos.restype = wintypes.BOOL
_user32.SetForegroundWindow.argtypes = [wintypes.HWND]
_user32.SetForegroundWindow.restype = wintypes.BOOL
_user32.GetSystemMetrics.argtypes = [ctypes.c_int]
_user32.GetSystemMetrics.restype = ctypes.c_int
_user32.BringWindowToTop.argtypes = [wintypes.HWND]
_user32.BringWindowToTop.restype = wintypes.BOOL
_user32.SetFocus.argtypes = [wintypes.HWND]
_user32.SetFocus.restype = wintypes.HWND
_user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
_user32.AttachThreadInput.restype = wintypes.BOOL
_user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
_user32.ShowWindow.restype = wintypes.BOOL
_user32.SendInput.argtypes = [wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
_user32.SendInput.restype = wintypes.UINT
_kernel32.GetCurrentThreadId.restype = wintypes.DWORD

_kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
_kernel32.OpenProcess.restype = wintypes.HANDLE
_kernel32.QueryFullProcessImageNameW.argtypes = [
    wintypes.HANDLE,
    wintypes.DWORD,
    wintypes.LPWSTR,
    ctypes.POINTER(wintypes.DWORD),
]
_kernel32.QueryFullProcessImageNameW.restype = wintypes.BOOL
_kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
_kernel32.CloseHandle.restype = wintypes.BOOL


def get_foreground_window() -> int:
    return int(_user32.GetForegroundWindow() or 0)


def is_window(hwnd: int) -> bool:
    return bool(_user32.IsWindow(wintypes.HWND(hwnd)))


def get_window_thread_process_id(hwnd: int) -> tuple[int, int | None]:
    process_id = wintypes.DWORD(0)
    thread_id = int(_user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(process_id)))
    return thread_id, int(process_id.value) if process_id.value else None


def get_window_rect(hwnd: int) -> RECT | None:
    rect = RECT()
    if not _user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(rect)):
        return None
    return rect


def get_virtual_screen_rect() -> RECT:
    left = _user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
    top = _user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
    width = _user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
    height = _user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)
    return RECT(left=left, top=top, right=left + width, bottom=top + height)


def get_focus_window_for_thread(thread_id: int) -> int | None:
    info = GUITHREADINFO()
    info.cbSize = ctypes.sizeof(GUITHREADINFO)
    if not _user32.GetGUIThreadInfo(wintypes.DWORD(thread_id), ctypes.byref(info)):
        return None
    return int(info.hwndFocus or 0) or None


def get_process_image_path(process_id: int) -> str | None:
    handle = _kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, process_id)
    if not handle:
        return None

    try:
        buffer_size = wintypes.DWORD(32768)
        buffer = ctypes.create_unicode_buffer(buffer_size.value)
        ok = _kernel32.QueryFullProcessImageNameW(handle, 0, buffer, ctypes.byref(buffer_size))
        if not ok:
            return None
        return buffer.value
    finally:
        _kernel32.CloseHandle(handle)


def apply_overlay_window_styles(hwnd: int) -> None:
    current_style = _user32.GetWindowLongPtrW(wintypes.HWND(hwnd), GWL_EXSTYLE)
    overlay_style = (
        int(current_style)
        | WS_EX_LAYERED
        | WS_EX_TRANSPARENT
        | WS_EX_TOPMOST
        | WS_EX_TOOLWINDOW
        | WS_EX_NOACTIVATE
    )
    _user32.SetWindowLongPtrW(wintypes.HWND(hwnd), GWL_EXSTYLE, overlay_style)
    _user32.SetWindowPos(
        wintypes.HWND(hwnd),
        wintypes.HWND(HWND_TOPMOST),
        0,
        0,
        0,
        0,
        SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW,
    )


def activate_window(hwnd: int) -> bool:
    target_hwnd = wintypes.HWND(hwnd)
    current_thread_id = int(_kernel32.GetCurrentThreadId())
    target_thread_id, _ = get_window_thread_process_id(hwnd)
    foreground_hwnd = get_foreground_window()
    foreground_thread_id, _ = (
        get_window_thread_process_id(foreground_hwnd) if foreground_hwnd else (0, None)
    )

    attached_threads: list[int] = []
    for thread_id in {target_thread_id, foreground_thread_id}:
        if thread_id and thread_id != current_thread_id:
            if _user32.AttachThreadInput(current_thread_id, thread_id, True):
                attached_threads.append(thread_id)

    try:
        _user32.ShowWindow(target_hwnd, SW_RESTORE)
        _user32.BringWindowToTop(target_hwnd)
        foreground_ok = bool(_user32.SetForegroundWindow(target_hwnd))
        _user32.SetFocus(target_hwnd)
        return foreground_ok or is_foreground_window(hwnd)
    finally:
        for thread_id in attached_threads:
            _user32.AttachThreadInput(current_thread_id, thread_id, False)


def is_foreground_window(hwnd: int) -> bool:
    return get_foreground_window() == hwnd


def send_ctrl_v() -> bool:
    return _send_key_events(
        [
            (VK_CONTROL, False),
            (VK_V, False),
            (VK_V, True),
            (VK_CONTROL, True),
        ]
    )


def send_enter() -> bool:
    return _send_key_events([(VK_RETURN, False), (VK_RETURN, True)])


def send_escape() -> bool:
    return _send_key_events([(VK_ESCAPE, False), (VK_ESCAPE, True)])


def _send_key_events(events: list[tuple[int, bool]]) -> bool:
    inputs = (INPUT * len(events))()
    for index, (virtual_key, is_key_up) in enumerate(events):
        flags = KEYEVENTF_KEYUP if is_key_up else 0
        inputs[index].type = INPUT_KEYBOARD
        inputs[index].union.ki = KEYBDINPUT(
            wVk=virtual_key,
            wScan=0,
            dwFlags=flags,
            time=0,
            dwExtraInfo=0,
        )

    sent_count = _user32.SendInput(len(inputs), inputs, ctypes.sizeof(INPUT))
    return int(sent_count) == len(inputs)
