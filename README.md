A Python library for reading PMTiles v3 archives, supporting multi-level leaf directories and GZIP-compressed directory data.

Optimized for low memory use: directories and tiles are streamed in chunks rather than loaded into memory, at the cost of re-reading directories on every tile lookup.
