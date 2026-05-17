from gameime.core.ime_probe import IMEProbe, IMEProbeResult
from gameime.win32.imm32 import CandidateList


class FakeImm32:
    def __init__(self) -> None:
        self.released: list[tuple[int, int]] = []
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
        return self.context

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

    assert result == IMEProbeResult.empty("IME context unavailable")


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
