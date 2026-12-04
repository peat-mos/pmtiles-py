import io
from unittest import mock

import pmtiles.tile
import pmtiles.writer
import pytest

import peat_mos.pmtiles
from peat_mos.pmtiles import _directory

_TILE_COUNT_FORCING_LEAF_DIRECTORIES = 25_000


def _build_archive_with_leaf_directories(zoom: int, tile_count: int) -> io.BytesIO:
    tiles_per_row = 2**zoom
    buffer = io.BytesIO()
    reference_writer = pmtiles.writer.Writer(buffer)
    for i in range(tile_count):
        x, y = i % tiles_per_row, (i // tiles_per_row) % tiles_per_row
        tile_id = pmtiles.tile.zxy_to_tileid(zoom, x, y)
        reference_writer.write_tile(  # pyright: ignore[reportUnknownMemberType]
            tile_id, f"tile-{i}".encode()
        )
    reference_writer.finalize(  # pyright: ignore[reportUnknownMemberType]
        {
            "tile_type": pmtiles.tile.TileType.UNKNOWN,
            "tile_compression": pmtiles.tile.Compression.NONE,
        },
        {},
    )
    return buffer


def test_reads_tiles_through_multi_level_directories() -> None:
    archive = peat_mos.pmtiles.PMTiles(
        _build_archive_with_leaf_directories(
            zoom=12, tile_count=_TILE_COUNT_FORCING_LEAF_DIRECTORIES
        )
    )

    with mock.patch.object(
        _directory, "search_directory", wraps=_directory.search_directory
    ) as search_spy:
        first_tile = archive.get_tile(12, 0, 0)
        assert search_spy.call_count == 2
        assert first_tile is not None
        assert b"".join(first_tile) == b"tile-0"

        search_spy.reset_mock()
        last_tile = archive.get_tile(12, 423, 6)
        assert search_spy.call_count == 2
        assert last_tile is not None
        assert b"".join(last_tile) == b"tile-24999"


def test_get_tile_raises_when_max_directory_depth_is_too_shallow() -> None:
    archive = peat_mos.pmtiles.PMTiles(
        _build_archive_with_leaf_directories(
            zoom=12, tile_count=_TILE_COUNT_FORCING_LEAF_DIRECTORIES
        ),
        max_directory_depth=1,
    )
    with pytest.raises(peat_mos.pmtiles.PMTilesInvalidArchiveError):
        archive.get_tile(12, 0, 0)
