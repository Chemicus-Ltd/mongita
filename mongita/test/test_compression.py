from pathlib import Path

from mongita.test.util import TEST_DOCS, CLIENTS, empty_database, single_database, multi_database, get_client, MongitaClientDisk, MongitaClientCompressedDisk


def test_size(tmpdir):
    disk_client, coll = get_client(MongitaClientDisk, tmpdir / "disk")
    coll.create_index('name')
    coll.create_index('family')
    compressed_client, compressed_coll = get_client(MongitaClientCompressedDisk, tmpdir / "compressed")
    compressed_coll.create_index('name')
    compressed_coll.create_index('family')

    coll.insert_many(TEST_DOCS * 100)
    compressed_coll.insert_many(TEST_DOCS * 100)

    # Our compressed DB should take up less file space than the standard client.
    disk_size = sum(file.stat().st_size for file in Path(tmpdir / "disk").rglob('*'))
    compressed_size = sum(file.stat().st_size for file in Path(tmpdir / "compressed").rglob('*'))
    assert disk_size > compressed_size
