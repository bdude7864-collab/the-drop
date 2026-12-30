# ==========================================================================
#  THE DROP  -  the locker on the British fire engine's roof (Blender 5.3)
#  Folded aluminium sheet: a body with pressed panels, a lid that laps over it, two draw latches, hinges, a handle at each end, rivets, two
#  rubber rails. It goes over the plain box of blender/td_fire_engine_gb.py, which is baked with a few pixels because nobody was meant to
#  see it; from the pavement beside Ruiz's table you can. Metres; the origin is the middle of its bottom, +Y the side of the latches.
#  Baked by blender/td_bake_props.py -- --set roofbox --size 2048 (the kit's functions and materials are td_camp_props.py's).
# ==========================================================================
import bmesh

W, D, H = 0.93, 0.63, 0.355


def roof_box(m):
    bm = bmesh.new()
    x, y = W / 2, D / 2
    m.box(bm, (-x, x), (-y, y), (0.0, 0.300), m.ALU, bevel=0.006, segments=2)
    m.box(bm, (-x - 0.011, x + 0.011), (-y - 0.011, y + 0.011), (0.284, H), m.ALU, bevel=0.009, segments=3)        # the lid laps over the body
    for a in (-0.29, 0.0, 0.29):                                                                                  # pressed stiffer: lid, long sides
        m.box(bm, (a - 0.024, a + 0.024), (-0.255, 0.255), (H - 0.004, H + 0.007), m.ALU, bevel=0.0045, segments=2)
        for s in (-1, 1):
            m.box(bm, (a - 0.115, a + 0.115), tuple(sorted((s * (y - 0.002), s * (y + 0.0055)))), (0.045, 0.235), m.ALU, bevel=0.0035, segments=2)
    for s in (-1, 1):
        m.box(bm, tuple(sorted((s * (x - 0.002), s * (x + 0.0055)))), (-0.235, 0.235), (0.045, 0.235), m.ALU, bevel=0.0035, segments=2)
        m.box(bm, (-0.47, 0.47), (s * 0.215 - 0.02, s * 0.215 + 0.02), (-0.028, 0.002), m.WEB, bevel=0.004, segments=2)
        for h in (-0.060, 0.060):                                                                                 # the handle at each end
            m.box(bm, tuple(sorted((s * (x + 0.004), s * (x + 0.012)))), (h - 0.014, h + 0.014), (0.150, 0.200), m.STEEL, bevel=0.002, segments=2)
            m.tube(bm, (s * (x + 0.010), h, 0.186), (s * (x + 0.027), h, 0.140), 0.0045, m.STEEL, segments=12)
        m.tube(bm, (s * (x + 0.027), -0.060, 0.140), (s * (x + 0.027), 0.060, 0.140), 0.0075, m.WEB, segments=14)
    for a in (-0.145, 0.145):                                                                                     # draw latches, two halves each
        m.box(bm, (a - 0.021, a + 0.021), (y + 0.004, y + 0.0085), (0.190, 0.262), m.STEEL, bevel=0.0015, segments=2)
        m.box(bm, (a - 0.017, a + 0.017), (y + 0.0085, y + 0.0165), (0.196, 0.250), m.STEEL, bevel=0.003, segments=2)
        for h in (-0.012, 0.012):
            m.tube(bm, (a + h, y + 0.0150, 0.236), (a + h, y + 0.0185, 0.318), 0.0021, m.STEEL, segments=8)
        m.box(bm, (a - 0.019, a + 0.019), (y + 0.010, y + 0.0215), (0.312, 0.330), m.STEEL, bevel=0.0025, segments=2)
    for a in (-0.33, 0.0, 0.33):                                                                                  # hinges behind
        m.tube(bm, (a - 0.045, -y - 0.016, 0.290), (a + 0.045, -y - 0.016, 0.290), 0.0065, m.STEEL, segments=12)
        m.box(bm, (a - 0.045, a + 0.045), (-y - 0.0085, -y - 0.004), (0.235, 0.288), m.STEEL, bevel=0.001, segments=1)
    n = 9
    for i in range(n):                                                                                            # rivets along the seams
        a = -x + 0.035 + (W - 0.07) * i / (n - 1)
        for s in (-1, 1):
            m.ball(bm, (a, s * y, 0.020), (0.0048, 0.0030, 0.0048), m.ALU, segs=10, rings=6)
            m.ball(bm, (a, s * (y + 0.011), 0.300), (0.0048, 0.0030, 0.0048), m.ALU, segs=10, rings=6)
    for i in range(6):
        b = -y + 0.035 + (D - 0.07) * i / 5
        for s in (-1, 1):
            m.ball(bm, (s * x, b, 0.020), (0.0030, 0.0048, 0.0048), m.ALU, segs=10, rings=6)
            m.ball(bm, (s * (x + 0.011), b, 0.300), (0.0030, 0.0048, 0.0048), m.ALU, segs=10, rings=6)
    return m.finish("SM_TD_RoofBox", bm)
