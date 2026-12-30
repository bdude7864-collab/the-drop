import ctypes, numpy as np
_l=ctypes.CDLL("/home/claude/work/hands/rast.so")
def raster(tri_uv,tri_att,S):
    """tri_uv (n,3,2), tri_att (n,3,K) -> image (S,S,K), mask (0 none, 1 border, 2 inside)."""
    uv=np.ascontiguousarray(tri_uv,np.float32); a=np.ascontiguousarray(tri_att,np.float32); K=a.shape[2]
    out=np.zeros((S,S,K),np.float32); m=np.zeros((S,S),np.uint8)
    f=ctypes.POINTER(ctypes.c_float)
    _l.raster(len(uv),uv.ctypes.data_as(f),a.ctypes.data_as(f),K,S,out.ctypes.data_as(f),m.ctypes.data_as(ctypes.POINTER(ctypes.c_ubyte)))
    return out,m
