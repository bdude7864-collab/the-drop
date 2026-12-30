import ctypes, numpy as np
_l=ctypes.CDLL("/home/claude/work/hands/rast2.so")
def raster(tri_uv,tri_att,W,H):
    """tri_uv (n,3,2), tri_att (n,3,K) -> image (H,W,K), mask (0 none, 1 border, 2 inside)."""
    uv=np.ascontiguousarray(tri_uv,np.float32); a=np.ascontiguousarray(tri_att,np.float32); K=a.shape[2]
    out=np.zeros((H,W,K),np.float32); m=np.zeros((H,W),np.uint8); f=ctypes.POINTER(ctypes.c_float)
    _l.raster2(len(uv),uv.ctypes.data_as(f),a.ctypes.data_as(f),K,W,H,out.ctypes.data_as(f),m.ctypes.data_as(ctypes.POINTER(ctypes.c_ubyte)))
    return out,m
