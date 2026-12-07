A Python library for reading PMTiles v3 archives, supporting multi-level leaf directories and GZIP-compressed directory data.

Optimized for low memory use: directories and tiles are streamed in chunks rather than loaded into memory, at the cost of re-reading directories on every tile lookup.

## Motivation

I built this library to learn the PMTiles format before porting it to MicroPython as [pmtiles-micropython](https://github.com/peat-mos/pmtiles-micropython).
