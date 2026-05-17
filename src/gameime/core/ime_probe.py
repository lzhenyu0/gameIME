from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from gameime.win32 import imm32
from gameime.win32.imm32 import CandidateList


class IMM32Api(Protocol):
    def get_ime_context(self, hwnd: int) -> int | None: ...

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
        if not focus_hwnd:
            return IMEProbeResult.empty("focus window unavailable")

        context = self._imm32.get_ime_context(focus_hwnd)
        if context is None:
            return IMEProbeResult.empty("IME context unavailable")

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
            self._imm32.release_ime_context(focus_hwnd, context)
