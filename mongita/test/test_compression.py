from pathlib import Path

from mongita.test.util import TEST_DOCS, get_client, MongitaClientDisk, MongitaClientCompressedDisk, MongitaClientBlockCompressedDisk, MongitaClientIndexCompressedDisk


def test_size(tmpdir):
    disk_client, coll = get_client(MongitaClientDisk, tmpdir / "disk")
    compressed_client, compressed_coll = get_client(MongitaClientCompressedDisk, tmpdir / "compressed")
    compressed_index_client, compressed_index_coll = get_client(MongitaClientIndexCompressedDisk, tmpdir / "index")
    compressed_block_client, compressed_block_coll = get_client(MongitaClientBlockCompressedDisk, tmpdir / "block")

    for _coll in [coll, compressed_coll, compressed_index_coll, compressed_block_coll]:
        _coll.create_index('name')
        _coll.create_index('family')
        _coll.insert_many(TEST_DOCS * 1000)

    # Our compressed DB should take up less file space than the standard client.
    disk_size = sum(file.stat().st_size for file in Path(tmpdir / "disk").rglob('*'))
    compressed_size = sum(file.stat().st_size for file in Path(tmpdir / "compressed").rglob('*'))
    index_size = sum(file.stat().st_size for file in Path(tmpdir / "index").rglob('*'))
    block_size = sum(file.stat().st_size for file in Path(tmpdir / "block").rglob('*'))
    assert disk_size > block_size
    assert block_size > index_size
    assert index_size > compressed_size
