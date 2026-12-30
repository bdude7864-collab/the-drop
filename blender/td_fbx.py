"""Changes a few numbers in an exported FBX file and leaves everything else in it as it is.

For repairs of shapes whose own scripts need packages that are not installed on this laptop: corners can be moved and their colours
written again, while triangles, UVs and all other corners stay. Runs inside Blender (it uses the reader and writer that come with it).

  root, version, g = td_fbx.read(path)
  V = td_fbx.get(g, b"Vertices", 3)
  td_fbx.put(g, b"Vertices", V)
  td_fbx.write(path, root, version)
"""
import array

import numpy as np
from io_scene_fbx import data_types as t
from io_scene_fbx import encode_bin, parse_fbx

HOW = {t.BOOL: "bool", t.CHAR: "char", t.INT8: "int8", t.INT16: "int16", t.INT32: "int32", t.INT64: "int64", t.FLOAT32: "float32", t.FLOAT64: "float64", t.BYTES: "bytes", t.STRING: "string",
       t.INT32_ARRAY: "int32_array", t.INT64_ARRAY: "int64_array", t.FLOAT32_ARRAY: "float32_array", t.FLOAT64_ARRAY: "float64_array", t.BOOL_ARRAY: "bool_array", t.BYTE_ARRAY: "byte_array"}


def kid(e, *names):
    """The first child of that name, and so on down."""
    for n in names:
        e = next(k for k in e.elems if k.id == n)
    return e


def read(path):
    root, version = parse_fbx.parse(path)
    return root, version, kid(root, b"Objects", b"Geometry")


def get(g, name, wide=0, layer=None):
    a = np.array(kid(g, *([layer] if layer else []), name).props[0])
    return a.reshape(-1, wide) if wide else a


def put(g, name, values, layer=None):
    e = kid(g, *([layer] if layer else []), name)
    old = e.props[0]
    kind = old.typecode if hasattr(old, "typecode") else {"f": "d", "i": "i"}[np.asarray(old).dtype.kind]
    e.props[0] = array.array(kind, np.asarray(values).ravel().tolist())


def triangles(g):
    p = get(g, b"PolygonVertexIndex").astype(np.int64)
    return np.where(p < 0, -p - 1, p).reshape(-1, 3)


def again(e):
    n = encode_bin.FBXElem(e.id)
    for kind, p in zip(e.props_type, e.props):
        getattr(n, "add_" + HOW[kind])(p)
    n.elems = [again(k) for k in e.elems]
    return n


def write(path, root, version):
    encode_bin.write(path, again(root), version)
    parse_fbx.parse(path)                                            # it can be read again, or this stops here
