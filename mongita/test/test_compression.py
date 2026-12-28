from pathlib import Path

from mongita.test.util import TEST_DOCS, get_client, MongitaClientDisk

LARGE_TEST_DOCS = [{
    'name': doc.get('name', None),
    'family': doc.get('family', None),
    # Fill up with some data.
    'data': TEST_DOCS * 10
} for doc in TEST_DOCS]


def test_size(tmpdir):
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
