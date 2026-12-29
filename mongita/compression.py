"""Code for handling data compression."""
from typing import Union, Literal
from typing_extensions import TypedDict

from .errors import MongitaError

# Compression algorithms might not be available
try:
    import zlib
except Exception:
    zlib = None
try:
    import bz2
except Exception:
    bz2 = None
try:
    import compression.zstd as zstd
except Exception:
    zstd = None
try:
    import lzma
except Exception:
    lzma = None


ALGORITHMS = {
    'bz2': {'module': bz2, 'level': 'compresslevel'},
    'lzma': {'module': lzma, 'level': 'preset'},
    'zlib': {'module': zlib, 'level': 'level'},
    'zstd': {'module': zstd, 'level': 'level'},
}


class Compression_options(TypedDict):
    "Options for controlling data compression."

    type: int
    "The mongita compression type, for backwards compatibility."
    alg: Union[Literal["bz2"],Literal["lzma"],Literal["zlib"],Literal["zstd"]]
    "The compression algorithm."
    level: Union[int, None]
    "The compression level, or None to use the default for the algorithm."


def get_compression(options: Union[None, Compression_options], key = 'body'):
    if options is None:
        return None

    if options.get('compression', {}).get(key, None) is None:
        return None

    return options['compression'][key]['alg']


def compress(data: Union[bytes,bytearray], options: Union[None, Compression_options] = None):
    """"""
    if not options:
        # Nothing to do.
        return data

    if not ALGORITHMS[options['alg']]['module']:
        raise MongitaError("Cannot compress data with {} algorithm, the {} package is not available".format(options['alg'], options['alg']))

    kwargs = {
        ALGORITHMS[options['alg']]['level']: options['level']
    } if options.get('level', None) is not None else {}

    return ALGORITHMS[options['alg']]['module'].compress(data, **kwargs)


def decompress(data: Union[bytes,bytearray], options: Union[None, Compression_options] = None):
    """"""
    if not options:
        # Nothing to do.
        return data

    if not ALGORITHMS[options['alg']]['module']:
        raise MongitaError("Cannot decompress data with {} algorithm, the {} package is not available".format(options['alg'], options['alg']))
    
    return ALGORITHMS[options['alg']]['module'].decompress(data)