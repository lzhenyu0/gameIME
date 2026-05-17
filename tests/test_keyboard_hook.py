from gameime.win32.keyboard_hook import is_enter_keydown


def test_enter_keydown_is_detected() -> None:
    assert is_enter_keydown(message=0x0100, vk_code=0x0D) is True


def test_enter_system_keydown_is_detected() -> None:
    assert is_enter_keydown(message=0x0104, vk_code=0x0D) is True


def test_non_enter_key_is_ignored() -> None:
    assert is_enter_keydown(message=0x0100, vk_code=0x41) is False


def test_enter_keyup_is_ignored() -> None:
    assert is_enter_keydown(message=0x0101, vk_code=0x0D) is False


def test_injected_enter_keydown_is_ignored() -> None:
    assert is_enter_keydown(message=0x0100, vk_code=0x0D, flags=0x10) is False


def test_lower_integrity_injected_enter_keydown_is_ignored() -> None:
    assert is_enter_keydown(message=0x0100, vk_code=0x0D, flags=0x02) is False
