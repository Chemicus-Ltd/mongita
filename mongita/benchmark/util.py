import random
import coolname
import bson
import lorem
from datetime import datetime
import json
from bson import json_util

NOW_TS = int(datetime.now().timestamp())


def get_doc(index):
    random.seed(index)
    return {
        '_id': str(bson.ObjectId()),
        'name': coolname.generate_slug(),
        'dt': datetime.fromtimestamp(random.randint(0, NOW_TS)),
        'count': random.randint(0, 5000),
        'city': random.choice(('Philly', 'Santa Fe', 'Reno')),
        'content': ' '.join(lorem.paragraph() for _ in range(3)),
        'percent': random.random(),
        'dict': {
            'name': coolname.generate_slug(),
            'count': random.randint(0, 5000),
            'elements': ['a', 'b', 'c'],
        },
    }


def get_docs(cnt):
    return [get_doc(index) for index in range(cnt)]


def _to_sqlite_row(doc):
    doc['_id'] = str(doc['_id'])
    return (doc['_id'], doc['name'], doc['dt'], doc['count'], doc['city'],
            doc['content'], doc['percent'],
            json.dumps(doc['dict'], default=json_util.default))


def _to_sqlite_row_json(doc):
    doc['_id'] = str(doc['_id'])
    return (doc['_id'], json.dumps(doc['dict'], default=json_util.default))