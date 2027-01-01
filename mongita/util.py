"General Mongita utilities that don't have anywhere else to live"

import copy
import datetime
import bson

PRIMITIVES = (int, str, float, bool, type(None), complex)


def deepcopy(value):
    """
    A deep copying function.

    mongita.util.deepcopy() is optimised for speed and the specific use cases of mongita;
    it may not be as robust as copy.deepcopy() for other use cases.
    """
    if isinstance(value, list):
        new_value = [deepcopy(item) if not isinstance(item, PRIMITIVES) else item for item in value]

    elif isinstance(value, dict):
        new_value = {key: deepcopy(item) if not isinstance(item, PRIMITIVES) else item for key, item in value.items()}

    elif isinstance(value, (datetime.date, datetime.datetime)):
        # Immutable
        new_value = value

    elif isinstance(value, bson.ObjectId):
        new_value = bson.ObjectId(value)

    elif not isinstance(value, PRIMITIVES):
        new_value = copy.deepcopy(value)
        #raise Exception("{}: {}".format(type(value), value))

    else:
        new_value = value

    return new_value