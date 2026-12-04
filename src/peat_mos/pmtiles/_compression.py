import zlib
from collections.abc import Iterable, Iterator

from peat_mos.pmtiles import _spec
from peat_mos.pmtiles._errors import Error


class UnsupportedCompressionError(Error):
    def __init__(self, compression: _spec.Compression) -> None:
        super().__init__(f"unsupported compression: {compression.name}")
        self.compression = compression


class DecompressionFailedError(Error):
    def __init__(self, compression: _spec.Compression, detail: str) -> None:
        super().__init__(f"{compression.name} decompression failed: {detail}")
        self.compression = compression
        self.detail = detail


def _decompress_gzip(chunks: Iterable[bytes]) -> Iterator[bytes]:
    d = zlib.decompressobj(wbits=31)
    try:
        for chunk in chunks:
            if out := d.decompress(chunk):
                yield out
        if out := d.flush():
            yield out
    except zlib.error as e:
        raise DecompressionFailedError(_spec.Compression.GZIP, str(e)) from e
    if not d.eof:
        raise DecompressionFailedError(_spec.Compression.GZIP, "truncated gzip stream")


def decompress(
    chunks: Iterable[bytes], compression: _spec.Compression
) -> Iterator[bytes]:
    match compression:
        case _spec.Compression.NONE:
            return iter(chunks)
        case _spec.Compression.GZIP:
            return _decompress_gzip(chunks)
        case (
            _spec.Compression.UNKNOWN
            | _spec.Compression.BROTLI
            | _spec.Compression.ZSTD
        ):
            raise UnsupportedCompressionError(compression)
