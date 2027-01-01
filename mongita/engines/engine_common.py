import abc

from ..metadata import MongitaOptions, get_option, set_option
from ..errors import MongitaError, MongitaNotImplementedError, OperationFailure


class CollectionCache(dict):
    """
    A dictionary that can only store a limited number of items.
    
    Once the given limit has been exceeded, the oldest (last accessed/inserted) will be removed.
    """
    
    def __init__(self, *args, max_len: int = None, max_size: int = None, raise_on_limit = False, **kwargs):
        self.max_len = max_len
        self.max_size = max_size
        self.raise_on_limit = raise_on_limit
        super().__init__(*args, **kwargs)

    @classmethod
    def from_current(self, current: dict = None, max_len: int = None, max_size: int = None, raise_on_limit = None):
        """"""
        if max_len is None and max_size is None:
            # No limit, a dict will do fine.
            new_cache = dict(current) if current else {}
        
        elif max_len is not None and max_len < 0:
            raise MongitaError("cache size options cannot be negative")

        elif max_size is not None and max_size < 0:
            raise MongitaError("cache size options cannot be negative")
        
        elif max_size:
            raise MongitaNotImplementedError("'mongitaDisk.cache.size' is not implemented yet")

        elif isinstance(current, self):
            # Just adjust.
            current.max_size = max_size
            current.max_len = max_len
            if raise_on_limit is not None:
                current.raise_on_limit = raise_on_limit
            current.trim()
            new_cache = current
        
        else:
            new_cache = self(current if current else {}, max_len=max_len, max_size=max_size, raise_on_limit=raise_on_limit)

        return new_cache
        
    def __getitem__(self, key):
        value = super().__getitem__(key)
        
        # Move the item to the front of the cache.
        del(self[key])
        super().__setitem__(key, value)
        return value
        
    def __setitem__(self, key, value):
        # Always insert at the end.
        self.pop(key, None)
        # Trim now so we don't go over if we're already at max.
        self.trim(1)
        super().__setitem__(key, value)

    def trim(self, extra: int = 0):
        """
        Reduce the size of the cache.
        """
        if self.max_len is not None:
            if (len(self) + extra) > self.max_len:
                if self.raise_on_limit:
                    raise OperationFailure("Cannot insert doc; the internal memory cache is full")

                # We've grown too large, shrink back down.
                while (len(self) * 1.1) > self.max_len and len(self) > 0:
                    del self[next(iter(self))]


class EngineCache(dict):

    _engine: "Engine"

    def __init__(self, *args, engine: "Engine", raise_on_limit = False, **kwargs):
        self._engine = engine
        self.raise_on_limit = raise_on_limit
        super().__init__(*args, **kwargs)

    def __missing__(self, key):
        """
        """
        # No cache for this collection yet, create one.
        # First, fetch collection metadata so we can decide on cache size (if appropriate).
        metadata = self._engine.get_metadata(key)

        max_len = get_option(metadata, 'options', 'cache', 'max')
        max_size = get_option(metadata, 'options', 'cache', 'size')

        new_cache = CollectionCache.from_current(max_len=max_len, max_size=max_size, raise_on_limit=self.raise_on_limit)

        self[key] = new_cache
        return new_cache


class Engine(abc.ABC):

    OPTIONS_KEY: str
    "What are the options for this engine called?"

    @abc.abstractmethod
    def put_doc(self, location, doc, generation=None):
        """
        :param location Location: Location obj
        :param doc dict: document as a dict
        :param generation int: document generation.
        :rtype: bool

        Given a location, upload a doc to that location.
        If a generation was provided, check that the generation is newer
        than the storage generation before uploading
        Returns boolean indicating success
        """

    @abc.abstractmethod
    def get_doc(self, collection, doc_id, *, shallow = True):
        """
        :param location Location: Location obj
        :rtype: dict

        Given a location, download a doc
        If the doc doesn't exist, return None
        """

    @abc.abstractmethod
    def doc_exists(self, location):
        """
        :param location Location: Location obj
        :rtype: bool

        Given a location, return True if the object exists and False otherwise
        """

    @abc.abstractmethod
    def list_ids(self, collection_location, limit=None):
        """
        :param collection_location Location: Location obj|
        :param limit int:
        :rtype: list[str]

        Given a Location without an _id, return a list of _ids.
        """

    @abc.abstractmethod
    def delete_doc(self, location):
        """
        :param location Location: Location obj
        :rtype: bool

        Given a location, delete the document. Return True if found and deleted.
        """

    @abc.abstractmethod
    def delete_dir(self, location):
        """
        :param location Location: Location obj
        :rtype: bool

        Given a location, delete the directory. Return True if found and deleted.
        """

    @abc.abstractmethod
    def create_path(self, location):
        """
        :param location Location: Location obj
        :rtype: bool

        Prepare a path. Only used by local_engine
        """

    def update_metadata_options(self, collection: str, options: MongitaOptions):
            """
            Update the metadata options of a collection (if possible).
            
            Note that not all metadata options can be updated, any that cannot will be silently ignored.
            """
            cur_metadata = self.get_metadata(collection) or {}
    
            # Only fetch options that are safe to change.
            for safe_option in [
                # Compression level only impacts writes (it is determined automatically in reads).
                ['compression', 'index', 'level'],
                ['compression', 'body', 'level'],
                # No impact on stored files.
                ['cache', 'max'],
                ['cache', 'size']
            ]:
                new_val = get_option(options, *safe_option, default = "NULL")
                if new_val != "NULL":
                    set_option(cur_metadata, new_val, 'options', *safe_option)
    
            # Update our cache.
            if collection in self._cache:
                self._cache[collection] = CollectionCache.from_current(
                    self._cache[collection],
                    max_len = get_option(options, 'cache', 'max'),
                    max_size = get_option(options, 'cache', 'size'),
                )
    
            self.put_metadata(collection, cur_metadata)

    @abc.abstractmethod
    def put_metadata(self, location, doc):
        """
        :param location Location: Location obj
        :param doc dict:
        :rtype: bool

        Upload a metadata doc. Metadata is different because of how indexes
        are stored.
        """

    @abc.abstractmethod
    def get_metadata(self, location):
        """
        :param location Location: Location obj
        :rtype: dict

        Download a metadata doc. Metadata is different because of how indexes
        are stored.
        """

    @abc.abstractmethod
    def close(self):
        """
        Delete all local cache to free memory
        """

    def find_one_id(self, prefix):
        """
        :param prefix Location: Location obj
        :param limit int:
        :rtype Location|None

        Convenience method for finding a single object given the prefix.
        Returns a Location if an object exists, otherwise, None
        """

        objs = self.list_ids(prefix, 1)
        if objs:
            return objs[0]
