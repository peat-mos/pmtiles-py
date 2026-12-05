import gzip
import io

import pmtiles.tile
import pmtiles.writer
import pytest

import peat_mos.pmtiles


def test_reads_tile_through_gzip_compressed_directory() -> None:
    raw_tile_content = b"hello pmtiles gzip integration test"
    buffer = io.BytesIO()
    reference_writer = pmtiles.writer.Writer(buffer)
    reference_writer.write_tile(  # pyright: ignore[reportUnknownMemberType]
        pmtiles.tile.zxy_to_tileid(0, 0, 0),
        gzip.compress(raw_tile_content, mtime=0),
    )
    reference_writer.finalize(  # pyright: ignore[reportUnknownMemberType]
        {
            "tile_type": pmtiles.tile.TileType.UNKNOWN,
            "tile_compression": pmtiles.tile.Compression.GZIP,
        },
        {},
    )

    archive = peat_mos.pmtiles.PMTiles(buffer)
    assert (
        archive.header.internal_compression == peat_mos.pmtiles.PMTilesCompression.GZIP
    )
    assert archive.header.tile_compression == peat_mos.pmtiles.PMTilesCompression.GZIP

    tile = archive.get_tile(0, 0, 0)
    assert tile is not None
    assert gzip.decompress(b"".join(tile)) == raw_tile_content


@pytest.mark.parametrize(
    "tile_id",
    [
        pytest.param(0, id="first_tile_in_archive"),
        pytest.param(2, id="last_tile_in_archive"),
        pytest.param(3, id="tile_not_in_archive"),
    ],
)
def test_rejects_truncated_gzip_root_directory(tile_id: int) -> None:
    buffer = io.BytesIO()
    reference_writer = pmtiles.writer.Writer(buffer)
    for i in range(3):
        reference_writer.write_tile(  # pyright: ignore[reportUnknownMemberType]
            i, f"tile-{i}".encode()
        )
    reference_writer.finalize(  # pyright: ignore[reportUnknownMemberType]
        {
            "tile_type": pmtiles.tile.TileType.UNKNOWN,
            "tile_compression": pmtiles.tile.Compression.NONE,
        },
        {},
    )
    data = bytearray(buffer.getvalue())
    # Shorten the header's root directory length to cut off the 8-byte gzip trailer.
    root_length = int.from_bytes(data[16:24], "little")
    data[16:24] = (root_length - 8).to_bytes(8, "little")
    archive = peat_mos.pmtiles.PMTiles(io.BytesIO(bytes(data)))

    with pytest.raises(peat_mos.pmtiles.PMTilesInvalidArchiveError):
        archive.get_tile(*pmtiles.tile.tileid_to_zxy(tile_id))
