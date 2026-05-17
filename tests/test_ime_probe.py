from gameime.core.ime_probe import IMEProbe, IMEProbeResult
from gameime.win32.imm32 import CandidateList


class FakeImm32:
    def __init__(self) -> None:
        self.released: list[tuple[int, int]] = []
        self.context_by_hwnd: dict[int, int | None] = {}
        self.default_ime_windows: dict[int, int | None] = {}
        self.context: int | None = 100
        self.composition = "nihao"
        self.candidate_list = CandidateList(
            ("你好", "拟好"),
            selection=0,
            page_start=0,
            page_size=2,
        )
        self.raise_on_candidates = False

    def get_ime_context(self, hwnd: int) -> int | None:
        if hwnd in self.context_by_hwnd:
            return self.context_by_hwnd[hwnd]
        return self.context

    def get_default_ime_window(self, hwnd: int) -> int | None:
        return self.default_ime_windows.get(hwnd)

    def release_ime_context(self, hwnd: int, context: int) -> None:
        self.released.append((hwnd, context))

    def read_composition_string(self, context: int) -> str:
        return self.composition

    def read_candidate_list(self, context: int) -> CandidateList:
        if self.raise_on_candidates:
            raise ValueError("候选词列表长度不完整")
        return self.candidate_list


def test_probe_reports_missing_focus_window() -> None:
    probe = IMEProbe(FakeImm32())

    result = probe.probe(None)

    assert result == IMEProbeResult.empty("focus window unavailable")


def test_probe_reports_missing_ime_context() -> None:
    fake = FakeImm32()
    fake.context = None
    probe = IMEProbe(fake)

    result = probe.probe(10)

    assert result == IMEProbeResult.empty("IME context unavailable: focus=0x0000000a")


def test_probe_reads_composition_and_candidates() -> None:
    fake = FakeImm32()
    probe = IMEProbe(fake)

    result = probe.probe(10)

    assert result.composition == "nihao"
    assert result.candidates == ("你好", "拟好")
    assert fake.released == [(10, 100)]


def test_probe_returns_diagnostics_when_candidate_read_fails() -> None:
    fake = FakeImm32()
    fake.raise_on_candidates = True
    probe = IMEProbe(fake)

    result = probe.probe(10)

    assert result.composition == "nihao"
    assert result.candidates == ()
    assert result.diagnostics == "候选词列表长度不完整"
    assert fake.released == [(10, 100)]


def test_probe_tries_default_ime_window_when_focus_context_is_missing() -> None:
    fake = FakeImm32()
    fake.context_by_hwnd = {
        10: None,
        99: 100,
    }
    fake.default_ime_windows = {10: 99}
    probe = IMEProbe(fake)

    result = probe.probe_windows([("focus", 10)])

    assert result.composition == "nihao"
    assert result.candidates == ("你好", "拟好")
    assert fake.released == [(99, 100)]


def test_probe_reports_attempted_windows_when_all_contexts_are_missing() -> None:
    fake = FakeImm32()
    fake.context = None
    fake.default_ime_windows = {10: 99}
    probe = IMEProbe(fake)

    result = probe.probe_windows([("focus", 10), ("foreground", 20)])

    assert result.diagnostics == (
        "IME context unavailable: focus=0x0000000a, "
        "focus.default_ime=0x00000063, foreground=0x00000014"
    )
