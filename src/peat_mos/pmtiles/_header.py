import struct
from dataclasses import dataclass

from peat_mos.pmtiles import _spec
from peat_mos.pmtiles._errors import Error

_LITTLE_ENDIAN_NO_PADDING = "<"
_MAGIC_NUMBER = f"{len(_spec.MAGIC_NUMBER)}s"
_U8, _I32, _U64 = "B", "i", "Q"
_HEADER_STRUCT = struct.Struct(
    _LITTLE_ENDIAN_NO_PADDING
    + _MAGIC_NUMBER
    + _U8
    + _U64 * 11
    + _U8 * 6
    + _I32 * 4
    + _U8
    + _I32 * 2
)


class HeaderError(Error): ...


@dataclass(frozen=True, slots=True)
class HeaderTooShortError(HeaderError):
    length: int


@dataclass(frozen=True, slots=True)
class InvalidMagicNumberError(HeaderError):
    found: bytes


@dataclass(frozen=True, slots=True)
class UnsupportedVersionError(HeaderError):
    version: int


@dataclass(frozen=True, slots=True)
class InvalidClusteredValueError(HeaderError):
    clustered: int


@dataclass(frozen=True, slots=True)
class InvalidInternalCompressionError(HeaderError):
    compression: int


@dataclass(frozen=True, slots=True)
class InvalidTileCompressionError(HeaderError):
    compression: int


@dataclass(frozen=True, slots=True)
class InvalidTileTypeError(HeaderError):
    tile_type: int


@dataclass(frozen=True, slots=True)
class MaxZoomBelowMinZoomError(HeaderError):
    min_zoom: int
    max_zoom: int


@dataclass(frozen=True, slots=True)
class RootDirectoryOutsideInitialBytesError(HeaderError):
    root_directory_end: int


def decode_header(buffer: memoryview) -> _spec.Header:
    if len(buffer) < _spec.HEADER_LENGTH:
        raise HeaderTooShortError(len(buffer))

    (
        magic_number,
        version,
        root_directory_offset,
        root_directory_length,
        metadata_offset,
        metadata_length,
        leaf_directories_offset,
        leaf_directories_length,
        tile_data_offset,
        tile_data_length,
        number_of_addressed_tiles,
        number_of_tile_entries,
        number_of_tile_contents,
        clustered,
        internal_compression,
        tile_compression,
        tile_type,
        min_zoom,
        max_zoom,
        min_longitude_e7,
        min_latitude_e7,
        max_longitude_e7,
        max_latitude_e7,
        center_zoom,
        center_longitude_e7,
        center_latitude_e7,
    ) = _HEADER_STRUCT.unpack_from(buffer)

    if magic_number != _spec.MAGIC_NUMBER:
        raise InvalidMagicNumberError(magic_number)
    if version != _spec.VERSION:
        raise UnsupportedVersionError(version)
    if clustered not in (0, 1):
        raise InvalidClusteredValueError(clustered)
    if internal_compression not in _spec.Compression:
        raise InvalidInternalCompressionError(internal_compression)
    if tile_compression not in _spec.Compression:
        raise InvalidTileCompressionError(tile_compression)
    if tile_type not in _spec.TileType:
        raise InvalidTileTypeError(tile_type)
    if max_zoom < min_zoom:
        raise MaxZoomBelowMinZoomError(min_zoom, max_zoom)
    root_directory_end = root_directory_offset + root_directory_length
    if root_directory_end > _spec.MAX_INITIAL_BYTES:
        raise RootDirectoryOutsideInitialBytesError(root_directory_end)

    return _spec.Header(
        version=version,
        root_directory_offset=root_directory_offset,
        root_directory_length=root_directory_length,
        metadata_offset=metadata_offset,
        metadata_length=metadata_length,
        leaf_directories_offset=leaf_directories_offset,
        leaf_directories_length=leaf_directories_length,
        tile_data_offset=tile_data_offset,
        tile_data_length=tile_data_length,
        number_of_addressed_tiles=number_of_addressed_tiles,
        number_of_tile_entries=number_of_tile_entries,
        number_of_tile_contents=number_of_tile_contents,
        clustered=clustered == 1,
        internal_compression=_spec.Compression(internal_compression),
        tile_compression=_spec.Compression(tile_compression),
        tile_type=_spec.TileType(tile_type),
        min_zoom=min_zoom,
        max_zoom=max_zoom,
        min_position=_decode_position(min_longitude_e7, min_latitude_e7),
        max_position=_decode_position(max_longitude_e7, max_latitude_e7),
        center_zoom=center_zoom,
        center_position=_decode_position(center_longitude_e7, center_latitude_e7),
    )


def _decode_position(longitude_e7: int, latitude_e7: int) -> _spec.Position:
    return _spec.Position(
        longitude_e7 / _spec.POSITION_SCALE, latitude_e7 / _spec.POSITION_SCALE
    )
