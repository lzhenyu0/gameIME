from gameime.core.window_tracker import is_target_process, normalize_process_name


def test_normalize_process_name_keeps_only_file_name() -> None:
    assert normalize_process_name(r"C:\Games\Steam\dota2.exe") == "dota2.exe"


def test_target_process_matching_is_case_insensitive() -> None:
    assert is_target_process("DOTA2.EXE", ("dota2.exe",)) is True


def test_target_process_matching_accepts_full_path() -> None:
    assert is_target_process(
        r"C:\Riot Games\VALORANT-Win64-Shipping.exe",
        ("valorant-win64-shipping.exe",),
    )


def test_empty_process_name_is_not_target() -> None:
    assert is_target_process(None, ("dota2.exe",)) is False
