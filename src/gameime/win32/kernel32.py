from __future__ import annotations

import ctypes
from ctypes import wintypes

_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

_kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
_kernel32.CreateMutexW.restype = wintypes.HANDLE
_kernel32.ReleaseMutex.argtypes = [wintypes.HANDLE]
_kernel32.ReleaseMutex.restype = wintypes.BOOL
_kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
_kernel32.CloseHandle.restype = wintypes.BOOL


def create_mutex(name: str) -> int | None:
    handle = _kernel32.CreateMutexW(None, True, name)
    return int(handle or 0) or None


def get_last_error() -> int:
    return ctypes.get_last_error()


def release_mutex(handle: int) -> None:
    _kernel32.ReleaseMutex(wintypes.HANDLE(handle))


def close_handle(handle: int) -> None:
    _kernel32.CloseHandle(wintypes.HANDLE(handle))
