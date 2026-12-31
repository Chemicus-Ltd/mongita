import pytest

from mongita.test.util import LEGACY_DBS, existing_database, mongita_test_dir, TEST_DOCS


@pytest.mark.parametrize('existing_database', LEGACY_DBS, indirect=True, ids = [file.name for file in LEGACY_DBS])
def test_legacy_db(existing_database):
    """"""
    client, coll = existing_database

    # Check our collection exists.
    assert coll.name in client.db.list_collection_names()

    # Make sure we have some docs.
    assert coll.count_documents({})

    # Can we fetch a doc.
    assert len(list(coll.find({'name': 'Meercat'}))) == 1

    # Can we insert a new doc.
    coll.insert_one(TEST_DOCS[0])

    # And can we now get it.
    assert len(list(coll.find({'name': 'Meercat'}))) == 2
