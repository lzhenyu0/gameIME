from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol

from gameime.win32 import imm32
from gameime.win32.imm32 import CandidateList


class IMM32Api(Protocol):
    def get_ime_context(self, hwnd: int) -> int | None: ...

    def get_default_ime_window(self, hwnd: int) -> int | None: ...

    def release_ime_context(self, hwnd: int, context: int) -> None: ...

    def read_composition_string(self, context: int) -> str: ...

    def read_candidate_list(self, context: int) -> CandidateList: ...


@dataclass(frozen=True)
class IMEProbeResult:
    composition: str
    candidates: tuple[str, ...]
    selected_index: int
    page_start: int
    diagnostics: str | None

    @classmethod
    def empty(cls, diagnostics: str | None = None) -> IMEProbeResult:
        return cls(
            composition="",
            candidates=(),
            selected_index=0,
            page_start=0,
            diagnostics=diagnostics,
        )


class IMEProbe:
    """读取指定窗口的 IMM32 输入法状态。"""

    def __init__(self, imm32_api: IMM32Api = imm32) -> None:
        self._imm32 = imm32_api

    def probe(self, focus_hwnd: int | None) -> IMEProbeResult:
        return self.probe_windows([("focus", focus_hwnd)])

    def probe_windows(self, windows: Iterable[tuple[str, int | None]]) -> IMEProbeResult:
        candidates = list(_iter_probe_windows(windows, self._imm32))
        if not candidates:
            return IMEProbeResult.empty("focus window unavailable")

        attempted: list[tuple[str, int]] = []
        for label, hwnd in candidates:
            attempted.append((label, hwnd))
            context = self._imm32.get_ime_context(hwnd)
            if context is None:
                continue

            try:
                composition = self._imm32.read_composition_string(context)
                try:
                    candidate_list = self._imm32.read_candidate_list(context)
                except ValueError as exc:
                    return IMEProbeResult(
                        composition=composition,
                        candidates=(),
                        selected_index=0,
                        page_start=0,
                        diagnostics=str(exc),
                    )

                return IMEProbeResult(
                    composition=composition,
                    candidates=candidate_list.candidates,
                    selected_index=candidate_list.selection,
                    page_start=candidate_list.page_start,
                    diagnostics=None,
                )
            finally:
                self._imm32.release_ime_context(hwnd, context)

        return IMEProbeResult.empty(_format_missing_context(attempted))


def _iter_probe_windows(
    windows: Iterable[tuple[str, int | None]],
    imm32_api: IMM32Api,
) -> Iterable[tuple[str, int]]:
    seen: set[int] = set()
    for label, hwnd in windows:
        if not hwnd or hwnd in seen:
            continue
        seen.add(hwnd)
        yield label, hwnd

        default_ime_hwnd = imm32_api.get_default_ime_window(hwnd)
        if default_ime_hwnd and default_ime_hwnd not in seen:
            seen.add(default_ime_hwnd)
            yield f"{label}.default_ime", default_ime_hwnd


def _format_missing_context(attempted: list[tuple[str, int]]) -> str:
    attempted_text = ", ".join(f"{label}=0x{hwnd:08x}" for label, hwnd in attempted)
    return f"IME context unavailable: {attempted_text}"
