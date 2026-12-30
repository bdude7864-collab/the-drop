# THE DROP - what the homes are made of and who lived in them: plain data shared by Blender (td_home_kit.py,
# td_home_rooms.py) and Unreal (unreal/Python/td_ue_rooms.py). No imports, nothing runs here.
#
# MATERIALS: name -> settings of one material instance.
#   t   texture (T_Home_<t>_BC), n its normal map (T_Home_<n>_N), s metres per tile (across, along), 0 = the UVs as they are;
#       the ones called Ph_... are photographed (blender/td_home_photo.py), and their alpha varies the roughness from spot to spot
#   c   tint (sRGB), c2 a second tint picked per instance, k how much of the texture shows (1 all, 0 flat colour)
#   r   roughness, m metalness, e colour and amount of the rubbed edges, d grime in the creases, u dust on what faces up
# LININGS: the same for wallpaper, paint, tiles, floor coverings and ceilings, which carry their wear in vertex colours
#   (see td_home_rooms.py); f is what age has done to the colour, g how glossy it still is
# FINISHES: "Piece:Finish" -> which of a piece's materials to swap.

OAK, TEAK = (1.1, 1.8), (1.0, 1.0)      # metres the scans cover; oak a little finer than life, for furniture

MATERIALS = {
    # wood
    "MH_WoodPine": dict(t="Ph_Teak", n="Ph_Teak", s=TEAK, c="#c39660", c2="#b3834c", r=0.60, e=("#e0c493", 0.5), d=0.8),
    "MH_WoodOak": dict(t="Ph_Oak", n="Ph_Oak", s=OAK, c="#9d7345", c2="#8d6338", r=0.56, e=("#c9a26c", 0.5), d=0.8),
    "MH_WoodDark": dict(t="Ph_Oak", n="Ph_Oak", s=OAK, c="#50301c", c2="#432614", r=0.50, e=("#8a5a34", 0.7), d=0.8),
    "MH_WoodTeak": dict(t="Ph_Teak", n="Ph_Teak", s=TEAK, c="#7d4c27", c2="#6f4120", r=0.52, e=("#a87546", 0.6), d=0.8),
    "MH_WoodMahogany": dict(t="Ph_Oak", n="Ph_Oak", s=OAK, c="#5f2c18", c2="#532413", r=0.50, e=("#945238", 0.6), d=0.8),
    "MH_WoodWhite": dict(t="Ph_Smudge", s=(0.9, 0.9), c="#dad6ca", c2="#cfc8b6", k=0.6, r=0.55, e=("#8f7d62", 0.7), d=1.0),
    "MH_WoodBlack": dict(t="Ph_Smudge", s=(0.9, 0.9), c="#1d1b1a", k=0.6, r=0.52, e=("#5a4a3a", 0.7), d=0.5),
    "MH_WoodGold": dict(t="Ph_Smudge", s=(0.5, 0.5), c="#94702f", k=0.7, r=0.52, m=0.55, e=("#c8a65a", 0.8), d=1.0),
    "MH_DoorPaint": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#ddd8c8", c2="#d2ccb8", k=0.7, r=0.56, e=("#a8916c", 0.7), d=1.1),
    "MH_KitchenDoor": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#d6ccb2", k=0.6, r=0.56, e=("#a08a64", 0.8), d=1.1),
    "MH_KitchenBlue": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#6d8796", k=0.6, r=0.57, e=("#c9c2ac", 0.8), d=1.0),
    "MH_KitchenGrey": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#5d6567", k=0.5, r=0.55, e=("#9a9c98", 0.5), d=0.7),
    "MH_KitchenOrange": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#b9622a", k=0.6, r=0.55, e=("#dcc9a0", 0.7), d=1.1),
    "MH_KitchenGreen": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#7f9068", k=0.6, r=0.57, e=("#d6cdb0", 0.8), d=1.0),
    "MH_Worktop": dict(t="Ph_Plaster", s=(0.5, 0.5), c="#a89a84", k=0.75, r=0.52, e=("#6f5a40", 0.7), d=0.8),
    "MH_WorktopDark": dict(t="Ph_Plaster", s=(0.4, 0.4), c="#3a3836", k=0.85, r=0.50, e=("#6f6a62", 0.5), d=0.6),
    # cloth
    "MH_FabBrown": dict(t="Ph_Hessian", n="Ph_Hessian", s=(0.3, 0.3), c="#7a5236", c2="#6b4730", r=0.94, e=("#a5805e", 0.35)),
    "MH_FabGreen": dict(t="Ph_Hessian", n="Ph_Hessian", s=(0.3, 0.3), c="#5c6d49", c2="#4e5f43", r=0.94, e=("#8c9a72", 0.35)),
    "MH_FabGrey": dict(t="Ph_Hessian", n="Ph_Hessian", s=(0.3, 0.3), c="#777a7c", c2="#66696e", r=0.94, e=("#9a9c9c", 0.3)),
    "MH_FabNavy": dict(t="Ph_Hessian", n="Ph_Hessian", s=(0.3, 0.3), c="#2f3b57", c2="#262f45", r=0.94),
    "MH_FabRed": dict(t="Ph_Hessian", n="Ph_Hessian", s=(0.3, 0.3), c="#963633", c2="#7f2c2c", r=0.94),
    "MH_FabCream": dict(t="Ph_Linen", n="Ph_Linen", s=(0.3, 0.3), c="#d8caa9", c2="#cdbf9e", r=0.94),
    "MH_FabWhite": dict(t="Ph_Linen", n="Ph_Linen", s=(0.4, 0.4), c="#cbc6b9", c2="#beb8aa", r=0.94, k=0.8),
    "MH_FabBlue": dict(t="Ph_Linen", n="Ph_Linen", s=(0.3, 0.3), c="#5577a0", c2="#46658c", r=0.94),
    "MH_FabYellow": dict(t="Ph_Linen", n="Ph_Linen", s=(0.3, 0.3), c="#d9b85e", r=0.94),
    "MH_FabTerra": dict(t="Ph_Hessian", n="Ph_Hessian", s=(0.35, 0.35), c="#b0603c", c2="#a25434", r=0.94),
    "MH_FabTeal": dict(t="Ph_Hessian", n="Ph_Hessian", s=(0.35, 0.35), c="#2f6668", c2="#285a5e", r=0.94),
    "MH_FabMustard": dict(t="Ph_Hessian", n="Ph_Hessian", s=(0.35, 0.35), c="#b98a2e", r=0.94),
    "MH_FabTeddy": dict(t="Ph_Terry", n="Ph_Terry", s=(0.4, 0.4), c="#b98549", r=0.98),
    "MH_FabTowel": dict(t="Ph_Terry", n="Ph_Terry", s=(0.4, 0.4), c="#d9d2bf", c2="#b8c4c4", r=0.98, k=0.7),
    "MH_FabTicking": dict(t="W_Ticking", n="Ph_Linen", s=(0.55, 0.55), c="#ffffff", r=0.92),
    "MH_FabStripe": dict(t="W_Ticking", n="Ph_Linen", s=(0.3, 0.3), c="#f0e0d8", r=0.92),
    "MH_FabStars": dict(t="W_Stars", n="Ph_Linen", s=(0.7, 0.7), c="#ffffff", r=0.92),
    "MH_FabPrint": dict(t="W_Flower70", n="Ph_Linen", s=(0.3, 0.3), c="#f2ece0", r=0.92),
    "MH_FabDitsy": dict(t="W_Ditsy", n="Ph_Linen", s=(0.4, 0.4), c="#ffffff", r=0.92),
    "MH_FabDuvet": dict(t="W_Ditsy", n="Ph_Linen", s=(0.6, 0.6), c="#ffffff", r=0.92),
    "MH_FabRoses": dict(t="W_Rosebud", n="Ph_Linen", s=(0.6, 0.6), c="#ffffff", r=0.92),
    "MH_FabGeo": dict(t="W_GeoGrey", n="Ph_Linen", s=(0.6, 0.6), c="#f0eee8", r=0.92),
    "MH_FabLeaves": dict(t="W_Leaves", n="Ph_Linen", s=(0.7, 0.7), c="#ffffff", r=0.92),
    "MH_FabOrange70": dict(t="W_Orange70", n="Ph_Linen", s=(0.6, 0.6), c="#f4ead6", r=0.92),
    "MH_FabPlaid": dict(t="Plaid", n="Ph_Linen", s=(0.6, 0.6), c="#ffffff", r=0.94),
    "MH_FabCurtain": dict(t="Ph_Linen", n="Ph_Linen", s=(0.4, 0.4), c="#a8583c", c2="#9a4e36", r=0.94, k=0.8),
    "MH_FabNet": dict(t="Ph_Linen", n="Ph_Linen", s=(0.2, 0.2), c="#e6e2d6", r=0.9, k=0.8),
    "MH_Lace": dict(t="W_Damask", s=(0.2, 0.2), c="#fff8e8", r=0.92, k=0.5),
    "MH_Leather": dict(t="Ph_Leather", n="Ph_Leather", s=(0.5, 0.5), c="#43301f", c2="#1f1a17", r=0.64, e=("#7a5a3c", 0.7)),
    "MH_Vinyl": dict(t="Ph_Leather", n="Ph_Leather", s=(0.5, 0.5), c="#a3482a", c2="#8f3d24", r=0.52, e=("#c98a68", 0.5)),
    "MH_VinylYellow": dict(t="Ph_Leather", n="Ph_Leather", s=(0.5, 0.5), c="#cda53c", r=0.52),
    "MH_ShowerPrint": dict(t="W_Ditsy", s=(0.5, 0.5), c="#ffffff", r=0.48),
    # enamel, china, metal, glass
    "MH_EnamelWhite": dict(t="Ph_Smudge", s=(1.2, 1.2), c="#dfddd4", c2="#d6d1c2", k=0.4, r=0.34, e=("#5a4030", 0.35), d=1.1),
    "MH_EnamelCream": dict(t="Ph_Smudge", s=(1.2, 1.2), c="#d9cba4", k=0.4, r=0.36, e=("#5a4030", 0.35), d=1.0),
    "MH_EnamelGreen": dict(t="Ph_Smudge", s=(1.2, 1.2), c="#36503f", k=0.4, r=0.42, e=("#a8a498", 0.6), d=1.0),
    "MH_CeramicWhite": dict(t="Ph_Smudge", s=(1.0, 1.0), c="#e6e3da", k=0.25, r=0.20, d=0.8),
    "MH_CeramicBath": dict(t="Ph_Smudge", s=(1.0, 1.0), c="#e4e1d7", k=0.35, r=0.22, d=1.2),
    "MH_CeramicAvocado": dict(t="Ph_Smudge", s=(1.0, 1.0), c="#8f9b5d", k=0.35, r=0.22, d=1.2),
    "MH_CeramicPink": dict(t="Ph_Smudge", s=(1.0, 1.0), c="#d6a49a", k=0.35, r=0.22, d=1.2),
    "MH_CeramicBlue": dict(t="Ph_Smudge", s=(1.0, 1.0), c="#8badba", k=0.35, r=0.22, d=1.2),
    "MH_CeramicTeal": dict(t="Ph_Smudge", s=(0.4, 0.4), c="#346b6d", c2="#9a4c34", k=0.5, r=0.24, d=0.8),
    "MH_BathPanel": dict(t="Ph_Smudge", s=(1.0, 1.0), c="#d9d4c6", k=0.6, r=0.45, e=("#8f7d62", 0.5), d=1.2),
    "MH_BathPanelWood": dict(t="Ph_Teak", n="Ph_Teak", s=TEAK, c="#a87a48", r=0.52, e=("#d0ab78", 0.5), d=1.0),
    "MH_Chrome": dict(t="Ph_Smudge", s=(0.6, 0.6), c="#c9c9c8", k=0.4, r=0.24, m=1.0, e=("#7a5a40", 0.25)),
    "MH_Steel": dict(t="Ph_Smudge", s=(0.6, 0.6), c="#a9a9a6", k=0.5, r=0.40, m=1.0),
    "MH_Alu": dict(t="Ph_Smudge", s=(0.6, 0.6), c="#b5b5b1", k=0.6, r=0.48, m=1.0),
    "MH_Brass": dict(t="Ph_Smudge", s=(0.4, 0.4), c="#a5823e", k=0.7, r=0.42, m=1.0, e=("#d8bc78", 0.6)),
    "MH_Copper": dict(t="Ph_Smudge", s=(0.3, 0.3), c="#9c5c3a", k=0.9, r=0.46, m=1.0, e=("#c9886a", 0.5)),
    "MH_CastIron": dict(t="Ph_Plaster", s=(0.4, 0.4), c="#3c3936", k=0.8, r=0.62, e=("#7a4a2c", 0.6), d=1.0),
    "MH_BlackMetal": dict(t="Ph_Smudge", s=(0.6, 0.6), c="#1c1c1e", k=0.6, r=0.52, e=("#8a8a88", 0.5)),
    "MH_Screen": dict(t="Ph_Smudge", s=(1.0, 1.0), c="#0a0b0d", k=0.4, r=0.16),
    "MH_Mirror": dict(t="Ph_Smudge", s=(1.0, 1.0), c="#cdd2d2", k=0.25, r=0.08, m=1.0, d=0.2),
    "MH_FrostGlass": dict(t="Ph_Smudge", s=(0.5, 0.5), c="#dcd6c2", k=0.3, r=0.32),
    "MH_Bulb": dict(t="Ph_Smudge", s=(0.5, 0.5), c="#e6e4da", k=0.2, r=0.18),
    "MH_BottleGreen": dict(t="Ph_Smudge", s=(0.5, 0.5), c="#24422a", c2="#5a3a1c", k=0.3, r=0.08),
    "MH_BottleBrown": dict(t="Ph_Smudge", s=(0.5, 0.5), c="#4a2c14", k=0.3, r=0.1),
    "MH_Water": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#2e302a", k=0.5, r=0.04, u=0.0),
    # plastic and rubber
    "MH_PlasticBlack": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#18181a", k=0.5, r=0.50, e=("#4a4a4a", 0.4)),
    "MH_PlasticWhite": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#dcdad0", k=0.4, r=0.48, d=1.0),
    "MH_PlasticCream": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#d0c39c", k=0.5, r=0.50, d=1.0),
    "MH_PlasticRed": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#ab2b22", k=0.4, r=0.48),
    "MH_PlasticBlue": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#325f9c", k=0.4, r=0.48),
    "MH_PlasticYellow": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#d8a62a", k=0.4, r=0.48),
    "MH_PlasticGreen": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#437c44", k=0.4, r=0.48),
    "MH_Rubber": dict(t="Ph_Smudge", s=(0.4, 0.4), c="#1f1f1f", k=0.6, r=0.8, e=("#4a4844", 0.5)),
    "MH_BalloonRed": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#b72c26", c2="#d6a52c", k=0.15, r=0.30, d=0.1),
    "MH_BootYellow": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#d6a825", c2="#b03a2c", k=0.3, r=0.40),
    "MH_ShoeRed": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#a02f28", c2="#33507e", k=0.5, r=0.55),
    "MH_BikeGreen": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#23503f", c2="#8f2c22", k=0.5, r=0.40, e=("#9a968c", 0.6)),
    # paper, card, books, food
    "MH_Paper": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#ddd8c8", k=0.5, r=0.9),
    "MH_Page": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#e2dcc8", k=0.6, r=0.9),
    "MH_PaperNews": dict(t="Ph_Smudge", s=(0.3, 0.3), c="#bab6a9", k=0.8, r=0.95),
    "MH_PaperRoll": dict(t="W_Damask", s=(0.53, 0.53), c="#ffffff", r=0.85),
    "MH_PaperShade": dict(t="Ph_Smudge", s=(0.6, 0.6), c="#e8e1cd", k=0.4, r=0.9),
    "MH_Shade": dict(t="Ph_Linen", n="Ph_Linen", s=(0.3, 0.3), c="#cfbb8c", c2="#a85c3c", k=0.5, r=0.9),
    "MH_Tape": dict(t="Ph_Smudge", s=(0.3, 0.3), c="#c4b184", k=0.5, r=0.52),
    "MH_Cardboard": dict(t="Cardboard", s=(1.0, 1.0), c="#ffffff", r=0.9, e=("#e0c49c", 0.5)),
    "MH_CardboardPlain": dict(t="Ph_Smudge", s=(0.5, 0.5), c="#ab845a", k=0.7, r=0.9),
    "MH_Pictures2": dict(t="Pictures2", s=0, c="#ffffff", r=0.50, d=0.3),
    "MH_Pictures": dict(t="Pictures", s=0, c="#ffffff", r=0.50, d=0.3),
    "MH_RugRoads": dict(t="RugRoads", n="Carpet", s=0, c="#ffffff", r=0.98, d=0.4),
    "MH_RugPersian": dict(t="RugPersian", n="Carpet", s=0, c="#ffffff", r=0.98, d=0.4),
    "MH_Drawings": dict(t="Drawings", s=0, c="#ffffff", r=0.85, d=0.25, u=0.3),
    "MH_BookRed": dict(t="Ph_Smudge", s=(0.2, 0.2), c="#80302a", c2="#5a2430", k=0.8, r=0.7, e=("#c9b090", 0.6)),
    "MH_BookBlue": dict(t="Ph_Smudge", s=(0.2, 0.2), c="#34506e", c2="#26343f", k=0.8, r=0.7, e=("#b8b8b0", 0.6)),
    "MH_BookGreen": dict(t="Ph_Smudge", s=(0.2, 0.2), c="#435e48", c2="#6b6f3c", k=0.8, r=0.7, e=("#c0b898", 0.6)),
    "MH_BookCream": dict(t="Ph_Smudge", s=(0.2, 0.2), c="#cbbd97", c2="#d8a03c", k=0.8, r=0.7, e=("#8a7350", 0.6)),
    "MH_BookBlack": dict(t="Ph_Smudge", s=(0.2, 0.2), c="#2a2a2c", c2="#7a4a24", k=0.8, r=0.6, e=("#a8a090", 0.6)),
    "MH_PackRed": dict(t="Ph_Smudge", s=(0.3, 0.3), c="#b03a2a", k=0.5, r=0.5),
    "MH_PackYellow": dict(t="Ph_Smudge", s=(0.3, 0.3), c="#d8a93a", k=0.5, r=0.5),
    "MH_PackBlue": dict(t="Ph_Smudge", s=(0.3, 0.3), c="#3f6a94", k=0.5, r=0.5),
    "MH_PackPink": dict(t="Ph_Smudge", s=(0.3, 0.3), c="#c97a96", k=0.5, r=0.5),
    "MH_WrapStripe": dict(t="W_Stripe", s=(0.2, 0.2), c="#ffffff", r=0.55),
    "MH_CanPrint": dict(t="Ph_Smudge", s=(0.3, 0.3), c="#3a6aa8", c2="#b03a2a", k=0.5, r=0.40, m=0.6),
    "MH_Icing": dict(t="Ph_Smudge", s=(0.3, 0.3), c="#f0e7dc", k=0.3, r=0.6),
    "MH_Ivory": dict(t="Ph_Smudge", s=(0.3, 0.3), c="#e4dabc", k=0.5, r=0.36),
    "MH_SuitBrown": dict(t="Ph_Leather", n="Ph_Leather", s=(0.5, 0.5), c="#74492a", c2="#2f3f4a", r=0.62, e=("#b08a60", 0.7)),
    # living and raw
    "MH_Leaf": dict(t="Ph_Smudge", s=(0.3, 0.3), c="#4f7038", c2="#74803c", k=0.7, r=0.55),
    "MH_Terracotta": dict(t="Ph_Smudge", s=(0.4, 0.4), c="#ab6340", k=0.8, r=0.85),
    "MH_Soil": dict(t="Ph_Plaster", s=(0.3, 0.3), c="#4a3828", r=0.95),
    "MH_WetPaint": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#a9bd9c", k=0.2, r=0.22, u=0.2),
    "MH_PlasterRaw": dict(t="Ph_Plaster", n="Ph_Plaster", s=(0.9, 0.9), c="#ddd6c8", r=0.95, k=0.8, u=0.3),
    "MH_Rubble": dict(t="Ph_Fracture", n="Ph_Fracture", s=(0.9, 0.9), c="#c9c1b2", r=0.96, k=0.6, u=0.9),
    "MH_Hardboard": dict(t="Ph_Smudge", s=(0.7, 0.7), c="#7c5a3a", k=0.8, r=0.75, d=0.9),
    "MH_Block": dict(t="Ph_Concrete", n="Ph_Concrete", s=(1.6, 1.6), c="#a29c90", r=0.96, k=0.9),
    "MH_BrickRaw": dict(t="Ph_Plaster", n="Ph_Plaster", s=(0.5, 0.5), c="#a35439", r=0.95),
    "MH_Concrete": dict(t="Ph_Concrete", n="Ph_Concrete", s=(2.4, 2.4), c="#a7a398", r=0.92, k=0.75, e=("#c9c4b6", 0.5), d=1.0),
    "MH_Rebar": dict(t="Ph_Fracture", s=(0.25, 0.25), c="#a9785a", c2="#98705a", k=1.0, r=0.90, e=("#8d867a", 0.9), d=2.2, u=0.3),      # dark rust, mill scale, cement paste
    "MH_HardHat": dict(t="Ph_Smudge", s=(0.8, 0.8), c="#e4e2da", k=0.4, r=0.42, d=0.9),
    "MH_HiVis": dict(t="Ph_Hessian", n="Ph_Hessian", s=(0.2, 0.2), c="#d9e23a", r=0.8, k=0.6),
    "MH_VialGreen": dict(t="Ph_Smudge", s=(0.4, 0.4), c="#a8d84a", k=0.2, r=0.08),
    "MH_Fracture": dict(t="Ph_Fracture", n="Ph_Fracture", s=(0.9, 0.9), c="#ffffff", r=0.95, u=0.5),
    "MH_Insulation": dict(t="Ph_Terry", n="Ph_Terry", s=(0.3, 0.12), c="#d9ae3e", c2="#d98f84", r=0.98, u=0.25, d=0.9),
}

for _n, _m in MATERIALS.items():
    if _n.startswith(("MH_Fab", "MH_Lace", "MH_Shade")):
        _m.setdefault("d", 0.36)                 # cloth soaks up less grime in its folds than a crack in wood does
        _m.setdefault("u", 0.75)
    _m.setdefault("u", 0.95)

LININGS = {
    # wallpapers (one roll is 0.53 m wide)
    "MW_Rosebud": dict(t="W_Rosebud", n="Ph_Paper", f="#efe0b8"),
    "MW_Orange70": dict(t="W_Orange70", n="Ph_Paper", f="#e8d6ac"),
    "MW_Damask": dict(t="W_Damask", n="Ph_Paper", f="#e6d3a4"),
    "MW_DamaskGreen": dict(t="W_Damask", c="#9fb48c", n="Ph_Paper", f="#e6dab0"),
    "MW_Stripe": dict(t="W_Stripe", n="Ph_Paper", f="#ead9b0"),
    "MW_Stars": dict(t="W_Stars", n="Ph_Paper", f="#e8e2cc"),
    "MW_Balloons": dict(t="W_Balloons", n="Ph_Paper", f="#f0e6c6"),
    "MW_Trellis": dict(t="W_Trellis", n="Ph_Paper", f="#e9ddb6"),
    "MW_GeoGrey": dict(t="W_GeoGrey", n="Ph_Paper", f="#f2ecdc"),
    "MW_Leaves": dict(t="W_Leaves", n="Ph_Paper", f="#efe8d0"),
    "MW_Fruit": dict(t="W_Fruit", n="Ph_Paper", f="#ecdcae"),
    "MW_Ditsy": dict(t="W_Ditsy", n="Ph_Paper", f="#efe8cc"),
    "MW_Grasscloth": dict(t="W_Grasscloth", n="Ph_Paper", f="#ead9b4"),
    "MW_Ticking": dict(t="W_Ticking", n="Ph_Paper", f="#ecdfba"),
    "MW_Birds": dict(t="W_Birds", n="Ph_Paper", f="#ebe2c2"),
    "MW_Flower70": dict(t="W_Flower70", n="Ph_Paper", f="#e8dab0"),
    # painted woodchip and painted plaster
    "MW_Magnolia": dict(t="Woodchip", n="Woodchip", c="#e4d7b8", f="#ecdcb0", g=0.88),
    "MW_ChipTerra": dict(t="Woodchip", n="Woodchip", c="#b5694a", f="#ecdcc0", g=0.88),
    "MW_ChipLilac": dict(t="Woodchip", n="Woodchip", c="#8d7f9e", f="#ece2cc", g=0.88),
    "MW_PaintSage": dict(t="Ph_Wall", n="Ph_Wall", s=2.0, c="#a3b08d", f="#ece2c4", g=0.90),
    "MW_PaintNavy": dict(t="Ph_Wall", n="Ph_Wall", s=2.0, c="#33455c", f="#eee6d2", g=0.90),
    "MW_PaintYellow": dict(t="Ph_Wall", n="Ph_Wall", s=2.0, c="#e3c56c", f="#efe2bc", g=0.90),
    "MW_PaintWhite": dict(t="Ph_Wall", n="Ph_Wall", s=2.0, c="#e6e2d6", f="#efe4c8", g=0.90),
    "MW_PaintBlue": dict(t="Ph_Wall", n="Ph_Wall", s=2.0, c="#8fb0c0", f="#ece4c8", g=0.90),
    "MW_PaintPink": dict(t="Ph_Wall", n="Ph_Wall", s=2.0, c="#d9a6a0", f="#eee0c4", g=0.90),
    "MW_PaintLobby": dict(t="Ph_Wall", n="Ph_Wall", s=2.0, c="#5e7566", f="#e6dcbe", g=0.86),
    "MW_PaintCream": dict(t="Ph_Wall", n="Ph_Wall", s=2.0, c="#dccba2", f="#e6d6ac", g=0.86),
    # wall tiles
    "MW_TileWhite": dict(t="Tile150", n="Tile150", s=0.6, f="#f0e8d4", g=0.24),
    "MW_TileGreen": dict(t="TilePlain", n="TilePlain", s=0.54, c="#9fb08a", f="#ece2c4", g=0.26),
    "MW_TilePink": dict(t="TilePlain", n="TilePlain", s=0.75, c="#e0b2a6", f="#ece2c8", g=0.26),
    "MW_TileBlue": dict(t="TilePlain", n="TilePlain", s=0.54, c="#7fa6b8", f="#ece2c8", g=0.26),
    "MW_TileMetro": dict(t="TileMetro", n="TileMetro", s=0.6, f="#f4eedf", g=0.24),
    "MW_TileBeige": dict(t="Tile150", n="Tile150", s=0.8, c="#d8c09a", f="#ecdfbe", g=0.28),
    "MW_TileOrange": dict(t="TilePlain", n="TilePlain", s=0.54, c="#c8743a", f="#ead8b4", g=0.28),
    # floors
    "MF_Axminster": dict(t="CarpetAxminster", n="Carpet", s=0.9, f="#e8d8bc", g=0.98),
    "MF_CarpetBeige": dict(t="Ph_Carpet", n="Ph_Carpet", s=0.6, c="#c4ab86", f="#e8dcc0", g=0.98),
    "MF_CarpetBlue": dict(t="Ph_Carpet", n="Ph_Carpet", s=0.6, c="#6f8aa8", f="#e8dcc0", g=0.98),
    "MF_CarpetGreen": dict(t="Ph_Carpet", n="Ph_Carpet", s=0.6, c="#7d8c5e", f="#e8dcc0", g=0.98),
    "MF_CarpetGrey": dict(t="Ph_Carpet", n="Ph_Carpet", s=0.6, c="#8c8a86", f="#ece4d2", g=0.98),
    "MF_CarpetRust": dict(t="Ph_Carpet", n="Ph_Carpet", s=0.6, c="#b0663e", f="#e8dcc0", g=0.98),
    "MF_CarpetPink": dict(t="Ph_Carpet", n="Ph_Carpet", s=0.6, c="#c08c8c", f="#e8dcc0", g=0.98),
    "MF_Lino70": dict(t="Lino70", s=1.2, f="#e8d8b4", g=0.52),
    "MF_LinoCheck": dict(t="LinoCheck", s=1.2, f="#ece2c8", g=0.50),
    "MF_LinoGreen": dict(t="LinoCheck", s=0.9, c="#a8bc94", f="#ece2c8", g=0.52),
    "MF_LinoRed": dict(t="LinoCheck", s=1.2, c="#c8826a", f="#ece2c8", g=0.50),
    "MF_Laminate": dict(t="Ph_Laminate", n="Ph_Laminate", s=1.7, f="#f0e6d0", g=0.54),
    "MF_Boards": dict(t="Ph_Boards", n="Ph_Boards", s=2.0, c="#d9cdbd", f="#e6d8bc", g=0.70),
    "MF_Parquet": dict(t="Ph_Herringbone", n="Ph_Herringbone", s=3.0, f="#ece0c4", g=0.56),
    "MF_Quarry": dict(t="TilePlain", n="TilePlain", s=0.75, c="#8f4a36", f="#e6d8bc", g=0.62),
    # ceilings
    "MC_White": dict(t="Ph_Wall", n="Ph_Wall", s=2.0, c="#e2ddcf", f="#ecdfbe", g=0.90),
    "MC_Nicotine": dict(t="Woodchip", n="Woodchip", c="#d9c79c", f="#e2cd94", g=0.88),
    "MC_Chip": dict(t="Woodchip", n="Woodchip", c="#e0dac8", f="#ecdfbe", g=0.88),
    "MC_Blue": dict(t="Ph_Wall", n="Ph_Wall", s=2.0, c="#a9c0c8", f="#ece2c8", g=0.90),
    # joinery that belongs to the shell
    "MW_Skirting": dict(t="Ph_Smudge", s=1.1, c="#dcd6c6", f="#e6d8b4", g=0.55),
    "MW_SkirtingBrown": dict(t="Ph_Oak", n="Ph_Oak", s=1.1, c="#6b4326", f="#e6d8b8", g=0.56),
}

# what a flat's fittings and furniture are covered in
FINISHES = {
    "Sofa_A:Brown": {}, "Sofa_A:Grey": {"MH_FabBrown": "MH_FabGrey"}, "Sofa_A:Green": {"MH_FabBrown": "MH_FabGreen"},
    "Sofa_A:Red": {"MH_FabBrown": "MH_FabRed"}, "Sofa_A:Roses": {"MH_FabBrown": "MH_FabRoses"}, "Sofa_A:Leather": {"MH_FabBrown": "MH_Leather"},
    "Sofa_A:Teal": {"MH_FabBrown": "MH_FabTeal"}, "Sofa_A:Cream": {"MH_FabBrown": "MH_FabCream"},
    "Armchair_A:Green": {}, "Armchair_A:Roses": {"MH_FabGreen": "MH_FabRoses"}, "Armchair_A:Red": {"MH_FabGreen": "MH_FabRed"},
    "Armchair_A:Mustard": {"MH_FabGreen": "MH_FabMustard"}, "Armchair_A:Plaid": {"MH_FabGreen": "MH_FabPlaid"},
    "Duvet_Double:Ditsy": {}, "Duvet_Double:Geo": {"MH_FabDuvet": "MH_FabGeo"}, "Duvet_Double:Roses": {"MH_FabDuvet": "MH_FabRoses"},
    "Duvet_Double:Red": {"MH_FabDuvet": "MH_FabRed"}, "Duvet_Double:Leaves": {"MH_FabDuvet": "MH_FabLeaves"},
    "Duvet_Single:Ditsy": {}, "Duvet_Single:Stars": {"MH_FabDuvet": "MH_FabStars"}, "Duvet_Single:Navy": {"MH_FabDuvet": "MH_FabNavy"},
    "Duvet_Single:Plaid": {"MH_FabDuvet": "MH_FabPlaid"}, "Duvet_Single:Orange": {"MH_FabDuvet": "MH_FabOrange70"}, "Duvet_Single:Roses": {"MH_FabDuvet": "MH_FabRoses"},
    "Chair_B:Red": {}, "Chair_B:Yellow": {"MH_Vinyl": "MH_VinylYellow"}, "Chair_A:White": {"MH_WoodPine": "MH_WoodWhite"},
    "Chair_A:Dark": {"MH_WoodPine": "MH_WoodDark"}, "Table_A:Dark": {"MH_WoodPine": "MH_WoodDark"}, "Table_A:White": {"MH_WoodPine": "MH_WoodWhite"},
    "Chest_A:White": {"MH_WoodPine": "MH_WoodWhite"}, "Drawer_A:White": {"MH_WoodPine": "MH_WoodWhite"}, "Chest_A:Dark": {"MH_WoodPine": "MH_WoodDark"},
    "Drawer_A:Dark": {"MH_WoodPine": "MH_WoodDark"}, "Nightstand_A:White": {"MH_WoodDark": "MH_WoodWhite"}, "Nightstand_A:Pine": {"MH_WoodDark": "MH_WoodPine"},
    "Bed_Double:Pine": {"MH_WoodDark": "MH_WoodPine"}, "Bed_Double:White": {"MH_WoodDark": "MH_WoodWhite"}, "Bed_Single:White": {"MH_WoodPine": "MH_WoodWhite"},
    "Desk_A:White": {"MH_WoodOak": "MH_WoodWhite"}, "Bookcase_A:White": {"MH_WoodOak": "MH_WoodWhite"}, "Bookcase_A:Dark": {"MH_WoodOak": "MH_WoodDark"},
    "Cushion_A:Print": {}, "Cushion_A:Red": {"MH_FabPrint": "MH_FabRed"}, "Cushion_A:Teal": {"MH_FabPrint": "MH_FabTeal"}, "Cushion_A:Geo": {"MH_FabPrint": "MH_FabGeo"},
    "Cushion_A:Mustard": {"MH_FabPrint": "MH_FabMustard"},
    "Towel_A:Blue": {"MH_FabTowel": "MH_FabBlue"}, "Towel_A:Red": {"MH_FabTowel": "MH_FabRed"},
}
FINISHES["Duvet_Over:Geo"] = {"MH_FabRoses": "MH_FabGeo"}
KITCHENS = {"Cream": ("MH_KitchenDoor", "MH_Worktop"), "Blue": ("MH_KitchenBlue", "MH_Worktop"), "Grey": ("MH_KitchenGrey", "MH_WorktopDark"),
            "Orange": ("MH_KitchenOrange", "MH_Worktop"), "Pine": ("MH_WoodPine", "MH_WorktopDark"), "Green": ("MH_KitchenGreen", "MH_Worktop")}
SUITES = {"White": ("MH_CeramicBath", "MH_BathPanel"), "Avocado": ("MH_CeramicAvocado", "MH_BathPanel"), "Pink": ("MH_CeramicPink", "MH_BathPanel"),
          "Blue": ("MH_CeramicBlue", "MH_BathPanel"), "Pine": ("MH_CeramicBath", "MH_BathPanelWood")}
CURTAINS = {"Terra": None, "Leaves": "MH_FabLeaves", "Orange70": "MH_FabOrange70", "Roses": "MH_FabRoses", "Navy": "MH_FabNavy", "Teal": "MH_FabTeal", "Cream": "MH_FabCream",
            "Stars": "MH_FabStars", "Geo": "MH_FabGeo", "Red": "MH_FabRed", "Mustard": "MH_FabMustard", "Green": "MH_FabGreen", "Ditsy": "MH_FabDitsy", "Grey": "MH_FabGrey"}
for _u in ("Kitchen_Base", "Kitchen_Drawers", "Kitchen_Open", "Kitchen_Sink", "Kitchen_Wall", "Kitchen_Wall_Open"):
    for _k, (_d, _w) in KITCHENS.items():
        FINISHES["%s:%s" % (_u, _k)] = {"MH_KitchenDoor": _d, "MH_Worktop": _w}
for _u in ("Bath_A", "Toilet_A", "Basin_A"):
    for _k, (_c, _p) in SUITES.items():
        FINISHES["%s:%s" % (_u, _k)] = {"MH_CeramicBath": _c, "MH_BathPanel": _p}
for _u in ("Curtain_Short", "Curtain_Long", "Curtain_GableL", "Curtain_GableR"):
    for _k, _c in CURTAINS.items():
        FINISHES["%s:%s" % (_u, _k)] = {"MH_FabCurtain": _c} if _c else {}
for _u in ("Towel_GableL", "Towel_GableR"):
    for _k in ("Blue", "Red", "Yellow"):
        FINISHES["%s:%s" % (_u, _k)] = {"MH_FabTowel": "MH_Fab" + _k}
for _k, _c in (("White", None), ("Green", "W_Leaves"), ("Stars", "W_Stars")):
    FINISHES["ShowerCurtain_A:%s" % _k] = {} if _c is None else {"MH_ShowerPrint": "MH_FabLeaves" if _k == "Green" else "MH_FabStars"}

# Where the block broke, read off the building kit's own meshes (SM_HC_Floor_Broken_A/B/C, SM_HC_Wall_Solid_Broken_Hi/Lo):
# the slab's edge as (x, y) across a 3 m bay, the brick ends as (height, how far the wall still runs).
FLOOR_BREAK = {
    "A": ((0.0, 1.977), (0.139, 2.079), (0.416, 2.017), (0.585, 1.756), (0.95, 1.506), (1.091, 1.546), (1.221, 1.356), (1.497, 1.343), (1.921, 1.1), (2.306, 1.1), (2.458, 1.318), (2.65, 1.542), (2.869, 1.529), (3.0, 1.476)),
    "B": ((0.0, 1.739), (0.009, 1.727), (0.402, 1.704), (0.833, 1.929), (1.043, 1.932), (1.258, 2.171), (1.501, 1.798), (1.732, 1.691), (1.945, 1.771), (2.335, 2.3), (2.746, 2.101), (3.0, 1.884)),
    "C": ((0.0, 1.886), (0.289, 1.921), (0.491, 1.977), (0.898, 1.965), (1.052, 1.926), (1.232, 2.152), (1.48, 2.089), (1.747, 1.969), (2.188, 2.204), (2.363, 2.138), (2.586, 2.175), (2.766, 2.3), (2.951, 2.3), (3.0, 2.3)),
}
BRICK_HI = ((0.0, 1.978), (0.06, 1.981), (0.14, 2.036), (0.22, 2.159), (0.25, 2.059), (0.317, 2.159), (0.383, 2.259), (0.45, 2.259), (0.517, 2.259), (0.583, 2.159), (0.65, 2.159), (0.717, 2.259), (0.783, 2.259), (0.85, 2.259), (0.917, 2.159), (0.983, 2.059), (1.05, 1.959), (1.117, 1.859), (1.183, 1.859), (1.25, 1.859), (1.317, 1.859), (1.383, 1.959), (1.45, 2.059), (1.517, 2.059), (1.583, 2.059), (1.65, 2.159), (1.717, 2.259), (1.783, 2.259), (1.85, 2.159), (1.917, 2.159), (1.983, 2.259), (2.05, 2.359), (2.117, 2.359), (2.183, 2.359), (2.25, 2.459), (2.317, 2.459), (2.383, 2.559), (2.45, 2.559), (2.517, 2.459), (2.583, 2.359), (2.65, 2.359), (2.717, 2.359), (2.783, 2.359), (2.85, 2.459), (2.917, 2.459), (2.983, 2.359), (3.0, 2.259))
BRICK_LO = ((0.0, 1.417), (0.06, 1.32), (0.14, 1.24), (0.22, 1.197), (0.25, 1.297), (0.317, 1.297), (0.383, 1.197), (0.45, 1.097), (0.517, 1.097), (0.583, 0.997), (0.65, 0.997), (0.717, 0.997), (0.783, 1.097), (0.85, 1.097), (0.917, 1.097), (0.983, 0.997), (1.05, 0.997), (1.117, 1.097), (1.183, 1.197), (1.25, 1.297), (1.317, 1.297), (1.383, 1.297), (1.45, 1.197), (1.517, 1.197), (1.583, 1.197), (1.65, 1.197), (1.717, 1.097), (1.783, 1.097), (1.85, 1.097), (1.917, 1.197), (1.983, 1.197), (2.05, 1.197), (2.117, 1.097), (2.183, 0.997), (2.25, 0.897), (2.317, 0.797), (2.383, 0.797), (2.45, 0.897), (2.517, 0.997), (2.583, 0.897), (2.65, 0.797), (2.717, 0.697), (2.783, 0.597), (2.85, 0.497), (2.917, 0.497), (2.983, 0.497), (3.0, 0.497))
