"""Code for handling and storing metadata"""

import bson
import zlib
import sortedcontainers
from typing import Union, Literal
from typing_extensions import TypedDict


class Collection_metadata(TypedDict):
    """Typing for collection metadata"""
    indexes: dict
    "Indices of this collection."
    _id: str
    "Unique ID of this collection."
    class Options(TypedDict):
        class Compression(TypedDict):
            index: Union[Literal['zlib'],None]
            "Compression for all indexes. We may offer per-index compression in the future."
            block: Union[Literal['zlib'],None]
            "Compression for the main DB engine."

        compression: Compression
        "Compression options."

    options: Options
    "Options specific to this collection."


_DEFAULT_COLLECTION_METADATA: Collection_metadata = {
    'options': {
        'compression': {
            'index': None,
            'block': None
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
                    self['indexes'] = zlib.compress(bson.encode(self['indexes']))
                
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
                self['indexes'] = bson.decode(zlib.decompress(self['indexes']))

            for idx_key in self['indexes'].keys():                
                idx = list(map(lambda tup: (tuple(tup[0]), set(tup[1])),
                               self['indexes'][idx_key]['idx']))
                self['indexes'][idx_key]['idx'] = sortedcontainers.SortedDict(idx)

            