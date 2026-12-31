from pathlib import Path
from timeit import default_timer as timer
import pytest
import math
import shutil

from mongita.compression import zstd
from mongita.test.util import TEST_DOCS, get_client, MongitaClientDisk


LARGE_TEST_DOCS = [{
    'name': doc.get('name', None),
    'family': doc.get('family', None),
    # Fill up with some data.
    'data': TEST_DOCS
} for doc in TEST_DOCS]


@pytest.mark.parametrize('alg', ["zlib", "bz2", "zstd", "lzma"])
def test_size(tmpdir, alg):
    """Does enabling compression reduce the on-disk size of the DB?"""
    disk_client, coll = get_client(MongitaClientDisk, tmpdir / "disk")
    compressed_client, compressed_coll = get_client(MongitaClientDisk, tmpdir / "compressed", {'compression': {'index': {'alg': 'zlib'}, 'body': {'alg': 'zlib'}}})
    compressed_index_client, compressed_index_coll = get_client(MongitaClientDisk, tmpdir / "index", {'compression': {'index': {'alg': 'zlib'}, 'body': None}})
    compressed_body_client, compressed_body_coll = get_client(MongitaClientDisk, tmpdir / "body", {'compression': {'index': None, 'body': {'alg': 'zlib'}}})

    for _coll in [coll, compressed_coll, compressed_index_coll, compressed_body_coll]:
        _coll.create_index('name')
        _coll.create_index('family')
        _coll.insert_many(LARGE_TEST_DOCS * 1000)

    # Our compressed DB should take up less file space than the standard client.
    disk_size = sum(file.stat().st_size for file in Path(tmpdir / "disk").rglob('*'))
    compressed_size = sum(file.stat().st_size for file in Path(tmpdir / "compressed").rglob('*'))
    index_size = sum(file.stat().st_size for file in Path(tmpdir / "index").rglob('*'))
    body_size = sum(file.stat().st_size for file in Path(tmpdir / "body").rglob('*'))
    assert disk_size > index_size
    assert index_size > body_size
    assert body_size > compressed_size


@pytest.mark.parametrize('alg, levels', [
    ["bz2",  [1,4, 7, None]],
    ["lzma", [1, 2, 3, None]],
    ["zlib", [1,4, None, 9]],
    ["zstd", [level for level in range(*zstd.CompressionParameter.bounds(zstd.CompressionParameter.compression_level), 4) if level > -10 and level < 11] if zstd else []],
])
def test_level(tmpdir, alg, levels):
    """Can we control the compression level"""
    last_size = math.inf
    for level in levels:
        compressed_client, compressed_coll = get_client(MongitaClientDisk, tmpdir / str(level), {'compression': {'index': {'alg': alg, 'level': level}, 'body': {'alg': alg, 'level': level}}})
        compressed_coll.insert_many(LARGE_TEST_DOCS * 1000)
        disk_size = sum(file.stat().st_size for file in Path(tmpdir / str(level)).rglob('*'))
        
        try:
            # Add some leeway
            assert disk_size != last_size and disk_size < (last_size * 1.05)
        except AssertionError:
            raise AssertionError("level {} less compressed than {}".format(level, level -1))
        last_size = disk_size
        
        shutil.rmtree(Path(tmpdir / str(level)))


def test_change_level(tmpdir):
    """Can we change the compression level of a collection?"""
    constant_client, constant_coll = get_client(MongitaClientDisk, tmpdir / "constant", {'compression': {'index': {'alg': 'zlib', 'level': 1}, 'body': {'alg': 'zlib', 'level': 1}}})
    variable_client, variable_coll = get_client(MongitaClientDisk, tmpdir / "variable", {'compression': {'index': {'alg': 'zlib', 'level': 1}, 'body': {'alg': 'zlib', 'level': 1}}})

    for _coll in [constant_coll, variable_coll]:
        _coll.create_index('name')
        _coll.create_index('family')
        _coll.insert_many(LARGE_TEST_DOCS * 100)

    variable_coll = variable_client.db.get_collection(variable_coll.name, storageEngine = {'mongitaDisk': {'compression': {'index': {'level': 9}, 'body': {'level': 9}}}})
    for _coll in [constant_coll, variable_coll]:
        _coll.insert_many(LARGE_TEST_DOCS * 100)

    constant_size = sum(file.stat().st_size for file in Path(tmpdir / "constant").rglob('*'))
    variable_size = sum(file.stat().st_size for file in Path(tmpdir / "variable").rglob('*'))
    assert constant_size > variable_size