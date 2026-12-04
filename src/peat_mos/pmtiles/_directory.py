from array import array
from collections.abc import Iterable
from dataclasses import dataclass

from peat_mos.pmtiles import _spec, _varint
from peat_mos.pmtiles._errors import Error


class DirectoryError(Error): ...


@dataclass(frozen=True)
class MalformedDirectoryError(DirectoryError): ...


@dataclass(frozen=True)
class EmptyDirectoryError(DirectoryError): ...


@dataclass(frozen=True)
class ZeroLengthDirectoryEntryError(DirectoryError): ...


@dataclass(frozen=True)
class ContiguousOffsetOnFirstDirectoryEntryError(DirectoryError): ...


def search_directory(
    chunks: Iterable[bytes], tile_id: int
) -> _spec.DirectoryEntry | None:
    varints = _varint.iter_varints(chunks)
    try:
        entry_count = next(varints)
        if entry_count == 0:
            raise EmptyDirectoryError()

        match_index, match_tile_id, tile_id_so_far = -1, 0, 0
        for i in range(entry_count):
            tile_id_so_far += next(varints)
            if tile_id_so_far <= tile_id:
                match_index, match_tile_id = i, tile_id_so_far
        if match_index < 0:
            return None

        match_run_length = 0
        for i in range(entry_count):
            run_length = next(varints)
            if i == match_index:
                match_run_length = run_length
        is_leaf_pointer = match_run_length == 0
        is_past_run = tile_id >= match_tile_id + match_run_length
        if not is_leaf_pointer and is_past_run:
            return None

        lengths = array("Q")
        for _ in range(entry_count):
            lengths.append(next(varints))
        if 0 in lengths:
            raise ZeroLengthDirectoryEntryError()

        last_explicit_index, last_explicit_offset = 0, 0
        for i in range(match_index + 1):
            encoded_offset = next(varints)
            if encoded_offset > 0:
                last_explicit_index, last_explicit_offset = i, encoded_offset - 1
            elif i == 0:
                raise ContiguousOffsetOnFirstDirectoryEntryError()
    except (_varint.VarintError, StopIteration) as error:
        raise MalformedDirectoryError() from error

    return _spec.DirectoryEntry(
        tile_id=match_tile_id,
        offset=last_explicit_offset + sum(lengths[last_explicit_index:match_index]),
        length=lengths[match_index],
        run_length=match_run_length,
    )
