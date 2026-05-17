import struct

import pytest

from gameime.win32.imm32 import CandidateList, parse_candidate_list


def test_parse_candidate_list_reads_utf16_candidates() -> None:
    raw = _candidate_list_bytes(["你好", "拟好"], selection=1, page_start=0, page_size=2)

    result = parse_candidate_list(raw)

    assert result == CandidateList(
        candidates=("你好", "拟好"),
        selection=1,
        page_start=0,
        page_size=2,
    )


def test_parse_candidate_list_accepts_empty_list() -> None:
    raw = _candidate_list_bytes([], selection=0, page_start=0, page_size=0)

    result = parse_candidate_list(raw)

    assert result.candidates == ()


def test_parse_candidate_list_rejects_truncated_header() -> None:
    with pytest.raises(ValueError, match="候选词列表头部不完整"):
        parse_candidate_list(b"\x00\x01")


def _candidate_list_bytes(
    candidates: list[str],
    *,
    selection: int,
    page_start: int,
    page_size: int,
) -> bytes:
    header_size = 24
    offsets_size = len(candidates) * 4
    string_start = header_size + offsets_size
    encoded_strings = [candidate.encode("utf-16-le") + b"\x00\x00" for candidate in candidates]

    offsets: list[int] = []
    cursor = string_start
    for encoded in encoded_strings:
        offsets.append(cursor)
        cursor += len(encoded)

    total_size = cursor
    header = struct.pack("<6I", total_size, 0, len(candidates), selection, page_start, page_size)
    return header + struct.pack(f"<{len(offsets)}I", *offsets) + b"".join(encoded_strings)
