from __future__ import annotations

import ctypes
import struct
from ctypes import wintypes
from dataclasses import dataclass

from gameime.win32.constants import GCS_COMPSTR


@dataclass(frozen=True)
class CandidateList:
    candidates: tuple[str, ...]
    selection: int
    page_start: int
    page_size: int


_imm32 = ctypes.WinDLL("imm32", use_last_error=True)

_imm32.ImmGetContext.argtypes = [wintypes.HWND]
_imm32.ImmGetContext.restype = wintypes.HANDLE
_imm32.ImmGetDefaultIMEWnd.argtypes = [wintypes.HWND]
_imm32.ImmGetDefaultIMEWnd.restype = wintypes.HWND
_imm32.ImmReleaseContext.argtypes = [wintypes.HWND, wintypes.HANDLE]
_imm32.ImmReleaseContext.restype = wintypes.BOOL
_imm32.ImmGetCompositionStringW.argtypes = [
    wintypes.HANDLE,
    wintypes.DWORD,
    wintypes.LPVOID,
    wintypes.DWORD,
]
_imm32.ImmGetCompositionStringW.restype = wintypes.LONG
_imm32.ImmGetCandidateListW.argtypes = [
    wintypes.HANDLE,
    wintypes.DWORD,
    wintypes.LPVOID,
    wintypes.DWORD,
]
_imm32.ImmGetCandidateListW.restype = wintypes.DWORD


def parse_candidate_list(raw: bytes) -> CandidateList:
    if len(raw) < 24:
        raise ValueError("候选词列表头部不完整")

    size, _style, count, selection, page_start, page_size = struct.unpack_from("<6I", raw, 0)
    if size > len(raw):
        raise ValueError("候选词列表长度不完整")

    offsets_end = 24 + count * 4
    if len(raw) < offsets_end:
        raise ValueError("候选词偏移表不完整")

    offsets = struct.unpack_from(f"<{count}I", raw, 24) if count else ()
    candidates = tuple(_read_utf16_z(raw, offset) for offset in offsets)

    return CandidateList(
        candidates=candidates,
        selection=selection,
        page_start=page_start,
        page_size=page_size,
    )


def get_ime_context(hwnd: int) -> int | None:
    context = _imm32.ImmGetContext(wintypes.HWND(hwnd))
    return int(context or 0) or None


def get_default_ime_window(hwnd: int) -> int | None:
    default_ime_hwnd = _imm32.ImmGetDefaultIMEWnd(wintypes.HWND(hwnd))
    return int(default_ime_hwnd or 0) or None


def release_ime_context(hwnd: int, context: int) -> None:
    _imm32.ImmReleaseContext(wintypes.HWND(hwnd), wintypes.HANDLE(context))


def read_composition_string(context: int) -> str:
    byte_count = _imm32.ImmGetCompositionStringW(
        wintypes.HANDLE(context),
        GCS_COMPSTR,
        None,
        0,
    )
    if byte_count <= 0:
        return ""

    buffer = ctypes.create_string_buffer(byte_count + 2)
    read_count = _imm32.ImmGetCompositionStringW(
        wintypes.HANDLE(context),
        GCS_COMPSTR,
        buffer,
        byte_count,
    )
    if read_count <= 0:
        return ""
    return bytes(buffer.raw[:read_count]).decode("utf-16-le", errors="replace")


def read_candidate_list(context: int) -> CandidateList:
    byte_count = _imm32.ImmGetCandidateListW(wintypes.HANDLE(context), 0, None, 0)
    if byte_count == 0:
        return CandidateList(candidates=(), selection=0, page_start=0, page_size=0)

    buffer = ctypes.create_string_buffer(byte_count)
    read_count = _imm32.ImmGetCandidateListW(
        wintypes.HANDLE(context),
        0,
        buffer,
        byte_count,
    )
    if read_count == 0:
        return CandidateList(candidates=(), selection=0, page_start=0, page_size=0)
    return parse_candidate_list(bytes(buffer.raw[:read_count]))


def _read_utf16_z(raw: bytes, offset: int) -> str:
    if offset >= len(raw) or offset < 0:
        raise ValueError("候选词字符串偏移越界")

    end = offset
    while end + 1 < len(raw):
        if raw[end : end + 2] == b"\x00\x00":
            break
        end += 2

    return raw[offset:end].decode("utf-16-le", errors="replace")
