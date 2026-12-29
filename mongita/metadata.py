"""Code for handling and storing metadata"""

import bson
import sortedcontainers
from typing import Union, Literal
from typing_extensions import TypedDict


from .compression import Compression_options, compress, decompress

class Collection_options(TypedDict):
    """Options for a collection."""
    class Compression(TypedDict):
        index: Union[Compression_options,None]
        "Compression for all indexes. We may offer per-index compression in the future."
        body: Union[Compression_options,None]
        "Compression for the main DB engine."

    compression: Compression
    "Compression options."

class Collection_metadata(TypedDict):
    """Typing for collection metadata"""
    indexes: dict
    "Indices of this collection."
    _id: str
    "Unique ID of this collection."
    options: Collection_options
    "Options specific to this collection."


_DEFAULT_COLLECTION_METADATA: Collection_metadata = {
    'options': {
        'compression': {
            'index': None,
            'body': None
        }
    },
    'indexes': {},
    '_id': str(bson.ObjectId()),
}


class MetaStorageObject(dict):
    """
    Subclass of the dict with some extra handling for metadata.
    Specifically, indexes need extra steps to fully encode / decode.

    Note that MetaStorageObject is used for metadata of various types (DB, collection etc.)
    """

    def __init__(self, doc):
        super().__init__(doc)

    def to_storage(self, as_bson=False):
        """
        Makes sure that the SortedDict indexes are bson-compatible
        """
        if as_bson:
            if 'indexes' in self:
                # Are we using compression?
                compression = self.get('options',{}).get('compression', {}).get('index', None)
                swap = {}
                self_indexes = self['indexes']

                for idx_key in self_indexes.keys():
                    swap[idx_key] = self_indexes[idx_key]['idx']
                    idx = map(lambda tup: (tup[0], list(tup[1])),
                              self_indexes[idx_key]['idx'].items())
                    self_indexes[idx_key]['idx'] = list(idx)

                
                if compression:
                    self['indexes'] = compress(bson.encode(self['indexes']), compression)
                
                ret = bson.encode(self)

                # Undo transformations.
                self['indexes'] = self_indexes
                for idx_key, idx in swap.items():
                    self_indexes[idx_key]['idx'] = idx
                return ret
            
            return bson.encode(self)
        
        return self

    @staticmethod
    def from_storage(obj, from_bson=False):
        if from_bson:
            doc = bson.decode(obj)
            so = MetaStorageObject(doc)
            so.decode_indexes()
            return so
        return obj

    def decode_indexes(self):
        """
        Changes the encoded indexes to SortedDicts
        """
        if 'indexes' in self:

            # Are we using compression?
            compression = self.get('options',{}).get('compression', {}).get('index', None)
            if compression:
                self['indexes'] = bson.decode(decompress(self['indexes'], compression))

            for idx_key in self['indexes'].keys():                
                idx = list(map(lambda tup: (tuple(tup[0]), set(tup[1])),
                               self['indexes'][idx_key]['idx']))
                self['indexes'][idx_key]['idx'] = sortedcontainers.SortedDict(idx)


def merge_metadata(old: Collection_metadata, new: Collection_metadata) -> Collection_metadata:
    """"""
    for key, new_value in new.items():
        old_value = old.get(key, {})
        if isinstance(new_value, dict) and isinstance(old_value, dict):
            old[key] = merge_metadata(old_value, new_value)
            continue
            
        old[key] = new_value

    return old
