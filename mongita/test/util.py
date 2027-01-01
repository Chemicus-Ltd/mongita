"""Utilities and other helpers for tests."""
import random
from datetime import datetime
import pytest
import sys
import tarfile
from pathlib import Path

from mongita import MongitaClientDisk, MongitaClientMemory
from mongita.compression import get_compression
class MongitaClientCompressedDisk(MongitaClientDisk):
    """A disk engine used for testing that uses data compression."""
    pass

# Fix random seed for repeatability.
random.seed(42)

TEST_DOCS = [
    {
        'name': 'Meercat',
        'family': 'Herpestidae',
        'kingdom': 'mammal',
        'spotted': datetime(1994, 4, 23),
        'weight': 0.75,
        'val': random.random(),
        'continents': ['AF'],
        'attrs': {
            'colors': ['brown'],
            'species': 'Suricata suricatta',
            'dimensions': {
                'height': 0.2,
                'width': 0.09,
                'length': 0.25
            },
            'relatives': [
                {'name': 'Indian grey mongoose', 'family': 'Herpestidae'},
                {'name': 'Egyptian mongoose', 'family': 'Herpestidae'},
                {'name': 'Common slender mongoose', 'family': 'Herpestidae'},
                "Some Junk",
                {'name': 'Cape grey mongoose', 'family': 'Herpestidae'},
                {'name': 'Somalian slender mongoose', 'family': 'Herpestidae'},
                {'name': 'Angolan slender mongoose', 'family': 'Herpestidae'},
            ]
        }
    },
    {
        'name': 'Indian grey mongoose',
        'family': 'Herpestidae',
        'kingdom': 'mammal',
        'spotted': datetime(2003, 12, 1),
        'weight': 1.4,
        'val': random.random(),
        'continents': ['EA'],
        'attrs': {
            'colors': ['grey'],
            'species': 'Herpestes edwardsii'
        }
    },
    {
        'name': 'Honey Badger',
        'family': 'Mustelidae',
        'kingdom': 'mammal',
        'spotted': datetime(1987, 2, 13),
        'weight': 10.0,
        'val': random.random(),
        'continents': ['EA', 'AF'],
        'attrs': {
            'colors': ['grey', 'black'],
            'species': 'Mellivora capensis'
        }
    },
    {
        'name': 'King Cobra',
        'family': 'Elapidae',
        'kingdom': 'reptile',
        'spotted': datetime(1997, 2, 22),
        'weight': 6.0,
        'val': random.random(),
        'continents': ['EA'],
        'attrs': {
            'colors': ['black', 'grey'],
            'species': 'Ophiophagus hannah'
        }
    },
    {
        'name': 'Secretarybird',
        'family': 'Sagittariidae',
        'kingdom': 'bird',
        'spotted': datetime(1992, 7, 3),
        'weight': 4.0,
        'val': random.random(),
        'continents': ['AF'],
        'attrs': {
            'colors': ['white', 'black'],
            'species': 'Sagittarius serpentarius'
        }
    },
    {
        'name': 'Human',
        'family': 'Hominidae',
        'kingdom': 'mammal',
        'spotted': datetime(2021, 3, 25),
        'weight': 70.0,
        'val': random.random(),
        'continents': ['NA', 'SA', 'EA', 'AF'],
        'attrs': {
            'colors': 'brown',
            'species': 'Homo sapien'
        }
    },
    {
        'name': 'Placeholder',
        'spotted': datetime(2021, 3, 25),
    },
    {
        'name': 'Placeholder2',
        'spotted': datetime(2021, 3, 25),
        'weight': 'catweight',
        'kingdom': 'cat',
    },
]


# Fixtures and setup functions.
@pytest.fixture
def mongita_test_dir(tmpdir):
    return tmpdir

def get_client(client_class, pth, coll_options = None, get_coll = True):
    if isinstance(client_class, tuple):
        client_class, coll_options = client_class
    
    if client_class == MongitaClientMemory:
        client = client_class()
    else:
        client = client_class(pth)

    if coll_options is not None and (
        get_compression(coll_options, 'body') == 'zstd' or 
        get_compression(coll_options, 'index') == 'zstd'
    ) and sys.version_info < (3, 14):
        pytest.skip("zstd is not available before Python 3.14")

    if coll_options:
        client.db.get_collection('snake_hunter', storageEngine = {'mongitaDisk': coll_options})

    if get_coll:
        coll = client.db.snake_hunter
    else:
        coll = None
    
    return client, coll

@pytest.fixture
def empty_database(request, mongita_test_dir):
    client, coll = get_client(request.param, mongita_test_dir)
    assert coll.count_documents({}) == 0
    yield client, coll

    client.close()

@pytest.fixture
def single_database(request, mongita_test_dir):
    client, coll = get_client(request.param, mongita_test_dir)
    ior = coll.insert_one(TEST_DOCS[0])
    assert '_id' not in TEST_DOCS[0]
    yield client, coll, ior

    client.close()

@pytest.fixture
def multi_database(request, mongita_test_dir):
    client, coll = get_client(request.param, mongita_test_dir)
    imr = coll.insert_many(TEST_DOCS)
    assert not any(['_id' in d for d in TEST_DOCS])
    yield client, coll, imr

    client.close()

@pytest.fixture
def existing_database(request, mongita_test_dir):
    # Unpack the DB to our active location.
    db_archive = request.param

    with tarfile.open(db_archive, "r") as tar:
        tar.extractall(mongita_test_dir)

    client = MongitaClientDisk(mongita_test_dir)
    coll = client.db.snake_hunter

    yield client, coll
    client.close()


CLIENTS = [
    MongitaClientMemory,
    MongitaClientDisk,
    (MongitaClientCompressedDisk, {
        'cache': {
            'max': 0
        }
    })
]

# Add compressed clients.
CLIENTS += [
    (
        MongitaClientCompressedDisk,
        {
            'compression': {
                'index': {'alg': index, 'level': None} if index is not None else None,
                'body': {'alg': body, 'level': None} if body is not None else None
            }
        }
    ) for [index, body] in [
        # Zlib.
        ['zlib', 'zlib'],
        [None, 'zlib'],
        ['zlib', None],
        # bz2
        ['bz2', 'bz2'],
        [None, 'bz2'],
        ['bz2', None],
        # zstd
        ['zstd', 'zstd'],
        [None, 'zstd'],
        ['zstd', None],
        # 
        ['lzma', 'lzma'],
        [None, 'lzma'],
        ['lzma', None],
    ]
]

LEGACY_DBS = list((Path(__file__).parent / 'data/legacy').glob('*.tar.gz'))
