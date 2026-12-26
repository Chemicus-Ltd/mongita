from typing import Literal, Generator
import copy

from .errors import MongitaError

class Projection:
    """A class that only returns certain fields from a dict"""

    projection: dict
    """The projection map"""
    projection_type: Literal["inclusive", "exclusive"]
    """The type of projection (do we exclude or include fields by default)"""
    include_id: bool
    """Is the _id field to be returned?"""


    def __init__(self, projection: dict | Projection):
        self.projection = projection.projection if isinstance(projection, type(self)) else self.unpack_dot_projection(copy.deepcopy(projection))

        # Is this an inclusive or exclusive projection?
        self.projection_type = "exclusive"
        self.include_id = True
        for key, value in self.deep_iter(projection):
            # TODO: Should we allow other non-truthy values?
            if value != 0:
                self.projection_type = "inclusive"

            elif key != "_id" and self.projection_type == "inclusive":
                raise MongitaError("Projections cannot contain both inclusive (1) and exclusive (0) operators")
        
        if "_id" in projection:
            self.include_id = True if projection['_id'] == 1 else False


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
            if isinstance(_projection.get(key, None), dict):
                self._project_inclusive(doc.get(key, {}), _projection =_projection[key])
                continue

            try:
                if key not in _projection:
                    del doc[key]

            except KeyError:
                pass

        if _id and self.include_id:
            doc['_id'] = _id
        return doc

    def _project_exclusive(self, doc: dict, *, _projection: dict = None) -> dict:
        """
        Apply this projection to a document, removing specific fields.

        The doc is modified in place.
        """
        _projection = _projection or self.projection
        for key in _projection.keys():
            if isinstance(_projection[key], dict):
                self._project_exclusive(doc.get(key, {}), _projection = _projection[key])
                continue

            try:
                del doc[key]

            except KeyError:
                pass

        return doc


    @classmethod
    def deep_iter(self, doc, _key = None) -> Generator[tuple[str, dict]]:
        """
        Recursively iterate through all the nested keys of a dict
        """
        for key in doc:
            if isinstance(doc[key], dict):
                yield from self.deep_iter(doc[key], key)

            else:
                yield (key if not _key else "{}.{}".format(_key, key)), doc[key]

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

            if isinstance(value, dict):
                self.unpack_dot_projection(value)

        return projection
                



            
