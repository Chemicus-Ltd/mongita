import pytest

from mongita.test.util import TEST_DOCS, get_client, MongitaClientDisk, MongitaClientMemory
from mongita.errors import MongitaError, OperationFailure

LONG_TEST_DOCS = (TEST_DOCS * 50)[:100]


@pytest.mark.parametrize('cache_size', [50, 100, 110])
def test_max_size(tmpdir, cache_size):
    """Can we limit the number of documents in a collection level cache?"""
    client, coll = get_client(MongitaClientDisk, tmpdir, {'cache': {'max': cache_size}})
    coll.insert_many(LONG_TEST_DOCS)

    assert len(coll.database._engine._cache[coll.full_name]) <= cache_size


@pytest.mark.parametrize('cache_size', [50, 100, 110])
def test_get_collection(tmpdir, cache_size):
    """Can we use the get_collection() interface?"""
    client = MongitaClientDisk(tmpdir)
    coll = client.db.get_collection('snake_hunter', storageEngine = {'mongitaDisk': {'cache': {'max': cache_size}}})
    coll.insert_many(LONG_TEST_DOCS)

    assert len(coll.database._engine._cache[coll.full_name]) <= cache_size


def test_adjust_up(tmpdir):
    """Can we increase the cache size after creation?"""
    client, coll = get_client(MongitaClientDisk, tmpdir, {'cache': {'max': 50}})
    coll.insert_many(LONG_TEST_DOCS)

    cur_size = len(coll.database._engine._cache[coll.full_name])
    assert cur_size <= 50

    # Now increase the limit.
    coll = client.db.get_collection('snake_hunter', storageEngine = {'mongitaDisk': {'cache': {'max': 100}}})
    # No change yet.
    assert len(coll.database._engine._cache[coll.full_name]) == cur_size

    # Insert some more docs.
    coll.insert_many(LONG_TEST_DOCS)
    # We should now have more.
    assert len(coll.database._engine._cache[coll.full_name]) > cur_size
    # But still less than the max.
    assert len(coll.database._engine._cache[coll.full_name]) <= 100


def test_adjust_down(tmpdir):
    """Can we decrease the cache size after creation?"""
    client = MongitaClientDisk(tmpdir)
    coll = client.db.get_collection('snake_hunter', storageEngine = {'mongitaDisk': {'cache': {'max': 50}}})
    coll.insert_many(LONG_TEST_DOCS)

    cur_size = len(coll.database._engine._cache[coll.full_name])
    assert cur_size <= 50

    # Now decrease the limit.
    # Note that even if we use the old object, the change is still propagated.
    client.db.get_collection('snake_hunter', storageEngine = {'mongitaDisk': {'cache': {'max': 25}}})

    # The cache should already have shrunk
    assert len(coll.database._engine._cache[coll.full_name]) < cur_size
    assert len(coll.database._engine._cache[coll.full_name]) <= 25


def test_with_options(tmpdir):
    """Can we use Collection.with_options() to change the cache size?"""
    client = MongitaClientDisk(tmpdir)
    coll = client.db.get_collection('snake_hunter', storageEngine = {'mongitaDisk': {'cache': {'max': 50}}})
    coll.insert_many(LONG_TEST_DOCS)

    cur_size = len(coll.database._engine._cache[coll.full_name])
    assert cur_size <= 50
    # Now decrease the limit.
    # Note that even if we use the old object, the change is still propagated.
    coll.with_options(storageEngine = {'mongitaDisk': {'cache': {'max': 25}}})

    # The cache should already have shrunk
    assert len(coll.database._engine._cache[coll.full_name]) < cur_size
    assert len(coll.database._engine._cache[coll.full_name]) <= 25


def test_negative(tmpdir):
    """Check we can't use negative cache values"""
    with pytest.raises(MongitaError):
        client, coll = get_client(MongitaClientDisk, tmpdir, {'cache': {'max': -50}})
        coll.insert_many(TEST_DOCS)


def test_memory_cache():
    """Can we also use a cache limit in the in-memory cache?"""
    client = MongitaClientMemory()
    coll = client.db.get_collection('snake_hunter', storageEngine = {'mongitaMemory': {'cache': {'max': 50}}})

    # This should be fine.
    coll.insert_many(LONG_TEST_DOCS[:25])
    assert len(coll.database._engine._cache[coll.full_name]) == 25

    # And this.
    coll.insert_many(LONG_TEST_DOCS[:25])
    assert len(coll.database._engine._cache[coll.full_name]) == 50

    # But now we should be in trouble
    with pytest.raises(MongitaError):
        coll.insert_many(LONG_TEST_DOCS[:25])

    assert len(coll.database._engine._cache[coll.full_name]) == 50