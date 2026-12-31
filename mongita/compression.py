"""Code for handling data compression."""
from typing import Union

from .errors import MongitaError
from .options import CompressionOptions, get_option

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


def get_compression(options: Union[None, CompressionOptions], key = 'body'):
    return get_option(options, 'compression', key, 'alg')


def compress(data: Union[bytes,bytearray], options: CompressionOptions):
    """"""
    if not ALGORITHMS[options['alg']]['module']:
        raise MongitaError("Cannot compress data with {} algorithm, the {} package is not available".format(options['alg'], options['alg']))

    kwargs = {
        ALGORITHMS[options['alg']]['level']: options['level']
    } if options.get('level', None) is not None else {}

    return ALGORITHMS[options['alg']]['module'].compress(data, **kwargs)


def decompress(data: Union[bytes,bytearray], options: CompressionOptions):
    """"""
    if not ALGORITHMS[options['alg']]['module']:
        raise MongitaError("Cannot decompress data with {} algorithm, the {} package is not available".format(options['alg'], options['alg']))
    
    return ALGORITHMS[options['alg']]['module'].decompress(data)