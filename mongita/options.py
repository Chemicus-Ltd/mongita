from typing import Union, Literal
from typing_extensions import TypedDict


class CompressionOptions(TypedDict):
    "Options for controlling data compression."

    type: int
    "The mongita compression type, for backwards compatibility."
    alg: Union[Literal["bz2"],Literal["lzma"],Literal["zlib"],Literal["zstd"]]
    "The compression algorithm."
    level: Union[int, None]
    "The compression level, or None to use the default for the algorithm."


class CacheOptions(TypedDict):
    """Options for controlling cache eviction."""

    class Cache(TypedDict):
        max: Union[int,None]
        "The maximum number of documents to keep in the cache."
        size: Union[int, None]
        "The maximum size of the cache (in bytes)"


class MongitaDiskOptions(TypedDict):
    """Options for a collection using the MongitaDisk engine."""

    class Compression(TypedDict):
        index: Union[CompressionOptions,None]
        "Compression for all indexes. We may offer per-index compression in the future."
        body: Union[CompressionOptions,None]
        "Compression for the main DB engine."

    cache: CacheOptions
    "Options for limiting the size of the in-memory cache."
    compression: Compression
    "Compression options."


class MongitaMemoryOptions(TypedDict):
    """Options for a collection using the MongitaDisk engine."""

    cache: CacheOptions
    "Options for limiting the size of the in-memory cache."

MongitaOptions = Union[MongitaDiskOptions,MongitaMemoryOptions]


class _DiskStorageEngineOptions(TypedDict):
    """Typing for collection metadata"""

    mongitaDisk: MongitaDiskOptions
    "Storage engine options for mongita disk clients"

class _MemoryStorageEngineOptions(TypedDict):
    """Typing for collection metadata"""

    mongitaMemory: MongitaMemoryOptions
    "Storage engine options for mongita memory clients"

StorageEngineOptions = Union[_DiskStorageEngineOptions,_MemoryStorageEngineOptions]


def get_option(option: dict, *location: list[str], default = None):
    """
    Get a value from a nested dict, returning a default value if a key is missing.
    """
    if option is None:
        return default
    
    if location[0] not in option:
        return default

    elif len(location) > 1:
        return get_option(option[location[0]], *location[1:], default=default)

    else:
        return option.get(location[0], default)

def set_option(option: dict, value, *location: list[str]):
    """
    Set a value into a nested dict.
    """
    if len(location) == 1:
        option[location[0]] = value
    
    else:
        if location[0] not in option:
            option[location[0]] = {}

        set_option(option[location[0]], value, *location[1:])