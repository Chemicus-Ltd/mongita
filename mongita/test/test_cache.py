import pytest

from mongita.test.util import TEST_DOCS, get_client, MongitaClientDisk
from mongita.errors import MongitaError

LONG_TEST_DOCS = (TEST_DOCS * 50)[:100]


@pytest.mark.parametrize('cache_size', [50, 100, 110])
def test_max_size(tmpdir, cache_size):
    """Can we limit the number of documents in a collection level cache?"""
    client, coll = get_client(MongitaClientDisk, tmpdir, {'cache': {'max': cache_size}})
    coll.insert_many(LONG_TEST_DOCS)

    var = coll.database._engine._cache[coll.full_name]
    assert len(var) <= cache_size
    

def test_negative(tmpdir):
    """Check we can't use negative cache values"""
    with pytest.raises(MongitaError):
        client, coll = get_client(MongitaClientDisk, tmpdir, {'cache': {'max': -50}})
        coll.insert_many(TEST_DOCS)