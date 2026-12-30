"""THE DROP - what Mr Okafor's shop is made of: plain data shared by Blender (previews) and Unreal (unreal/Python/td_ue_shop.py). Nothing runs here.

THINGS: name -> settings of one instance of M_Shop_Surface
  t   colour texture, n normal map: "Shop:Metal" is T_Shop_Metal of the shop, a plain name T_Home_<name> of the homes kit (Ph_... are photographed)
  s   metres per tile, 0 = the UVs as they are (a printed atlas)
  c   tint (sRGB), c2 a second one picked per instance, k how much of the texture shows
  r   roughness, m metalness, e colour and amount of the rubbed edges, d grime in the creases, u dust on what faces up
  x   the colour of what the vertex alpha asks for: rust if nothing is said, dark damp for wood and card
  z   how thick rime lies on it (what is in the freezer)
  p   1: the texture's alpha is paint on bare wood (the tint colours the paint only); 0: the alpha is how dull a spot is
  w   how much of itself water takes into it (wood and card 1, tin 0.15)
LININGS: the same for M_Shop_Lining (walls, floors, ceilings); f is what age has done to the colour, g how rough it is
GLOWS: name -> (colour, strength, flickers)
"""
OAK, TEAK = (1.1, 1.8), (1.0, 1.0)
WOOD = dict(r=0.80, d=1.2, u=0.3, w=1, x="#241b13")
PAINT = dict(t="Shop:PaintWood", n="Shop:PaintWood", s=(1.6, 1.6), p=1, r=0.54, e=("#6d5a45", 0.85), d=1.0, u=0.25, w=0.8)
SHEET = dict(t="Shop:Metal", n="Shop:Metal", s=(2.0, 2.0), r=0.46, e=("#4c3323", 0.55), d=0.9, u=0.25, w=0.15)


def _p(**k):
    return {**PAINT, **k}


def _o(**k):
    return {**WOOD, **k}


def _m(**k):
    return {**SHEET, **k}


THINGS = {
    # wood
    "MS_PaintGreen": _p(c="#24443a", x="#241b13"), "MS_PaintCream": _p(c="#cabd9a", x="#241b13"), "MS_PaintRed": _p(c="#6f211d", x="#241b13"), "MS_PaintWhite": _p(c="#cfcab8", x="#241b13"), "MS_PaintCeiling": _p(c="#b3a47e", c2="#a99a74", r=0.62, x="#3a2a17"), "MS_PaintBrown": _p(c="#4a2c1d", x="#241b13"),
    "MS_WoodDark": dict(t="Ph_Oak", n="Ph_Oak", s=OAK, c="#4d2f1d", c2="#402515", r=0.52, e=("#8a5a34", 0.8), d=0.9, u=0.3, w=1, x="#241b13"),
    "MS_WoodPine": _o(t="Ph_Teak", n="Ph_Teak", s=TEAK, c="#a57d4e", c2="#94693c", r=0.68, e=("#c8a878", 0.5), d=1.0),
    "MS_WoodOld": _o(t="Ph_Oak", n="Ph_Oak", s=(0.8, 1.5), c="#7f6d57", c2="#6d5c48", r=0.86, e=("#a39177", 0.6)),
    "MS_WoodBox": _o(t="Ph_Teak", n="Ph_Teak", s=(0.8, 0.8), c="#806344", c2="#8c6d4b", r=0.80, e=("#b3956c", 0.7)),
    "MS_Joist": _o(t="Ph_Oak", n="Ph_Oak", s=(0.9, 1.6), c="#6a5644", c2="#5a4737", r=0.90, e=("#8a745c", 0.4)),
    # metal
    "MS_MetalCream": _m(c="#c3b894"), "MS_MetalWhite": _m(c="#d9d8d0", r=0.34, e=("#6a4226", 0.6)), "MS_MetalGrey": _m(c="#7e817f"), "MS_MetalBlack": _m(c="#26282b", r=0.42, e=("#7d7d7a", 0.6)), "MS_MetalGreen": _m(c="#2d4a3b"),
    "MS_TinBlue": _m(c="#274872", r=0.34, m=0.3, e=("#a9a498", 0.7), d=0.8, u=0.07), "MS_MetalBlue": _m(c="#35506b"), "MS_Shutter": _m(c="#7a7d78", r=0.50, m=0.25, e=("#4a3626", 0.5), d=1.3), "MS_Rack": _m(c="#5d6a62", r=0.55, e=("#7a4526", 0.8)),
    "MS_Steel": dict(t="Ph_Smudge", s=(0.6, 0.6), c="#9b9b97", k=0.6, r=0.42, m=1.0, d=0.8, u=0.2, w=0.1), "MS_Chrome": dict(t="Ph_Smudge", s=(0.6, 0.6), c="#c2c2c0", k=0.5, r=0.26, m=1.0, e=("#7a5a40", 0.3), d=0.7, u=0.2, w=0.05),
    "MS_Brass": dict(t="Ph_Smudge", s=(0.3, 0.3), c="#8d6c30", c2="#7d5d28", k=0.8, r=0.44, m=1.0, e=("#d6b56a", 0.7), d=1.2, u=0.2, w=0.1), "MS_Iron": dict(t="Ph_Fracture", s=(0.25, 0.25), c="#5e4a3e", k=0.9, r=0.78, m=0.3, e=("#8d867a", 0.7), d=1.4, u=0.2, w=0.3),
    "MS_Alu": dict(t="Ph_Smudge", s=(0.6, 0.6), c="#a7a7a3", k=0.7, r=0.50, m=1.0, d=0.8, u=0.2, w=0.1), "MS_Copper": dict(t="Ph_Smudge", s=(0.3, 0.3), c="#8a5236", k=0.9, r=0.50, m=1.0, d=1.2, u=0.2, w=0.1),
    # plastic, rubber, cloth
    "MS_PlasticBlack": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#1a1a1c", k=0.6, r=0.50, e=("#4a4a4a", 0.4), d=0.8, u=0.3, w=0.1), "MS_PlasticWhite": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#cfccc0", k=0.6, r=0.48, d=1.0, u=0.3, w=0.1),
    "MS_PlasticCream": dict(t="Ph_Smudge", s=(0.5, 0.5), c="#c4b387", c2="#b9a677", k=0.7, r=0.42, d=1.1, u=0.2, w=0.1), "MS_PlasticRed": dict(t="Ph_Smudge", s=(0.6, 0.6), c="#9a2a22", k=0.6, r=0.48, d=0.9, u=0.25, w=0.1),
    "MS_PlasticBlue": dict(t="Ph_Smudge", s=(0.6, 0.6), c="#2c5590", k=0.6, r=0.50, e=("#6f8cb0", 0.5), d=1.0, u=0.25, w=0.1), "MS_PlasticGreen": dict(t="Ph_Smudge", s=(0.6, 0.6), c="#2f7a48", k=0.6, r=0.46, d=0.9, u=0.25, w=0.1),
    "MS_CrateBlue": dict(t="Ph_Smudge", s=(0.5, 0.5), c="#274b80", c2="#8a2f28", k=0.75, r=0.58, e=("#7d95b5", 0.7), d=1.3, u=0.35, w=0.1), "MS_CrateRed": dict(t="Ph_Smudge", s=(0.5, 0.5), c="#8a2f28", k=0.75, r=0.58, e=("#c08a80", 0.7), d=1.3, u=0.35, w=0.1),
    "MS_Rubber": dict(t="Ph_Smudge", s=(0.4, 0.4), c="#212121", k=0.6, r=0.82, e=("#4a4844", 0.5), d=0.8, u=0.3, w=0.1), "MS_Cable": dict(t="Ph_Smudge", s=(0.4, 0.4), c="#8b8372", k=0.7, r=0.62, d=1.2, u=0.4, w=0.1), "MS_CableBrown": dict(t="Ph_Smudge", s=(0.4, 0.4), c="#4a3526", k=0.7, r=0.70, d=1.2, u=0.4, w=0.1),
    "MS_ClothNavy": dict(t="Ph_Hessian", n="Ph_Hessian", s=(0.22, 0.22), c="#28324a", c2="#303a4c", r=0.95, e=("#5d6478", 0.3), d=0.5, u=0.12, w=1), "MS_ClothTweed": dict(t="Ph_Hessian", n="Ph_Hessian", s=(0.16, 0.16), c="#6b5a44", c2="#5e5140", r=0.96, e=("#94836a", 0.3), d=0.5, u=0.12, w=1),
    "MS_ClothRed": dict(t="Ph_Hessian", n="Ph_Hessian", s=(0.2, 0.2), c="#7d2a28", r=0.95, d=0.5, u=0.12, w=1), "MS_ClothBlack": dict(t="Ph_Linen", n="Ph_Linen", s=(0.2, 0.2), c="#1d1d20", r=0.86, k=0.7, d=0.4, u=0.12, w=1),
    "MS_ClothTartan": dict(t="Plaid", n="Ph_Linen", s=(0.22, 0.22), c="#d8cfc4", r=0.90, d=0.4, u=0.12, w=1), "MS_Leather": dict(t="Ph_Leather", n="Ph_Leather", s=(0.3, 0.3), c="#3b2417", c2="#1f1a17", r=0.62, e=("#7a5a3c", 0.8), d=0.8, u=0.1, w=0.7),
    "MS_ShoeRed": dict(t="Ph_Leather", n="Ph_Leather", s=(0.2, 0.2), c="#8e2420", r=0.56, e=("#c08a7a", 0.8), d=0.9, u=0.1, w=0.6),
    # paper, card, food
    "MS_Goods": dict(t="Shop:Goods", s=0, c="#ffffff", r=0.60, e=("#d8d2c4", 0.55), d=0.55, u=0.24, w=0.9, x="#4a3522"), "MS_GoodsFilm": dict(t="Shop:Goods", s=0, c="#ffffff", r=0.40, e=("#d8d2c4", 0.15), d=0.45, u=0.24, w=0.1),
    "MS_GoodsTin": dict(t="Shop:Goods", s=0, c="#d6d6d4", r=0.40, m=0.95, d=0.8, u=0.24, w=0.1, k=0.0), "MS_GoodsCan": dict(t="Shop:Goods", s=0, c="#ffffff", r=0.36, m=0.35, d=0.5, u=0.24, w=0.1),
    "MS_GoodsLid": dict(t="Shop:Goods", s=0, c="#e6e6e4", r=0.38, m=0.95, d=0.7, u=0.24, w=0.1), "MS_Signs": dict(t="Shop:Signs", s=0, c="#ffffff", r=0.66, e=("#d8d2c4", 0.4), d=0.6, u=0.15, w=0.9, x="#4a3522"), "MS_SignsGloss": dict(t="Shop:Signs", s=0, c="#ffffff", r=0.42, d=0.6, u=0.15, w=0.2),
    "MS_PrintPaper": dict(t="Shop:Signs", s=0, c="#f2efe6", r=0.93, d=0.5, u=0.12, w=1, x="#4a3522"), "MS_Paper": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#cfc9b8", c2="#d6d1c2", k=0.6, r=0.92, d=0.6, u=0.15, w=1, x="#4a3522"), "MS_CardWhite": dict(t="Ph_Smudge", s=(0.5, 0.5), c="#c9c2b0", c2="#d2ccbc", k=0.6, r=0.80, d=0.7, u=0.15, w=1, x="#4a3522"),
    "MS_CardBrown": dict(t="Ph_Smudge", s=(0.5, 0.5), c="#97744d", k=0.7, r=0.90, d=0.7, u=0.2, w=1, x="#4a3522"), "MS_Cardboard": dict(t="Ph_Smudge", s=(0.45, 0.45), c="#a88256", c2="#9a764c", k=0.75, r=0.90, e=("#cdb088", 0.5), d=0.9, u=0.25, w=1, x="#4a3522"),
    "MS_EggBox": dict(t="Ph_Plaster", n="Ph_Plaster", s=(0.16, 0.16), c="#9a968a", c2="#a2968a", k=0.7, r=0.96, d=0.8, u=0.15, w=1), "MS_SackYellow": dict(t="Ph_Smudge", s=(0.5, 0.5), c="#c79a34", k=0.7, r=0.74, d=0.8, u=0.2, w=1), "MS_Tape": dict(t="Ph_Smudge", s=(0.2, 0.2), c="#a3824e", k=0.6, r=0.36, d=0.7, u=0.2, w=0.1),
    "MS_Flour": dict(t="Ph_Plaster", n="Ph_Plaster", s=(0.30, 0.30), c="#cdc6b7", c2="#c8c0b0", k=0.45, r=0.97, d=0.45, u=0.0, w=1), "MS_Penne": dict(t="Ph_Smudge", s=(0.1, 0.1), c="#d3a953", c2="#dcb766", k=0.3, r=0.62, d=0.5, u=0.12, w=0.4),
    "MS_JamSpill": dict(t="Ph_Smudge", s=(0.3, 0.3), c="#7a1630", c2="#6c1228", k=0.25, r=0.13, d=0.10, u=0.0, w=0.0),
    "MS_JamDark": dict(t="Ph_Smudge", s=(0.3, 0.3), c="#2a0d18", k=0.4, r=0.14, d=0.4, u=0.15, w=0.05), "MS_LidGingham": dict(t="Plaid", s=(0.06, 0.06), c="#c9a0b0", r=0.62, d=0.6, u=0.2, w=0.3), "MS_BottleOrange": dict(t="Ph_Smudge", s=(0.4, 0.4), c="#c9660f", k=0.35, r=0.17, d=0.4, u=0.15, w=0.05),
    "MS_BottleClear": dict(t="Ph_Smudge", s=(0.4, 0.4), c="#9fb4bd", k=0.3, r=0.12, d=0.4, u=0.12, w=0.05), "MS_BottleBlue": dict(t="Ph_Smudge", s=(0.4, 0.4), c="#1f4c96", k=0.4, r=0.34, d=0.5, u=0.15, w=0.05), "MS_BottleYellow": dict(t="Ph_Smudge", s=(0.4, 0.4), c="#c9b62a", k=0.35, r=0.24, d=0.4, u=0.15, w=0.05),
    "MS_BottleGreen": dict(t="Ph_Smudge", s=(0.4, 0.4), c="#1d3a24", c2="#4a2c14", k=0.35, r=0.10, d=0.4, u=0.2, w=0.05), "MS_MilkJug": dict(t="Ph_Smudge", s=(0.4, 0.4), c="#dfe0da", k=0.3, r=0.40, d=0.3, u=0.1, w=0.05), "MS_Page": dict(t="Ph_Smudge", s=(0.5, 0.5), c="#d6cdb2", k=0.6, r=0.92, d=0.8, u=0.1, w=1),
    # what is in the jars
    "MS_SweetMint": dict(t="Ph_Smudge", s=(0.1, 0.1), c="#e2ded2", k=0.35, r=0.52, d=0.55, u=0.0, w=0), "MS_SweetCola": dict(t="Ph_Smudge", s=(0.1, 0.1), c="#5e1c12", c2="#6e2214", k=0.5, r=0.40, d=0.5, u=0.0, w=0), "MS_SweetPink": dict(t="Ph_Smudge", s=(0.1, 0.1), c="#c4566a", k=0.4, r=0.42, d=0.5, u=0.0, w=0),
    "MS_SweetYellow": dict(t="Ph_Smudge", s=(0.1, 0.1), c="#d8b52a", k=0.4, r=0.42, d=0.5, u=0.0, w=0), "MS_SweetBlack": dict(t="Ph_Smudge", s=(0.1, 0.1), c="#2a1610", k=0.4, r=0.30, d=0.5, u=0.0, w=0), "MS_SweetGreen": dict(t="Ph_Smudge", s=(0.1, 0.1), c="#5e8a34", k=0.4, r=0.36, d=0.5, u=0.0, w=0),
    # ice and stone
    "MS_Frost": dict(t="Ph_Plaster", n="Ph_Plaster", s=(0.22, 0.22), c="#dfe6ea", k=0.35, r=0.62, d=0.12, u=0.0, w=0), "MS_FrostFilm": dict(t="Ph_Plaster", n="Ph_Plaster", s=(0.15, 0.15), c="#b9c0c4", c2="#a8b0b6", k=0.5, r=0.46, d=0.3, u=0.0, w=0), "MS_Meat": dict(t="Ph_Smudge", s=(0.15, 0.15), c="#8a4a44", c2="#99605a", k=0.7, r=0.50, d=0.4, u=0.0, w=0),
    "MS_MetalBrown": _m(c="#6d5038", r=0.44), "MS_PlasticBrown": dict(t="Ph_Smudge", s=(0.4, 0.4), c="#3d2618", k=0.7, r=0.44, e=("#7a5a40", 0.4), d=0.9, u=0.25, w=0.1), "MS_Cork": dict(t="Ph_Plaster", s=(0.10, 0.10), c="#9b6f42", c2="#8f6439", k=1.0, r=0.95, d=0.8, u=0.1, w=1),
    "MS_ClothApron": dict(t="Ph_Linen", n="Ph_Linen", s=(0.25, 0.25), c="#8c8f86", c2="#a19c8a", r=0.94, k=0.9, d=0.6, u=0.2, w=1),
    "MS_FrozenPrint": dict(t="Shop:Goods", s=0, c="#f4f6f8", r=0.62, d=0.35, u=0.0, w=0, z=0.85), "MS_FrozenFilm": dict(t="Shop:Goods", s=0, c="#f4f6f8", r=0.48, d=0.35, u=0.0, w=0, z=0.75), "MS_FrozenCream": dict(t="Ph_Smudge", s=(0.4, 0.4), c="#d8cfae", k=0.4, r=0.60, d=0.35, u=0.0, w=0, z=0.8),
    "MS_FrozenMeat": dict(t="Ph_Smudge", n="Ph_Plaster", s=(0.16, 0.16), c="#7f4540", c2="#96605a", k=0.8, r=0.44, d=0.4, u=0.0, w=0, z=0.9),
    "MS_Hammer": dict(t="Ph_Leather", n="Ph_Leather", s=(0.12, 0.12), c="#4b463d", c2="#4b463d", k=0.35, r=0.44, m=0.35, e=("#8d7a5a", 0.6), d=1.1, u=0.25, w=0.1), "MS_MetalRedOld": _m(c="#6e2a22", r=0.48, e=("#4c3323", 0.9)),
    "MS_PlasterBit": dict(t="Ph_Plaster", n="Ph_Plaster", s=(0.15, 0.15), c="#a89c88", c2="#978a75", k=0.8, r=0.95, d=0.8, u=0.0, w=1), "MS_TeaDregs": dict(t="Ph_Smudge", s=(0.2, 0.2), c="#2a1508", k=0.3, r=0.12, d=0.0, u=0.0, w=0),
    "MS_ClothGrey": dict(t="Ph_Hessian", n="Ph_Hessian", s=(0.18, 0.18), c="#66655f", c2="#73706a", r=0.96, e=("#8d8a82", 0.3), d=0.6, u=0.25, w=1),
    "MS_Dark": dict(t="Ph_Smudge", s=(0.5, 0.5), c="#0c0a09", k=0.3, r=0.95, d=0.0, u=0.0, w=0), "MS_Lead": dict(t="Ph_Smudge", s=(0.5, 0.5), c="#6d7276", k=0.8, r=0.62, m=0.6, d=1.0, u=0.3, w=0.1),
    "MS_Fascia": dict(t="Shop:Signs", s=0, c="#ffffff", r=0.62, d=0.8, u=0.2, w=0.8, x="#3a3026"),
    "MS_Stone": dict(t="Ph_Concrete", n="Ph_Concrete", s=(1.1, 1.1), c="#a79d88", c2="#9c927e", r=0.90, k=0.9, e=("#c4bba6", 0.5), d=1.2, u=0.3, w=1, x="#3c382e"), "MS_IronPaint": _m(c="#3a4a44", r=0.52, e=("#6a4226", 0.8), d=1.1), "MS_Net": dict(t="Ph_Linen", n="Ph_Linen", s=(0.25, 0.25), c="#8f8c80", k=0.8, r=0.94, d=0.8, u=0.0, w=0),
    "MS_WoodWhiteOld": _p(c="#b9b3a2"), "MS_Terracotta": dict(t="Ph_Smudge", s=(0.4, 0.4), c="#7f4a33", c2="#74432f", k=0.9, r=0.88, d=1.1, u=0.3, w=1),
    "MS_Concrete": dict(t="Ph_Concrete", n="Ph_Concrete", s=(1.6, 1.6), c="#8d887c", r=0.92, k=0.9, d=1.0, u=0.3, w=1), "MS_Skin": dict(t="Ph_Smudge", s=(0.3, 0.3), c="#8a6a50", k=0.5, r=0.6, d=0.5, u=0.1, w=0.5),
    "MS_Brick": dict(t="HC:Brick", n="HC:Brick", s=(4.0, 4.0), c="#b0a096", r=0.90, d=0.9, u=0.2, w=1),
    "MS_BrickLoose": dict(t="Ph_Concrete", n="Ph_Concrete", s=(0.8, 0.8), c="#7a3f30", c2="#93594a", r=0.93, k=0.9, e=("#b98a76", 0.5), d=0.9, u=0.45, w=1), "MS_Slate": dict(t="HC:SlateFace", n="HC:SlateFace", s=(1.2, 1.2), c="#6a6e76", r=0.70, d=0.9, u=0.2, w=0.6), "MS_Rubble": dict(t="Ph_Fracture", n="Ph_Fracture", s=(0.9, 0.9), c="#a99f90", r=0.95, k=0.8, d=1.0, u=0.6, w=1),
}

LININGS = {
    "ML_Floor": dict(t="Shop:Floor", n="Shop:Floor", s=0, c="#e2dcd0", f="#ffffff", g=0.50, w=0.5),
    "ML_WallCream": dict(t="Ph_Wall", n="Ph_Wall", s=2.0, c="#c6baa0", f="#e2d8bc", g=0.78, w=1), "ML_WallGreen": dict(t="Ph_Wall", n="Ph_Wall", s=2.0, c="#46594d", f="#d8d2ba", g=0.46, w=0.8),
    "ML_Whitewash": dict(t="Shop:Whitewash", n="Shop:Whitewash", s=2.4, c="#e8e2d4", f="#ffffff", g=0.93, w=1),
    "ML_CellarFloor": dict(t="Ph_Concrete", n="Ph_Concrete", s=2.4, c="#7f786b", f="#d8d0c0", g=0.90, w=1), "ML_BoardsUnder": dict(t="Ph_Boards", n="Ph_Boards", s=2.0, c="#6a5644", f="#c0b098", g=0.92, w=1),
    "ML_Plaster": dict(t="Ph_Plaster", n="Ph_Plaster", s=1.2, c="#b0a692", f="#e0d6c0", g=0.95, w=1),
    "ML_Paper70": dict(t="W_Ticking", n="Ph_Paper", s=0.53, c="#b5ab98", f="#d0c4a4", g=0.92, w=1), "ML_PaperRose": dict(t="W_Rosebud", n="Ph_Paper", s=0.53, c="#c4bcae", f="#d2c8a8", g=0.92, w=1), "ML_PaperStripe": dict(t="W_Damask", n="Ph_Paper", s=0.53, c="#b9a99c", f="#d0c2a4", g=0.92, w=1),
}

# the house's walls: the scanned bricks of the terraces in the same street (T_Front_Brick_M and _N, 2.7 m a tile), in the colours of their red houses (linear)
BRICKS = {"ML_Brick": dict(a=(0.170, 0.066, 0.044), b=(0.272, 0.120, 0.080), mortar=(0.235, 0.210, 0.172), soot=0.33)}

GLOWS = {     # colour of the light, strength of the lamp's face, whether it flickers
    "M_Shop_Tube": ((222, 238, 255), 46.0, True), "M_Shop_TubeDead": ((120, 124, 128), 0.0, False), "M_Shop_FridgeTube": ((206, 230, 255), 34.0, False), "M_Shop_Bulb": ((255, 190, 112), 55.0, False), "M_Shop_LampBulb": ((255, 190, 110), 90.0, False),
    "M_Shop_Curtain": ((255, 176, 96), 2.2, False),
}
LIT = {"M_Shop_FridgeSign": 5.0}      # printed signs with a lamp behind them: strength
CLEAR = ("M_Shop_Glass", "M_Shop_JarGlass", "M_Shop_PaneDirty")
OWN = ("M_Shop_PhoneScreen", "M_Shop_PhoneScreen_On", "M_Shop_LostWords")
