from gameime.core.overlay_state import OverlayState


def test_state_is_visible_when_composition_exists_for_target() -> None:
    state = OverlayState.from_probe(
        is_target_window=True,
        composition="nihao",
        candidates=[],
        selected_index=0,
        diagnostics=None,
        debug=False,
    )

    assert state.visible is True
    assert state.primary_text == "nihao"


def test_state_is_visible_when_candidates_exist_for_target() -> None:
    state = OverlayState.from_probe(
        is_target_window=True,
        composition="",
        candidates=["你好", "拟好"],
        selected_index=1,
        diagnostics=None,
        debug=False,
    )

    assert state.visible is True
    assert state.candidates == ("你好", "拟好")
    assert state.selected_index == 1


def test_state_hides_for_non_target_window() -> None:
    state = OverlayState.from_probe(
        is_target_window=False,
        composition="nihao",
        candidates=["你好"],
        selected_index=0,
        diagnostics=None,
        debug=True,
    )

    assert state.visible is False


def test_debug_state_shows_diagnostics_for_target_window() -> None:
    state = OverlayState.from_probe(
        is_target_window=True,
        composition="",
        candidates=[],
        selected_index=0,
        diagnostics="IME context unavailable",
        debug=True,
    )

    assert state.visible is True
    assert state.diagnostics == "IME context unavailable"
