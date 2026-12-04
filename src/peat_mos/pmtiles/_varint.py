from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from peat_mos.pmtiles._errors import Error

_MAX_U64_VARINT_LENGTH = 10


class VarintError(Error): ...


@dataclass(frozen=True, slots=True)
class UnterminatedVarintError(VarintError):
    at_index: int


@dataclass(frozen=True, slots=True)
class VarintOverflowError(VarintError):
    at_index: int


def iter_varints(chunks: Iterable[bytes]) -> Iterator[int]:
    value, length, start, position = 0, 0, 0, 0
    for chunk in chunks:
        for byte in chunk:
            if length == 0:
                start = position
            value |= (byte & 0x7F) << (7 * length)
            length += 1
            position += 1
            # The 10th byte carries only bit 63, so anything above 0x01 either
            # exceeds u64 or continues past the maximum varint length.
            if length == _MAX_U64_VARINT_LENGTH and byte > 0x01:
                raise VarintOverflowError(at_index=start)
            if byte < 0x80:
                yield value
                value, length = 0, 0
    if length > 0:
        raise UnterminatedVarintError(at_index=position)
