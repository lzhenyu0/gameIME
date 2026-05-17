import ctypes

from gameime.win32 import user32
from gameime.win32.user32 import INPUT


def test_input_struct_size_matches_windows_layout() -> None:
    pointer_size = ctypes.sizeof(ctypes.c_void_p)
    expected_size = 40 if pointer_size == 8 else 28

    assert ctypes.sizeof(INPUT) == expected_size


def test_user32_exposes_window_validity_check() -> None:
    assert callable(user32.is_window)
