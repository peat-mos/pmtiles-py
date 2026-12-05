import io
from collections.abc import Iterator
from dataclasses import dataclass
from typing import BinaryIO

from peat_mos.pmtiles import _compression, _directory, _header, _spec, _tile_coordinate
from peat_mos.pmtiles._errors import Error

DEFAULT_MAX_DIRECTORY_DEPTH = 4


class ReaderError(Error): ...


@dataclass(frozen=True, slots=True)
class InvalidHeaderError(ReaderError): ...


@dataclass(frozen=True, slots=True)
class InvalidRootDirectoryError(ReaderError): ...


@dataclass(frozen=True, slots=True)
class InvalidChildDirectoryError(ReaderError):
    offset_from_leaf_directories: int
    length: int


@dataclass(frozen=True, slots=True)
class TileDataReadError(ReaderError):
    offset_from_tile_data: int
    length: int


@dataclass(frozen=True, slots=True)
class InvalidTileCoordinateError(ReaderError):
    z: int
    x: int
    y: int


@dataclass(frozen=True, slots=True)
class DirectoryDepthExceededError(ReaderError):
    max_directory_depth: int


@dataclass(frozen=True, slots=True)
class FileReadError(ReaderError):
    offset: int
    length: int


@dataclass(frozen=True, slots=True)
class _ShortReadError(ReaderError):
    offset: int
    requested: int
    received: int


@dataclass(frozen=True, slots=True)
class _ReadFailedError(ReaderError):
    offset: int
    length: int


@dataclass(frozen=True, slots=True)
class Archive:
    header: _spec.Header
    max_directory_depth: int


def _iter_range_exact(file: BinaryIO, offset: int, length: int) -> Iterator[bytes]:
    pos, end = offset, offset + length
    # Fail before yielding any bytes, so callers never see a partial range.
    try:
        file_size = file.seek(0, io.SEEK_END)
    except OSError as error:
        raise _ReadFailedError(offset, length) from error
    if end > file_size:
        raise _ShortReadError(offset, length, max(0, file_size - offset))
    while pos < end:
        try:
            # The caller may read the same file between chunks.
            file.seek(pos)
            chunk = file.read(min(io.DEFAULT_BUFFER_SIZE, end - pos))
        except OSError as error:
            raise _ReadFailedError(offset, length) from error
        if not chunk:
            raise _ShortReadError(offset, length, pos - offset)
        pos += len(chunk)
        yield chunk


def _iter_tile_data(
    file: BinaryIO, tile_offset: int, entry: _spec.DirectoryEntry
) -> Iterator[bytes]:
    try:
        yield from _iter_range_exact(file, tile_offset, entry.length)
    except _ShortReadError as error:
        raise TileDataReadError(entry.offset, entry.length) from error
    except _ReadFailedError as error:
        raise FileReadError(tile_offset, entry.length) from error


def read_tile(
    file: BinaryIO, archive: Archive, z: int, x: int, y: int
) -> Iterator[bytes] | None:
    if not _tile_coordinate.is_valid_tile_coordinate(z, x, y):
        raise InvalidTileCoordinateError(z, x, y)
    tile_id = _tile_coordinate.tile_coordinate_to_tile_id(z, x, y)

    header = archive.header
    offset, length = header.root_directory_offset, header.root_directory_length
    parent: _spec.DirectoryEntry | None = None
    for _ in range(archive.max_directory_depth):
        try:
            chunks = _compression.decompress(
                _iter_range_exact(file, offset, length), header.internal_compression
            )
            entry = _directory.search_directory(chunks, tile_id)
            if header.internal_compression != _spec.Compression.NONE:
                # Decompressors verify integrity only at the end of the stream.
                for _ in chunks:
                    pass
        except (
            _ShortReadError,
            _compression.DecompressionFailedError,
            _directory.DirectoryError,
        ) as error:
            if parent is None:
                raise InvalidRootDirectoryError() from error
            raise InvalidChildDirectoryError(parent.offset, parent.length) from error
        except _ReadFailedError as error:
            raise FileReadError(offset, length) from error

        if entry is None:
            return None
        if entry.run_length > 0:
            return _iter_tile_data(file, header.tile_data_offset + entry.offset, entry)

        parent = entry
        offset = header.leaf_directories_offset + entry.offset
        length = entry.length

    raise DirectoryDepthExceededError(archive.max_directory_depth)


def open_archive(
    file: BinaryIO, max_directory_depth: int = DEFAULT_MAX_DIRECTORY_DEPTH
) -> Archive:
    try:
        file.seek(0)
        header_buffer = memoryview(file.read(_spec.HEADER_LENGTH))
    except OSError as error:
        raise FileReadError(0, _spec.HEADER_LENGTH) from error

    try:
        header = _header.decode_header(header_buffer)
    except _header.UnsupportedVersionError:
        raise
    except _header.HeaderError as error:
        raise InvalidHeaderError() from error

    return Archive(header=header, max_directory_depth=max_directory_depth)
