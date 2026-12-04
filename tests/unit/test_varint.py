from collections.abc import Iterable
from dataclasses import dataclass

import pytest

from peat_mos.pmtiles import _varint


@dataclass(frozen=True, slots=True)
class _Case:
    chunks: Iterable[bytes]
    expected: list[int] | _varint.VarintError


@pytest.mark.parametrize(
    "case",
    [
        pytest.param(_Case(chunks=[], expected=[]), id="empty_input_yields_nothing"),
        pytest.param(_Case(chunks=[b""], expected=[]), id="empty_chunk_yields_nothing"),
        pytest.param(_Case(chunks=[b"\x00"], expected=[0]), id="zero"),
        pytest.param(
            _Case(chunks=[b"\x01"], expected=[1]), id="one_byte_min_continuation"
        ),
        pytest.param(_Case(chunks=[b"\x7f"], expected=[127]), id="one_byte_max"),
        pytest.param(_Case(chunks=[b"\x80\x01"], expected=[128]), id="two_byte_min"),
        pytest.param(_Case(chunks=[b"\xac\x02"], expected=[300]), id="two_byte_mid"),
        pytest.param(
            _Case(chunks=[b"\xff\xff\xff\xff\x0f"], expected=[2**32 - 1]),
            id="four_byte_u32_max",
        ),
        pytest.param(
            _Case(
                chunks=[b"\xff\xff\xff\xff\xff\xff\xff\xff\xff\x01"],
                expected=[2**64 - 1],
            ),
            id="ten_byte_u64_max",
        ),
        pytest.param(
            _Case(chunks=[b"\x00\xac\x02\x7f"], expected=[0, 300, 127]),
            id="reads_sequential_values",
        ),
        pytest.param(
            _Case(chunks=[b"\xac", b"\x02"], expected=[300]),
            id="varint_split_across_chunk_boundary",
        ),
        pytest.param(
            _Case(chunks=[b"\x00", b"", b"\xac\x02"], expected=[0, 300]),
            id="empty_chunk_between_varints_is_skipped",
        ),
        pytest.param(
            _Case(
                chunks=[b"\x80\x80\x80"],
                expected=_varint.UnterminatedVarintError(at_index=3),
            ),
            id="unterminated_at_end_of_chunks",
        ),
        pytest.param(
            _Case(
                chunks=[b"\x80", b"\x80"],
                expected=_varint.UnterminatedVarintError(at_index=2),
            ),
            id="unterminated_split_across_chunks",
        ),
        pytest.param(
            _Case(
                chunks=[b"\xff\xff\xff\xff\xff\xff\xff\xff\xff\x02"],
                expected=_varint.VarintOverflowError(at_index=0),
            ),
            id="overflow_on_tenth_byte_just_over",
        ),
        pytest.param(
            _Case(
                chunks=[b"\x80" * 11], expected=_varint.VarintOverflowError(at_index=0)
            ),
            id="overflow_without_terminator",
        ),
        pytest.param(
            _Case(
                chunks=[b"\xff" * 5, b"\xff" * 4 + b"\x02"],
                expected=_varint.VarintOverflowError(at_index=0),
            ),
            id="overflow_split_across_chunks",
        ),
        pytest.param(
            _Case(
                chunks=[b"\x00\x80\x80\x80"],
                expected=_varint.UnterminatedVarintError(at_index=4),
            ),
            id="propagates_error_partway_through_sequence",
        ),
    ],
)
def test_iter_varints(case: _Case) -> None:
    if isinstance(case.expected, _varint.VarintError):
        with pytest.raises(type(case.expected)) as excinfo:
            list(_varint.iter_varints(case.chunks))
        assert excinfo.value == case.expected
    else:
        assert list(_varint.iter_varints(case.chunks)) == case.expected
