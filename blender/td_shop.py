"""THE DROP - Mr Okafor's corner shop, "Okafor & Daughter": makes every mesh of it and says what stands where. Runs in Blender without a window:

    q.blender("blender/td_shop.py", who="shop", args=[...], timeout=900)

  (nothing)        all meshes that changed to export/shop/SM_Shop_*.fbx, and export/shop/TD_Shop_layout.json
  --only A,B       only these meshes (without SM_Shop_), and the layout
  --settle         lets the goods fall anew (two or three minutes) before the layout is written
  --layout         only the layout
The parts are in blender/shop/: td_shop_building (rooms, cellar, front), td_shop_things (furniture, what the mission moves), td_shop_goods, td_shop_house, td_shop_layout.
Before it, on the Linux side: td_shop_prints, td_shop_signs and td_shop_surfaces make the pictures in export/shop/tex. After it: unreal/Python/td_ue_shop.py.

The frame: metres, X into the shop from the inner face of its front wall, Y to the left as one comes in, Z up from the shop's floor. In the layout roll, pitch and yaw are
Unreal's own, for the frame with its Y turned round (Unreal's Y is minus this one), so that Rotator(roll, pitch, yaw) at (100 x, -100 y, 100 z) is right as it stands.
"""
import json
import os
import sys
import time

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, "shop")):
    sys.path.insert(0, p)
import td_shop_building as B  # noqa: E402
import td_shop_goods as G  # noqa: E402
import td_shop_layout as L  # noqa: E402
import td_shop_things as H  # noqa: E402
from td_shop_lib import T, export, rotz, tris  # noqa: E402
try:
    import td_shop_house as U
except ImportError:
    U = None

OUT = os.path.join(os.path.dirname(HERE), "export", "shop")
SETTLED = os.path.join(OUT, "TD_Shop_settled.json")


def makers():
    m = {}
    for part in (B, H) + ((U,) if U else ()):
        m.update(part.ALL)
    m.update({"SM_Shop_Good_" + n: (lambda n=n: G.GOODS[n][0](n).done(ao=14, ao_dist=0.10, ground=False)) for n in G.GOODS})
    return m


def meshes(only):
    book, t0, made = {}, time.time(), 0
    known = os.path.join(OUT, "TD_Shop_meshes.json")
    if os.path.exists(known):
        with open(known) as f:
            book = json.load(f)
    every = makers()
    book = {n: v for n, v in book.items() if n in every}
    for n, f in every.items():
        if only and n[8:] not in only:
            continue
        ob = f()
        lo, hi = [min(c[a] for c in ob.bound_box) for a in range(3)], [max(c[a] for c in ob.bound_box) for a in range(3)]
        book[n] = {"tris": tris(ob), "slots": [s.name for s in ob.data.materials], "size": [round(hi[a] - lo[a], 3) for a in range(3)], "low": [round(v, 3) for v in lo]}
        made += bool(export(ob, os.path.join(OUT, n + ".fbx"), []))
        bpy.data.objects.remove(ob)
    with open(known, "w") as f:
        json.dump(book, f, indent=0, sort_keys=True)
    print("%d meshes, %d of them new, %.0f s" % (len(book), made, time.time() - t0), flush=True)
    return book


def fall():
    for f in ("SM_Shop_ShelfWall", "SM_Shop_ShelfWall_B", "SM_Shop_ShelfIsland", "SM_Shop_Counter", "SM_Shop_Fridge", "SM_Shop_PaperRack"):
        bpy.data.objects.remove(H.ALL[f]())                                   # they say where their boards are while they are made
    t0 = time.time()
    first, then = L.before(), L.after()
    rest = L.settle(first)
    near = [(k, M) for k, M in rest if 0.5 < M.translation.x < 6.0 and M.translation.y > -2.0 and M.translation.z > 0.0]
    rest += L.settle(then, L.MILD, 130, near)
    first += then
    keep, swim = L.sorted_out(rest)
    data = {"goods": [[k, [round(v, 5) for r in M for v in r]] for k, M in keep], "swim": swim}
    with open(SETTLED, "w") as f:
        json.dump(data, f)
    print("%d goods fell, %d lie, %s swim, %.0f s" % (len(first), len(keep), sum(swim.values()), time.time() - t0), flush=True)


def layout(book):
    from mathutils import Matrix
    with open(SETTLED) as f:
        done = json.load(f)
    goods = [(k, Matrix([m[i * 4:i * 4 + 4] for i in range(4)])) for k, m in done["goods"]]
    lay = {"frame": "metres, X into the shop, Y to the left, Z up; roll, pitch, yaw are Unreal's for the mirrored Y", "tilt": B.TILT, "static": [], "goods": [], "float": [], "lights": L.LIGHTS, "places": L.places()}
    stat = L.static() + (U.static() if U else [])
    for n, M, own in stat:
        lay["static"].append(L.entry(n, M, **({"actor": own} if own else {})))
    for k, M in goods:
        lay["goods"].append(L.entry("SM_Shop_Good_" + k, M, set="shop"))
    for k, M in L.fridge_goods():
        lay["goods"].append(L.entry("SM_Shop_Good_" + k, M, set="fridge"))
    for k, M in L.stock():
        lay["goods"].append(L.entry("SM_Shop_Good_" + k, M, set="cellar"))
    for i, (k, x, y, a, where) in enumerate(L.floats(done["swim"])):
        cellar = where == "cellar"
        s = G.GOODS[k][2]
        X = Matrix.Identity(4)
        if G.GOODS[k][1] == "CYLINDER" and k not in ("LooRoll",):
            X = L.rotx(90)                                                    # bottles float on their side
        elif s[1] == min(s):
            X = L.rotx(90)
        deep = min(s) * (0.12 if k.startswith("Crisps") else 0.30)
        M = T(x, y, B.water(x, cellar) + min(s) / 2 - deep) @ L.PLUMB @ rotz(a) @ X
        lay["float"].append(L.entry("SM_Shop_Good_" + k, M, name="Float_%02d" % i, turn=round(-a, 1), water=where))
    n = {}
    for e in lay["static"] + lay["goods"] + lay["float"]:
        n[e["mesh"]] = n.get(e["mesh"], 0) + 1
    lay["triangles"] = sum(book.get(k, {"tris": 0})["tris"] * v for k, v in n.items())
    lay["meshes"] = {k: book[k]["slots"] for k in sorted(book)}
    with open(os.path.join(OUT, "TD_Shop_layout.json"), "w") as f:
        json.dump(lay, f, indent=None, separators=(",", ":"))
    lost = sorted(k for k in n if k not in book and not k.startswith("SM_Home_"))
    print("@@JSON@@" + json.dumps({"static": len(lay["static"]), "goods": len(lay["goods"]), "float": len(lay["float"]), "triangles": lay["triangles"], "missing": lost}), flush=True)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    only = set(args[args.index("--only") + 1].split(",")) if "--only" in args else None
    if "--settle" in args or not os.path.exists(SETTLED):
        fall()
    if "--layout" in args:
        with open(os.path.join(OUT, "TD_Shop_meshes.json")) as fh:
            kept = json.load(fh)
    else:
        kept = meshes(only)
    layout(kept)
