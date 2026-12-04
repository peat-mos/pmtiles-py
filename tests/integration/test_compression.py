import gzip
import io

import pmtiles.tile
import pmtiles.writer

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
