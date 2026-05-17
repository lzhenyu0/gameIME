from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class OverlayState:
    """悬浮窗渲染所需的归一化状态。"""

    visible: bool
    composition: str
    candidates: tuple[str, ...]
    selected_index: int
    diagnostics: str | None = None

    @property
    def primary_text(self) -> str:
        return self.composition

    @classmethod
    def hidden(cls) -> OverlayState:
        return cls(
            visible=False,
            composition="",
            candidates=(),
            selected_index=0,
            diagnostics=None,
        )

    @classmethod
    def from_probe(
        cls,
        *,
        is_target_window: bool,
        composition: str,
        candidates: list[str] | tuple[str, ...],
        selected_index: int,
        diagnostics: str | None,
        debug: bool,
    ) -> OverlayState:
        if not is_target_window:
            return cls.hidden()

        normalized_candidates = tuple(candidate for candidate in candidates if candidate)
        has_text = bool(composition or normalized_candidates)
        has_debug_info = debug and bool(diagnostics)
        visible = has_text or has_debug_info

        if not normalized_candidates:
            normalized_index = 0
        else:
            normalized_index = max(0, min(selected_index, len(normalized_candidates) - 1))

        return cls(
            visible=visible,
            composition=composition,
            candidates=normalized_candidates,
            selected_index=normalized_index,
            diagnostics=diagnostics if debug else None,
        )
