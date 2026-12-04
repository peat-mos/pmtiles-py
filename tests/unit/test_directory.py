from dataclasses import dataclass

import pytest

from peat_mos.pmtiles import _directory, _spec


@dataclass(frozen=True, slots=True)
class _Case:
    directory: _spec.Directory | bytes
    tile_id: int
    expected: _spec.DirectoryEntry | None | _directory.DirectoryError


def _encode_varint(value: int) -> bytes:
    out = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            out.append(byte | 0x80)
        else:
            out.append(byte)
            return bytes(out)


def _encode_directory(entries: _spec.Directory) -> bytes:
    tile_id_deltas: list[int] = []
    run_lengths: list[int] = []
    lengths: list[int] = []
    encoded_offsets: list[int] = []

    for index, entry in enumerate(entries):
        if index == 0:
            tile_id_deltas.append(entry.tile_id)
            encoded_offsets.append(entry.offset + 1)
        else:
            prior = entries[index - 1]
            tile_id_deltas.append(entry.tile_id - prior.tile_id)
            is_contiguous = entry.offset == prior.offset + prior.length
            encoded_offsets.append(0 if is_contiguous else entry.offset + 1)
        run_lengths.append(entry.run_length)
        lengths.append(entry.length)

    columns = (tile_id_deltas, run_lengths, lengths, encoded_offsets)
    return b"".join(
        _encode_varint(v) for v in (len(entries), *(v for col in columns for v in col))
    )


@pytest.mark.parametrize(
    "case",
    [
        pytest.param(
            _Case(
                directory=(
                    _spec.DirectoryEntry(
                        tile_id=5, offset=50, length=100, run_length=1
                    ),
                ),
                tile_id=5,
                expected=_spec.DirectoryEntry(
                    tile_id=5, offset=50, length=100, run_length=1
                ),
            ),
            id="single_entry",
        ),
        pytest.param(
            _Case(
                directory=(
                    _spec.DirectoryEntry(
                        tile_id=5, offset=50, length=100, run_length=1
                    ),
                    _spec.DirectoryEntry(
                        tile_id=8, offset=150, length=50, run_length=2
                    ),
                ),
                tile_id=8,
                expected=_spec.DirectoryEntry(
                    tile_id=8, offset=150, length=50, run_length=2
                ),
            ),
            id="contiguous_offset_follows_prior_entry",
        ),
        pytest.param(
            _Case(directory=(), tile_id=0, expected=_directory.EmptyDirectoryError()),
            id="empty_directory",
        ),
        pytest.param(
            _Case(
                directory=(
                    _spec.DirectoryEntry(tile_id=5, offset=50, length=0, run_length=1),
                ),
                tile_id=5,
                expected=_directory.ZeroLengthDirectoryEntryError(),
            ),
            id="zero_length_entry",
        ),
        pytest.param(
            _Case(
                directory=b"".join(_encode_varint(v) for v in (1, 5, 1, 100, 0)),
                tile_id=5,
                expected=_directory.ContiguousOffsetOnFirstDirectoryEntryError(),
            ),
            id="contiguous_offset_on_first_entry",
        ),
        pytest.param(
            _Case(
                directory=_encode_varint(1),
                tile_id=0,
                expected=_directory.MalformedDirectoryError(),
            ),
            id="entry_count_without_entries",
        ),
        pytest.param(
            _Case(
                directory=_encode_varint(1) + b"\x80",
                tile_id=0,
                expected=_directory.MalformedDirectoryError(),
            ),
            id="corrupt_varint_in_directory",
        ),
        pytest.param(
            _Case(
                directory=(
                    _spec.DirectoryEntry(tile_id=5, offset=0, length=10, run_length=3),
                ),
                tile_id=5,
                expected=_spec.DirectoryEntry(
                    tile_id=5, offset=0, length=10, run_length=3
                ),
            ),
            id="single_entry_matches_start_of_run",
        ),
        pytest.param(
            _Case(
                directory=(
                    _spec.DirectoryEntry(tile_id=5, offset=0, length=10, run_length=3),
                ),
                tile_id=7,
                expected=_spec.DirectoryEntry(
                    tile_id=5, offset=0, length=10, run_length=3
                ),
            ),
            id="single_entry_matches_end_of_run",
        ),
        pytest.param(
            _Case(
                directory=(
                    _spec.DirectoryEntry(tile_id=5, offset=0, length=10, run_length=3),
                ),
                tile_id=8,
                expected=None,
            ),
            id="single_entry_tile_id_past_end_of_run_returns_none",
        ),
        pytest.param(
            _Case(
                directory=(
                    _spec.DirectoryEntry(tile_id=5, offset=0, length=10, run_length=3),
                ),
                tile_id=4,
                expected=None,
            ),
            id="single_entry_tile_id_before_start_returns_none",
        ),
        pytest.param(
            _Case(
                directory=(
                    _spec.DirectoryEntry(tile_id=5, offset=0, length=10, run_length=0),
                ),
                tile_id=5,
                expected=_spec.DirectoryEntry(
                    tile_id=5, offset=0, length=10, run_length=0
                ),
            ),
            id="leaf_entry_matches_at_its_own_tile_id",
        ),
        pytest.param(
            _Case(
                directory=(
                    _spec.DirectoryEntry(tile_id=5, offset=0, length=10, run_length=0),
                ),
                tile_id=9999,
                expected=_spec.DirectoryEntry(
                    tile_id=5, offset=0, length=10, run_length=0
                ),
            ),
            id="leaf_entry_matches_far_past_its_tile_id",
        ),
        pytest.param(
            _Case(
                directory=(
                    _spec.DirectoryEntry(tile_id=0, offset=0, length=10, run_length=3),
                    _spec.DirectoryEntry(tile_id=10, offset=30, length=5, run_length=2),
                ),
                tile_id=10,
                expected=_spec.DirectoryEntry(
                    tile_id=10, offset=30, length=5, run_length=2
                ),
            ),
            id="tile_id_at_start_of_second_entry_selects_second_entry",
        ),
        pytest.param(
            _Case(
                directory=(
                    _spec.DirectoryEntry(tile_id=0, offset=0, length=10, run_length=3),
                    _spec.DirectoryEntry(tile_id=10, offset=30, length=5, run_length=2),
                ),
                tile_id=9,
                expected=None,
            ),
            id="tile_id_in_gap_between_two_entries_returns_none",
        ),
        pytest.param(
            _Case(
                directory=(
                    _spec.DirectoryEntry(tile_id=5, offset=0, length=10, run_length=3),
                ),
                tile_id=0,
                expected=None,
            ),
            id="tile_id_before_first_entry_returns_none",
        ),
    ],
)
def test_search_directory(case: _Case) -> None:
    encoded = (
        case.directory
        if isinstance(case.directory, bytes)
        else _encode_directory(case.directory)
    )
    if isinstance(case.expected, _directory.DirectoryError):
        with pytest.raises(type(case.expected)) as excinfo:
            _directory.search_directory([encoded], case.tile_id)
        assert excinfo.value == case.expected
    else:
        assert _directory.search_directory([encoded], case.tile_id) == case.expected
