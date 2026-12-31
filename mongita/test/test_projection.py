import pytest

from mongita.errors import MongitaError, MongitaNotImplementedError
from mongita.test.util import TEST_DOCS, CLIENTS, empty_database, single_database, multi_database, mongita_test_dir



def find_doc(coll, find_func, query, projection):
    if find_func == 'find':
        doc = list(getattr(coll, find_func)(
            query,
            projection = projection
        ))[0]

    else:
        doc = getattr(coll, find_func)(
            query,
            projection = projection
        )

    return doc


@pytest.mark.parametrize('multi_database', CLIENTS, indirect=True)
@pytest.mark.parametrize('find_func', ['find', 'find_one'])
def test_no_mixed(multi_database, find_func):
    """Make sure that we don't allow both inclusive and exclusive statements at the same time."""
    client, coll, imr = multi_database

    with pytest.raises(MongitaError):
        doc = find_doc(
            coll,
            find_func,
            {'name': TEST_DOCS[0]['name']},
            # What would we like back from the DB?
            {'name': 1, 'attrs': 0}
        )


@pytest.mark.parametrize('multi_database', CLIENTS, indirect=True)
@pytest.mark.parametrize('find_func', ['find', 'find_one'])
def test_inclusive(multi_database, find_func):
    """"""
    client, coll, imr = multi_database

    doc = find_doc(
        coll,
        find_func,
        {'name': TEST_DOCS[0]['name']},
        # What would we like back from the DB?
        {'name': 1, 'attrs': 1}
    )

    # Do we get only what we asked for (and _id, which is included by default.)
    assert set(doc.keys()) == {'_id', 'name', 'attrs'}
    assert doc['name'] == TEST_DOCS[0]['name']


@pytest.mark.parametrize('multi_database', CLIENTS, indirect=True)
@pytest.mark.parametrize('find_func', ['find', 'find_one'])
def test_inclusive_no_id(multi_database, find_func):
    """"""
    client, coll, imr = multi_database

    doc = find_doc(
        coll,
        find_func,
        {'name': TEST_DOCS[0]['name']},
        # What would we like back from the DB?
        {'name': 1, '_id': 0}
    )

    # Do we get only what we asked for (and _id, which is included by default.)
    assert set(doc.keys()) == {'_id', 'name'}
    assert doc['name'] == TEST_DOCS[0]['name']


@pytest.mark.parametrize('multi_database', CLIENTS, indirect=True)
@pytest.mark.parametrize('find_func', ['find', 'find_one'])
def test_inclusive_id(multi_database, find_func):
    """"""
    client, coll, imr = multi_database

    doc = find_doc(
        coll,
        find_func,
        {'name': TEST_DOCS[0]['name']},
        # What would we like back from the DB?
        {'_id': 1}
    )

    # Do we get only what we asked for?
    assert set(doc.keys()) == {'_id'}


@pytest.mark.parametrize('multi_database', CLIENTS, indirect=True)
@pytest.mark.parametrize('find_func', ['find', 'find_one'])
@pytest.mark.parametrize('projection', [
    {
        'name': 1,
        'attrs': {
            'species': 1,
            'dimensions.height': 1,
            'relatives': {
                'family': 1
            }
        },
    },
    {
        'name': 1,
        'attrs.species': 1,
        'attrs.dimensions': {
            'height': 1
        },
        'attrs.relatives.family': 1
    }
], ids = ["nested", "dot"])
def test_inclusive_nest(multi_database, find_func, projection):
    """"""
    client, coll, imr = multi_database

    doc = find_doc(
        coll,
        find_func,
        {'name': TEST_DOCS[0]['name']},
        # What would we like back from the DB?
        projection
    )

    # Do we get only what we asked for (and _id, which is included by default.)
    assert set(doc.keys()) == {'_id', 'name', 'attrs'}
    assert doc['name'] == TEST_DOCS[0]['name']
    assert doc['attrs'] != TEST_DOCS[0]['attrs']
    assert doc['attrs']['species'] == TEST_DOCS[0]['attrs']['species']
    assert doc['attrs']['dimensions']['height'] == TEST_DOCS[0]['attrs']['dimensions']['height']
    # Doc(s) in list.
    assert len(doc['attrs']['relatives']) == len(TEST_DOCS[0]['attrs']['relatives']) -1
    assert set(doc['attrs']['relatives'][0].keys()) == {'family'}


@pytest.mark.parametrize('multi_database', CLIENTS, indirect=True)
@pytest.mark.parametrize('find_func', ['find', 'find_one'])
def test_inclusive_list(multi_database, find_func):
    """"""
    client, coll, imr = multi_database

    doc = find_doc(
        coll,
        find_func,
        {'name': TEST_DOCS[0]['name']},
        # What would we like back from the DB?
        {
            'name': 1,
            'attrs': {
                'relatives': 1
            }
        }
    )

    # Do we get only what we asked for (and _id, which is included by default.)
    assert set(doc.keys()) == {'_id', 'name', 'attrs'}
    assert doc['name'] == TEST_DOCS[0]['name']
    assert doc['attrs'] != TEST_DOCS[0]['attrs']
    # Doc(s) in list.
    assert doc['attrs']['relatives'] == TEST_DOCS[0]['attrs']['relatives']


@pytest.mark.parametrize('multi_database', CLIENTS, indirect=True)
@pytest.mark.parametrize('find_func', ['find', 'find_one'])
@pytest.mark.parametrize('projection, slice', [
    [{
        'name': 1,
        'attrs.relatives': {
            '$slice': 1
        }
    }, (0,1)],
    [{
        'name': 1,
        'attrs.relatives': {
            '$slice': -1
        }
    }, (-1, None)],
    [{
        'name': 1,
        'attrs.relatives': {
            '$slice': [0,2]
        }
    }, (0,2)],
    [{
        'name': 1,
        'attrs.relatives': {
            '$slice': [-2,2]
        }
    }, (-2, None)],
    [{
        'name': 1,
        'attrs.relatives': {
            '$slice': [1, 4]
        }
    }, (1, 5)],
], ids = ["first", "last", "first two", "last two", "middle four"])
def test_inclusive_slice(multi_database, find_func, projection, slice):
    """"""
    client, coll, imr = multi_database

    doc = find_doc(
        coll,
        find_func,
        {'name': TEST_DOCS[0]['name']},
        # What would we like back from the DB?
        projection
    )

    assert set(doc.keys()) == {'_id', 'name', 'attrs'}
    assert doc['name'] == TEST_DOCS[0]['name']
    assert 'colors' not in doc['attrs']
    assert doc['attrs']['relatives'] == TEST_DOCS[0]['attrs']['relatives'][slice[0]:slice[1]]
    assert set(doc['attrs']['relatives'][0].keys()) == {'name', 'family'}


@pytest.mark.parametrize('multi_database', CLIENTS, indirect=True)
@pytest.mark.parametrize('find_func', ['find', 'find_one'])
def test_inclusive_slice_and_field(multi_database, find_func):
    """
    Can we slice from an array and limit the returned fields from embedded docs?

    Note that MongoDB explicitly disallows this in modern versions, but our
    backend supports it automatically and there's no reason to disallow atm.
    """
    client, coll, imr = multi_database
    
    doc = find_doc(
        coll,
        find_func,
        {'name': TEST_DOCS[0]['name']},
        # What would we like back from the DB?
        {
            'name': 1,
            'attrs.relatives': {
                '$slice': 1,
                'name': 1
            }
        }
    )

    # Do we get only what we asked for (and _id, which is included by default.)
    assert set(doc.keys()) == {'_id', 'name', 'attrs'}
    assert len(doc['attrs']['relatives']) == 1
    assert set(doc['attrs']['relatives'][0].keys()) == {'name'}


@pytest.mark.parametrize('multi_database', CLIENTS, indirect=True)
@pytest.mark.parametrize('find_func', ['find', 'find_one'])
def test_exclusive(multi_database, find_func):
    """"""
    client, coll, imr = multi_database

    doc = find_doc(
        coll,
        find_func,
        {'name': TEST_DOCS[0]['name']},
        # What would we not like back from the DB?
        {
            'kingdom': 0,
            # This doesn't exist, but we don't want it anyway.
            'MADE_UP': 0
        }
    )

    # Do we get only what we asked for (and _id, which is included by default.)
    assert set(doc.keys()) == {'_id', *[key for key in TEST_DOCS[0].keys() if key != "kingdom"]}


@pytest.mark.parametrize('multi_database', CLIENTS, indirect=True)
@pytest.mark.parametrize('find_func', ['find', 'find_one'])
def test_exclusive_id(multi_database, find_func):
    """"""
    client, coll, imr = multi_database

    doc = find_doc(
        coll,
        find_func,
        {'name': TEST_DOCS[0]['name']},
        # What would we like back from the DB?
        {'_id': 0}
    )

    # Do we get only what we asked for?
    assert doc == TEST_DOCS[0]


@pytest.mark.parametrize('multi_database', CLIENTS, indirect=True)
@pytest.mark.parametrize('find_func', ['find', 'find_one'])
@pytest.mark.parametrize('projection', [
    {
        'kingdom': 0,
        'attrs': {
            'species': 0,
            'dimensions.height': 0,
            'relatives':{
                'name': 0
            }
        }
    },
    {
        'kingdom': 0,
        'attrs.species': 0,
        'attrs.dimensions': {
            'height': 0
        },
        'attrs.relatives.name': 0
    }
], ids = ["nested", "dot"])
def test_exclusive_nest(multi_database, find_func, projection):
    """"""
    client, coll, imr = multi_database

    doc = find_doc(
        coll,
        find_func,
        {'name': TEST_DOCS[0]['name']},
        projection
    )

    # Do we get only what we asked for (and _id, which is included by default.)
    assert set(doc.keys()) == {'_id', *[key for key in TEST_DOCS[0].keys() if key != "kingdom"]}
    assert doc['attrs'] != TEST_DOCS[0]['attrs']
    assert doc['attrs']['colors'] == TEST_DOCS[0]['attrs']['colors']
    assert 'species' not in doc['attrs']
    # Nested dict.
    assert 'height' not in doc['attrs']['dimensions']
    assert 'length' in doc['attrs']['dimensions']
    assert 'width' in doc['attrs']['dimensions']
    # Doc(s) in list.
    assert len(doc['attrs']['relatives']) == len(TEST_DOCS[0]['attrs']['relatives'])
    assert set(doc['attrs']['relatives'][0].keys()) == {*[key for key in TEST_DOCS[0]['attrs']['relatives'][0].keys() if key != "name"]}


@pytest.mark.parametrize('multi_database', CLIENTS, indirect=True)
@pytest.mark.parametrize('find_func', ['find', 'find_one'])
def test_exclusive_list(multi_database, find_func):
    """"""
    client, coll, imr = multi_database

    doc = find_doc(
        coll,
        find_func,
        {'name': TEST_DOCS[0]['name']},
        # What would we like back from the DB?
        {
            'kingdom': 0,
            'attrs': {
                'relatives': 0
            }
        }
    )

    # Do we get only what we asked for (and _id, which is included by default.)
    assert set(doc.keys()) == {'_id', *[key for key in TEST_DOCS[0].keys() if key != "kingdom"]}
    assert doc['name'] == TEST_DOCS[0]['name']
    assert doc['attrs'] != TEST_DOCS[0]['attrs']
    # Doc(s) in list.
    assert 'relatives' not in doc['attrs']


@pytest.mark.parametrize('multi_database', CLIENTS, indirect=True)
@pytest.mark.parametrize('find_func', ['find', 'find_one'])
@pytest.mark.parametrize('projection, slice', [
    [{
        'kingdom': 0,
        'attrs.relatives': {
            '$slice': 1
        }
    }, (0,1)],
    [{
        'kingdom': 0,
        'attrs.relatives': {
            '$slice': -1
        }
    }, (-1, None)],
    [{
        'kingdom': 0,
        'attrs.relatives': {
            '$slice': [0,2]
        }
    }, (0,2)],
    [{
        'kingdom': 0,
        'attrs.relatives': {
            '$slice': [-2,2]
        }
    }, (-2, None)],
    [{
        'kingdom': 0,
        'attrs.relatives': {
            '$slice': [1, 4]
        }
    }, (1, 5)],
], ids = ["first", "last", "first two", "last two", "middle four"])
def test_exclusive_slice(multi_database, find_func, projection, slice):
    """
    Can we project with a slice while also ignoring certain fields.
    """
    client, coll, imr = multi_database

    doc = find_doc(
        coll,
        find_func,
        {'name': TEST_DOCS[0]['name']},
        # What would we like back from the DB?
        projection
    )

    # Do we get only what we asked for (and _id, which is included by default.)
    assert set(doc.keys()) == {'_id', *[key for key in TEST_DOCS[0].keys() if key != "kingdom"]}
    assert doc['name'] == TEST_DOCS[0]['name']
    assert doc['attrs'] != TEST_DOCS[0]['attrs']
    # Doc(s) in list.
    assert set(doc['attrs'].keys()) == {key for key in TEST_DOCS[0]['attrs'].keys()}

    assert doc['attrs']['relatives'] == TEST_DOCS[0]['attrs']['relatives'][slice[0]:slice[1]]
    assert set(doc['attrs']['relatives'][0].keys()) == {'name', 'family'}


@pytest.mark.parametrize('multi_database', CLIENTS, indirect=True)
@pytest.mark.parametrize('find_func', ['find', 'find_one'])
def test_exclusive_slice_and_field(multi_database, find_func):
    """
    Can we slice from an array and limit the returned fields from embedded docs?

    Note that MongoDB explicitly disallows this in modern versions, but our
    backend supports it automatically and there's no reason to disallow atm.
    """
    client, coll, imr = multi_database
    
    doc = find_doc(
        coll,
        find_func,
        {'name': TEST_DOCS[0]['name']},
        # What would we like back from the DB?
        {
            'kingdom': 0,
            'attrs.relatives': {
                '$slice': 1,
                'name': 0
            }
        }
    )

    # Do we get only what we asked for (and _id, which is included by default.)
    assert set(doc.keys()) == {'_id', *[key for key in TEST_DOCS[0].keys() if key != "kingdom"]}
    assert len(doc['attrs']['relatives']) == 1
    assert set(doc['attrs']['relatives'][0].keys()) == {'family'}


@pytest.mark.parametrize('multi_database', CLIENTS, indirect=True)
@pytest.mark.parametrize('find_func', ['find', 'find_one'])
def test_no_elemmatch(multi_database, find_func):
    """"""
    client, coll, imr = multi_database

    with pytest.raises(MongitaNotImplementedError):
        doc = find_doc(
            coll,
            find_func,
            {'name': TEST_DOCS[0]['name']},
            # What would we like back from the DB?
            {
                'kingdom': 0,
                'attrs.relatives': {
                    '$elemMatch': {
                        'name': TEST_DOCS[0]['attrs']['relatives'][0]['name']
                    }
                }
            }
        )


@pytest.mark.parametrize('multi_database', CLIENTS, indirect=True)
@pytest.mark.parametrize('find_func', ['find', 'find_one'])
def test_no_positional(multi_database, find_func):
    """"""
    client, coll, imr = multi_database

    with pytest.raises(MongitaNotImplementedError):
        doc = find_doc(
            coll,
            find_func,
            {'name': TEST_DOCS[0]['name']},
            # What would we like back from the DB?
            {
                'kingdom': 0,
                'attrs.relatives': {
                    '$': 1
                }
            }
        )