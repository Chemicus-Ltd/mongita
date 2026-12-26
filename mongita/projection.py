from typing import Literal, Iterator, Union
import copy

from .errors import MongitaError, MongitaNotImplementedError

_SUPPORTED_FILTER_OPERATORS = ["$slice"]

class Projection:
    """A class that only returns certain fields from a dict"""

    projection: dict
    """The projection map"""
    projection_type: Literal["inclusive", "exclusive"]
    """The type of projection (do we exclude or include fields by default)"""
    include_id: bool
    """Is the _id field to be returned?"""


    def __init__(self, projection: Union[dict ,"Projection"]):
        self.projection = projection.projection if isinstance(projection, type(self)) else self.unpack_dot_projection(copy.deepcopy(projection))

        # Is this an inclusive or exclusive projection?
        self.projection_type = "exclusive"
        self.include_id = True
        for key, deep_key, value in self.deep_iter(self.projection):
            if key[0] == "$" and key not in _SUPPORTED_FILTER_OPERATORS:
                raise MongitaNotImplementedError("Mongita does not support the {} projection operator. These projection operators are supported: {}".format(
                    key, _SUPPORTED_FILTER_OPERATORS
                ))

            if isinstance(value, dict):
                continue
            
            if key != "$slice" and value != 0:
                # Inclusive.
                self.projection_type = "inclusive"

            elif key not in ["_id", "$slice"] and self.projection_type == "inclusive":
                raise MongitaError("Projections cannot contain both inclusive (1) and exclusive (0) operators")
        
        if "_id" in self.projection:
            self.include_id = True if self.projection['_id'] == 1 else False


    def project(self, doc: dict) -> dict:
        """
        Apply this projection to a document.

        the doc is modified in place.
        """
        if self.projection_type == "inclusive":
            return self._project_inclusive(doc)

        else:
            return self._project_exclusive(doc)


    def _project_inclusive(self, doc: dict, *, _projection: dict = None) -> dict:
        """
        Apply this projection to a document, only keeping specific fields.

        The doc is modified in place.
        """
        _projection = _projection or self.projection
        _id = doc.get('_id', None)
        for key in list(doc.keys()):
            if isinstance(doc[key], list) and isinstance(_projection.get(key, None), dict):
                # A list of dicts (or other things).
                doc[key] = self._project_inclusive_list(doc[key], _projection =_projection[key])
                continue
                
            elif isinstance(_projection.get(key, None), dict):
                # A dict of dicts (or other things).
                doc[key] = self._project_inclusive(doc.get(key, {}), _projection =_projection[key])
                continue

            try:
                if key not in _projection:
                    del doc[key]

            except KeyError:
                pass

        if _id and self.include_id:
            doc['_id'] = _id
        return doc


    def _project_inclusive_list(self, doc_list: list, *, _projection: dict) -> list:
        """
        Apply this projection to a list which optionally contains more docs.

        This list and docs are modified in place.
        """
        if '$slice' in _projection:
            # Slice first for speed advantages
            _projection = dict(_projection)
            doc_list = self._project_slice(doc_list, *_projection.pop('$slice'))

        if len(_projection) == 0:
            # All done.
            return doc_list
        
        # Walk backwards so we can shrink as we go.
        for index, item in enumerate(reversed(doc_list)):
            # TODO: Support array slicing etc.
            if isinstance(item, dict):
                self._project_inclusive(item, _projection = _projection)

            else:
                # If the item is not a dict, it has no way of matching.
                doc_list.pop(index)

        return doc_list


    def _project_exclusive(self, doc: dict, *, _projection: dict = None) -> dict:
        """
        Apply this projection to a document, removing specific fields.

        The doc is modified in place.
        """
        _projection = _projection or self.projection
        for key in _projection.keys():
            if isinstance(doc.get(key, None), list) and isinstance(_projection[key], dict):
                # A list of dicts (or other things).
                doc[key] = self._project_exclusive_list(doc[key], _projection =_projection[key])
                continue
                            
            elif isinstance(_projection[key], dict):
                doc[key] = self._project_exclusive(doc.get(key, {}), _projection = _projection[key])
                continue

            try:
                del doc[key]

            except KeyError:
                pass

        return doc
    

    def _project_exclusive_list(self, doc_list: list, *, _projection: dict) -> list:
        """
        Apply this projection to a list which optionally contains more docs.

        The list and docs are modified in place.
        """
        if '$slice' in _projection:
            # Slice first for speed advantages
            _projection = dict(_projection)
            doc_list = self._project_slice(doc_list, *_projection.pop('$slice'))

        if len(_projection) == 0:
            # All done.
            return doc_list
        
        for item in doc_list:
            if isinstance(item, dict):
                self._project_exclusive(item, _projection = _projection)

        return doc_list


    def _project_slice(self, doc_list: list, skip: Union[int,None], limit: Union[int,None]) -> list:
        """
        Apply a slice projection to a list which optionally contains more docs.

        The list is NOT modified in place.
        """
        return doc_list[skip:None][:limit]


    @classmethod
    def deep_iter(self, doc, _key = None, _deepkey = None) -> Iterator[tuple[str, list[str], dict]]:
        """
        Recursively iterate through all the nested keys of a dict
        """
        for key in doc:
            deepkey = [key] if not _deepkey else [*_deepkey, key]
            yield key, deepkey, doc[key]

            if isinstance(doc[key], dict):
                yield from self.deep_iter(doc[key], key, deepkey)


    @classmethod
    def unpack_dot_projection(self, projection: dict) -> dict:
        """
        """
        for key, value in list(projection.items()):
            if "." in key:
                left, right = key.split(".", 1)
                projection[left] = projection.get(left, {})
                projection[left][right] = value
                value = projection[left]
                del projection[key]

            if isinstance(value, dict):
                self.unpack_dot_projection(value)

            elif key == "$slice":
                # Process slice.
                # Each slice is made up of a skip and a limit. The skip is optional.
                if isinstance(value, list):
                    skip = value[0]
                    limit = value[1]
        
                elif value > 0:
                    skip = 0
                    limit = value
        
                else:
                    skip = value
                    limit = None
                projection[key] = (skip, limit)

        return projection
    