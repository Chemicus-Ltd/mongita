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
    'bz2': bz2,
    'lzma': lzma,
    'zlib': zlib,
    'zstd': zstd,
}


class Compression_options(TypedDict):
    """"""
    alg: Union[Literal["bz2"],Literal["lzma"],Literal["zlib"],Literal["zstd"]]
    level: int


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

    if not ALGORITHMS[options['alg']]:
        raise MongitaError("Cannot compress data with {} algorithm, the {} package is not available".format(options['alg'], options['alg']))

    kwargs = {
        'level': options['level']
    } if options.get('level', None) is not None else {}

    return ALGORITHMS[options['alg']].compress(data, **kwargs)


def decompress(data: Union[bytes,bytearray], options: Union[None, Compression_options] = None):
    """"""
    if not options:
        # Nothing to do.
        return data

    if not ALGORITHMS[options['alg']]:
        raise MongitaError("Cannot decompress data with {} algorithm, the {} package is not available".format(options['alg'], options['alg']))

    kwargs = {
        'level': options['level']
    } if options.get('level', None) is not None else {}
    
    return ALGORITHMS[options['alg']].decompress(data, **kwargs)