from dataclasses import dataclass

import pytest

from peat_mos.pmtiles import _header, _spec


@dataclass(frozen=True, slots=True)
class _Case:
    buffer: bytes
    expected: _spec.Header | _header.HeaderError


@pytest.mark.parametrize(
    "case",
    [
        pytest.param(
            _Case(
                buffer=bytes.fromhex(
                    "504d54696c6573037f00000000000000"
                    "0a00000000000000c800000000000000"
                    "00000000000000002c01000000000000"
                    "00000000000000009001000000000000"
                    "64000000000000000100000000000000"
                    "01000000000000000100000000000000"
                    "01020201000500000000000000000000"
                    "000000000000000000000000000000"
                ),
                expected=_spec.Header(
                    version=3,
                    root_directory_offset=127,
                    root_directory_length=10,
                    metadata_offset=200,
                    metadata_length=0,
                    leaf_directories_offset=300,
                    leaf_directories_length=0,
                    tile_data_offset=400,
                    tile_data_length=100,
                    number_of_addressed_tiles=1,
                    number_of_tile_entries=1,
                    number_of_tile_contents=1,
                    clustered=True,
                    internal_compression=_spec.Compression.GZIP,
                    tile_compression=_spec.Compression.GZIP,
                    tile_type=_spec.TileType.MVT,
                    min_zoom=0,
                    max_zoom=5,
                    min_position=_spec.Position(longitude=0.0, latitude=0.0),
                    max_position=_spec.Position(longitude=0.0, latitude=0.0),
                    center_zoom=0,
                    center_position=_spec.Position(longitude=0.0, latitude=0.0),
                ),
            ),
            id="valid_header",
        ),
        pytest.param(
            _Case(
                buffer=bytes.fromhex(
                    "504d54696c6573637f00000000000000"
                    "0a00000000000000c800000000000000"
                    "00000000000000002c01000000000000"
                    "00000000000000009001000000000000"
                    "64000000000000000100000000000000"
                    "01000000000000000100000000000000"
                    "01020201000500000000000000000000"
                    "000000000000000000000000000000"
                ),
                expected=_header.UnsupportedVersionError(99),
            ),
            id="unsupported_version",
        ),
        pytest.param(
            _Case(
                buffer=bytes.fromhex(
                    "504d54696c6573037f00000000000000"
                    "0a00000000000000c800000000000000"
                    "00000000000000002c01000000000000"
                    "00000000000000009001000000000000"
                    "64000000000000000100000000000000"
                    "01000000000000000100000000000000"
                    "01020201050300000000000000000000"
                    "000000000000000000000000000000"
                ),
                expected=_header.MaxZoomBelowMinZoomError(min_zoom=5, max_zoom=3),
            ),
            id="max_zoom_below_min_zoom",
        ),
        pytest.param(
            _Case(
                buffer=bytes.fromhex(
                    "504d54696c657303fc3f000000000000"
                    "0a00000000000000c800000000000000"
                    "00000000000000002c01000000000000"
                    "00000000000000009001000000000000"
                    "64000000000000000100000000000000"
                    "01000000000000000100000000000000"
                    "01020201000500000000000000000000"
                    "000000000000000000000000000000"
                ),
                expected=_header.RootDirectoryOutsideInitialBytesError(
                    root_directory_end=16390
                ),
            ),
            id="root_directory_outside_initial_bytes",
        ),
        pytest.param(
            _Case(
                buffer=bytes.fromhex(
                    "57524f4e472121037f00000000000000"
                    "0a00000000000000c800000000000000"
                    "00000000000000002c01000000000000"
                    "00000000000000009001000000000000"
                    "64000000000000000100000000000000"
                    "01000000000000000100000000000000"
                    "01020201000500000000000000000000"
                    "000000000000000000000000000000"
                ),
                expected=_header.InvalidMagicNumberError(found=b"WRONG!!"),
            ),
            id="invalid_magic_number",
        ),
        pytest.param(
            _Case(
                buffer=bytes.fromhex(
                    "504d54696c6573037f00000000000000"
                    "0a00000000000000c800000000000000"
                    "00000000000000002c01000000000000"
                    "00000000000000009001000000000000"
                    "64000000000000000100000000000000"
                    "01000000000000000100000000000000"
                    "02020201000500000000000000000000"
                    "000000000000000000000000000000"
                ),
                expected=_header.InvalidClusteredValueError(2),
            ),
            id="invalid_clustered_value",
        ),
        pytest.param(
            _Case(
                buffer=bytes.fromhex(
                    "504d54696c6573037f00000000000000"
                    "0a00000000000000c800000000000000"
                    "00000000000000002c01000000000000"
                    "00000000000000009001000000000000"
                    "64000000000000000100000000000000"
                    "01000000000000000100000000000000"
                    "01630201000500000000000000000000"
                    "000000000000000000000000000000"
                ),
                expected=_header.InvalidInternalCompressionError(99),
            ),
            id="invalid_internal_compression",
        ),
        pytest.param(
            _Case(
                buffer=bytes.fromhex(
                    "504d54696c6573037f00000000000000"
                    "0a00000000000000c800000000000000"
                    "00000000000000002c01000000000000"
                    "00000000000000009001000000000000"
                    "64000000000000000100000000000000"
                    "01000000000000000100000000000000"
                    "01026301000500000000000000000000"
                    "000000000000000000000000000000"
                ),
                expected=_header.InvalidTileCompressionError(99),
            ),
            id="invalid_tile_compression",
        ),
        pytest.param(
            _Case(
                buffer=bytes.fromhex(
                    "504d54696c6573037f00000000000000"
                    "0a00000000000000c800000000000000"
                    "00000000000000002c01000000000000"
                    "00000000000000009001000000000000"
                    "64000000000000000100000000000000"
                    "01000000000000000100000000000000"
                    "01020263000500000000000000000000"
                    "000000000000000000000000000000"
                ),
                expected=_header.InvalidTileTypeError(99),
            ),
            id="invalid_tile_type",
        ),
    ],
)
def test_decode_header(case: _Case) -> None:
    if isinstance(case.expected, _header.HeaderError):
        with pytest.raises(type(case.expected)) as excinfo:
            _header.decode_header(memoryview(case.buffer))
        assert excinfo.value == case.expected
    else:
        assert _header.decode_header(memoryview(case.buffer)) == case.expected


def test_decode_header_too_short() -> None:
    with pytest.raises(_header.HeaderTooShortError) as excinfo:
        _header.decode_header(memoryview(b"\x00" * 10))
    assert excinfo.value == _header.HeaderTooShortError(length=10)
