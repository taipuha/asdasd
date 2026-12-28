#!/usr/bin/env python3
"""
FALLS RP: визуальная доработка четырёх зданий rp_bangclaw_d + перенос
спавна игроков к автовокзалу (по скринам Hammer от пользователя):

  1) АВТОВОКЗАЛ — северо-западное здание X[-384..640] Y[-4528..-3008],
     южный фасад Y=-3072 (первый скрин «без текста», solid #2330):
     внутри здание — глухой объём без пола, поэтому вокзал сделан
     снаружи под существующим навесом (плита Z208..224):
       - вывеска-доска + point_worldtext «АВТОВОКЗАЛ»
       - пилястры у входа, ступени перед фальш-дверями
       - колонны под навесом, клумбы, скамейки, кассы (ticketmachine),
         телефон, часы, билборд, мусорка
       - ретекстур фасада: верх -> tile/tilewall007e, низ -> бетон
       - СПАВНЫ: все info_player_terrorist + 6 новых info_player_start
         переехали на плитку под навесом, лицом к зданию
  2) МЭРИЯ — пара зданий у юга X[416..1824] Y[2176..2688], вход с севера:
     табличка «МЭРИЯ» над входом, верхний ярус фасада перекрашен
     в кирпич, клумбы и скамейки во дворе, фасадный свет.
  3) ПОЛИЦЕЙСКИЙ УЧАСТОК — корпус X[3904..4416] Y[-1152..-384]
     (деревья и скамейки у западной стороны со скрина):
     табличка «ПОЛИЦИЯ» на северном фасаде, бетонный цоколь,
     свет у западного входа, скамейки, телефон, мусорка.
  4) МНОГОЭТАЖКА — корпус X[2880..3584] Y[-2048..-1536] (solid #4490):
     табличка «ЖИЛОЙ ДОМ» на южном фасаде, навес и свет у западного
     входа annex-пристройки, скамейки и мусорка у южного фасада.

Только материалы и пропы, уже присутствующие в карте. Новые браши —
axis-aligned коробки по шаблону этого VMF (нормаль плоскости смотрит
ВНУТРЬ браша), касаются существующей геометрии, но не перекрывают её.

Idempotent: если маркер falls_bldg_marker уже в файле — выход.
Usage: python3 map/tools/bangclaw_buildings_edit.py [path/to/rp_bangclaw_d.vmf]
"""
import re
import sys

sys.path.insert(0, "map/tools")
from vmf_patch import Patcher, find_blocks, entity_info, parse_vec, insert_entity  # noqa: E402

PATH = sys.argv[1] if len(sys.argv) > 1 else "mapsrc/rp_bangclaw_d.vmf"

TILE = "tile/tilewall007e"
DARK = "concrete/concretewall059d"
CONC = "concrete/concretewall001a"
CONC2 = "concrete/concretewall002a"
ROOF = "props/tarpaperroof002a"
CEIL = "plaster/plasterceiling002b"
GRASS = "nature/grassfloor002a"
FLOOR = "tile/tilefloor010a"
BRICK3D = "brick/brickwall003d"

BENCH = "models/props_trainstation/bench_indoor001a.mdl"
TM = "models/props/cs_assault/ticketmachine.mdl"
PAYPHONE = "models/props_trainstation/payphone001a.mdl"
CLOCK = "models/props_trainstation/trainstation_clock001.mdl"
DUMPSTER = "models/props_junk/trashdumpster01a.mdl"
BILLBOARD = "models/props/cs_assault/billboard.mdl"


def fmt(v):
    return str(int(v)) if float(v) == int(v) else ("%g" % v)


def plane_normal(p):
    ax, ay, az = p[1][0] - p[0][0], p[1][1] - p[0][1], p[1][2] - p[0][2]
    bx, by, bz = p[2][0] - p[0][0], p[2][1] - p[0][1], p[2][2] - p[0][2]
    return (ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx)


def main():
    with open(PATH, encoding="utf-8", errors="ignore", newline="") as f:
        text = f.read()
    if "falls_bldg_marker" in text:
        print("already applied, nothing to do")
        return
    nl = "\r\n" if "\r\n" in text else "\n"
    patcher = Patcher(text)
    world = find_blocks(text, "world")[0]

    # ------------------------------------------------------------------
    # box patterns: VMF winding => -cross(p2-p1, p3-p1) is OUTWARD
    # ------------------------------------------------------------------
    BOX_FACES = [
        ("+Z", [("1", "1", "1"), ("1", "0", "1"), ("0", "0", "1")], "[1 0 0 0] 0.25", "[0 1 0 0] 0.25"),
        ("-Z", [("1", "0", "0"), ("1", "1", "0"), ("0", "0", "0")], "[1 0 0 0] 0.25", "[0 1 0 0] 0.25"),
        ("+Y", [("0", "1", "1"), ("0", "1", "0"), ("1", "1", "0")], "[1 0 0 0] 0.25", "[0 0 -1 0] 0.25"),
        ("-Y", [("1", "0", "1"), ("1", "0", "0"), ("0", "0", "0")], "[-1 0 0 0] 0.25", "[0 0 -1 0] 0.25"),
        ("+X", [("1", "1", "1"), ("1", "1", "0"), ("1", "0", "0")], "[0 1 0 0] 0.25", "[0 0 -1 0] 0.25"),
        ("-X", [("0", "0", "1"), ("0", "0", "0"), ("0", "1", "0")], "[0 1 0 0] 0.25", "[0 0 -1 0] 0.25"),
    ]
    _ax = {"X": 0, "Y": 1, "Z": 2}
    for _key, _sym, _u, _v in BOX_FACES:
        _p = [tuple(int(c) for c in pt) for pt in _sym]
        _n = plane_normal(_p)
        _want = [0, 0, 0]
        _want[_ax[_key[1]]] = 1 if _key[0] == "+" else -1
        assert tuple(-v for v in _n) == tuple(_want), (_key, _n)

    max_id = 0
    for m in re.finditer(r'"(?:editorid|id)"\s*"(\d+)"', text):
        max_id = max(max_id, int(m.group(1)))
    next_id = [max_id + 1]

    def nid():
        next_id[0] += 1
        return next_id[0] - 1

    def box_solid(x1, x2, y1, y2, z1, z2, mats):
        bb = (x1, x2, y1, y2, z1, z2)
        lines = ["\tsolid", "\t{"]
        lines.append(f'\t\t"id" "{nid()}"')
        for key, sym, uaxis, vaxis in BOX_FACES:
            pts = []
            for (sx, sy, sz) in sym:
                pts.append("(%s %s %s)" % (
                    fmt(bb[1] if sx == "1" else bb[0]),
                    fmt(bb[3] if sy == "1" else bb[2]),
                    fmt(bb[5] if sz == "1" else bb[4])))
            lines.append("\t\tside")
            lines.append("\t\t{")
            lines.append(f'\t\t\t"id" "{nid()}"')
            lines.append(f'\t\t\t"plane" "{" ".join(pts)}"')
            lines.append('\t\t\t"smoothing_groups" "0"')
            lines.append(f'\t\t\t"material" "{mats.get(key, CONC)}"')
            lines.append(f'\t\t\t"uaxis" "{uaxis}"')
            lines.append(f'\t\t\t"vaxis" "{vaxis}"')
            lines.append('\t\t\t"lightmapscale" "16"')
            lines.append("\t\t}")
        lines.append("\t}")
        return nl.join(lines) + nl

    def allmat(m, top=None, bottom=None):
        d = {"+X": m, "-X": m, "+Y": m, "-Y": m, "+Z": m, "-Z": m}
        if top:
            d["+Z"] = top
        if bottom:
            d["-Z"] = bottom
        return d

    boxes = []

    def add_box(name, bbox, mats):
        boxes.append((name, bbox))
        return box_solid(*bbox, mats)

    all_solids = []

    # ==== 1) АВТОВОКЗАЛ (NW building, facade Y=-3072) ====
    all_solids.append(add_box("st_signboard", (-352, 608, -3072, -3056, 232, 320),
                              allmat(CONC, bottom=CONC2)))
    all_solids.append(add_box("st_pilasterL", (-192, -128, -3072, -3040, 64, 232),
                              allmat(TILE, bottom=CONC)))
    all_solids.append(add_box("st_pilasterR", (320, 368, -3072, -3040, 64, 232),
                              allmat(TILE, bottom=CONC)))
    all_solids.append(add_box("st_step", (-96, 320, -3072, -3000, 64, 80),
                              allmat(CONC, top=FLOOR)))
    # columns under the existing canopy (slab Z208..224, front edge Y=-2400)
    all_solids.append(add_box("st_colL", (-112, -80, -2464, -2432, 64, 208), allmat(DARK)))
    all_solids.append(add_box("st_colR", (336, 368, -2464, -2432, 64, 208), allmat(DARK)))
    # planters along the canopy front edge
    all_solids.append(add_box("st_planter1", (-64, 112, -2512, -2440, 64, 104),
                              allmat(CONC, top=GRASS)))
    all_solids.append(add_box("st_planter2", (176, 320, -2512, -2440, 64, 104),
                              allmat(CONC, top=GRASS)))

    # ==== 2) МЭРИЯ (facade Y=2176) ====
    all_solids.append(add_box("ma_signboard", (944, 1296, 2160, 2176, 260, 324),
                              allmat(CONC, bottom=CONC2)))
    all_solids.append(add_box("ma_flowerL", (880, 1010, 2112, 2168, 56, 84),
                              allmat(CONC, top=GRASS)))
    all_solids.append(add_box("ma_flowerR", (1300, 1430, 2064, 2168, 56, 84),
                              allmat(CONC, top=GRASS)))

    # ==== 3) ПОЛИЦИЯ (north facade Y=-1152, west facade X=3904) ====
    all_solids.append(add_box("po_signboard", (3968, 4352, -1168, -1152, 264, 328),
                              allmat(CONC, bottom=CONC2)))
    all_solids.append(add_box("po_plinthN", (3904, 4416, -1168, -1152, 64, 112), allmat(DARK)))
    all_solids.append(add_box("po_plinthW", (3888, 3904, -1152, -384, 64, 112), allmat(DARK)))

    # ==== 4) МНОГОЭТАЖКА (south facade Y=-1536, west entrance X=2880) ====
    all_solids.append(add_box("mn_signboard", (2992, 3472, -1536, -1520, 316, 368),
                              allmat(CONC, bottom=CONC2)))
    all_solids.append(add_box("mn_canopy", (2704, 2880, -2304, -2016, 200, 216),
                              {"+Z": ROOF, "-Z": CEIL, "+Y": DARK, "-Y": DARK,
                               "+X": DARK, "-X": DARK}))
    all_solids.append(add_box("mn_post1", (2712, 2728, -2288, -2272, -40, 200), allmat(DARK)))
    all_solids.append(add_box("mn_post2", (2712, 2728, -2152, -2136, -40, 200), allmat(DARK)))

    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i][1], boxes[j][1]
            if not (a[1] <= b[0] or b[1] <= a[0] or a[3] <= b[2] or b[3] <= a[2]
                    or a[5] <= b[4] or b[5] <= a[4]):
                print(f"WARNING overlap: {boxes[i][0]} vs {boxes[j][0]}")

    patcher.edit(world["close"], world["close"], "".join(all_solids))

    # ------------------------------------------------------------------
    # retexture: outward Y faces only, per-building plane/material bands
    # VMF winding: cross normal -Y <=> outward +Y (station facades),
    #              cross normal +Y <=> outward -Y (meriya north face)
    # ------------------------------------------------------------------
    solids = [b for b in find_blocks(text, "solid")
              if world["start"] < b["start"] < world["close"]]
    side_by_solid = {}
    for sb in find_blocks(text, "side"):
        for sol in solids:
            if sol["start"] < sb["start"] < sol["close"]:
                side_by_solid.setdefault(id(sol), []).append(sb)
                break

    # (plane_y, cross_sign_y, materials, zmin, zmax, xmin, xmax, newmat)
    RULES = [
        (-3072, -1, {"metal/metalwall004a"}, 200, 320, -400, 660, TILE),    # station upper
        (-3072, -1, {"metal/metalwall004c"}, 64, 200, -400, 660, DARK),     # station plinth
        (2176, +1, {"concrete/concreteceiling003a"}, 336, 504, 384, 1856, BRICK3D),  # meriya top tier
    ]
    # station setback band above Z320 is a wedge: its visible face is the
    # sloped metalwall004e plane (Y -3072..-3008, Z 320..448) — match by
    # containing box instead of an axis plane.
    BOX_RULES = [
        ((-384, 640, -3072, -3008, 320, 448), {"metal/metalwall004e"}, TILE),
    ]
    changed = 0
    for sol in solids:
        for sb in side_by_solid.get(id(sol), []):
            kvs, by = entity_info(text, sb)
            kv = {k: v["value"] for k, v in by.items()}
            mat = kv.get("material")
            spts = [tuple(float(x) for x in pt.split())
                    for pt in re.findall(r"\(([^)]+)\)", kv.get("plane", ""))]
            if len(spts) != 3:
                continue
            n = plane_normal(spts)
            fy = spts[0][1]
            fzmin, fzmax = min(p[2] for p in spts), max(p[2] for p in spts)
            fxmin, fxmax = min(p[0] for p in spts), max(p[0] for p in spts)
            newmat = None
            # box rules first: the station wedge slope face is not
            # axis-aligned, so it must not be skipped by the normal test
            for (bx0, bx1, by0, by1, bz0, bz1), mats, nm in BOX_RULES:
                if mat not in mats:
                    continue
                if all(bx0 - 0.01 <= p[0] <= bx1 + 0.01
                       and by0 - 0.01 <= p[1] <= by1 + 0.01
                       and bz0 - 0.01 <= p[2] <= bz1 + 0.01 for p in spts):
                    newmat = nm
                    break
            if newmat is None and (abs(n[0]) > 1e-6 or abs(n[2]) > 1e-6 or n[1] == 0):
                continue
            for (py, sgn, mats, z0, z1, x0, x1, nm) in (RULES if newmat is None else []):
                if mat not in mats:
                    continue
                if abs(fy - py) > 0.01 or (1 if n[1] > 0 else -1) != sgn:
                    continue
                if fzmin < z0 - 0.01 or fzmax > z1 + 0.01:
                    continue
                if fxmin < x0 - 0.01 or fxmax > x1 + 0.01:
                    continue
                newmat = nm
                break
            if newmat is not None:
                mkv = by["material"]
                patcher.edit(mkv["v_start"], mkv["v_end"], newmat)
                changed += 1
    print(f"retextured {changed} facade faces")

    text2 = patcher.apply()
    with open(PATH, "w", encoding="utf-8", newline="") as f:
        f.write(text2)
    print(f"phase 1 done: {len(all_solids)} new brushes")

    # ------------------------------------------------------------------
    # phase 2: entities (spawns, props, lights, worldtexts)
    # ------------------------------------------------------------------
    with open(PATH, encoding="utf-8", errors="ignore", newline="") as f:
        text = f.read()
    p2 = Patcher(text)
    world2 = find_blocks(text, "world")[0]

    def prop(model, origin, yaw=0):
        insert_entity(p2, text, world2, "prop_static", [
            ("angles", f"0 {fmt(yaw)} 0"),
            ("skin", "0"),
            ("solid", "6"),
            ("model", model),
            ("fademindist", "-1"),
            ("fademaxdist", "0"),
            ("screenspacefade", "0"),
            ("ignorenormals", "0"),
            ("disableselfshadowing", "0"),
            ("disablevertexlighting", "0"),
            ("disableshadows", "0"),
            ("fadescale", "1"),
            ("maxdxlevel", "0"),
            ("mindxlevel", "0"),
        ], origin=origin)

    # ---- spawns: move all terrorists to the station plaza (brickwalk top Z=72)
    ents = []
    for blk in find_blocks(text, "entity"):
        kvs, by = entity_info(text, blk)
        e = {k: v["value"] for k, v in by.items()}
        if e.get("classname") == "info_player_terrorist":
            ents.append((blk, by, parse_vec(e.get("origin", ""))))
    ents.sort(key=lambda t: ((t[2][0] if t[2] else 0), (t[2][1] if t[2] else 0)))
    print(f"moving {len(ents)} terrorist spawns to the bus station plaza")
    COLS = [-96, -16, 64, 144, 224, 304]
    ROWS = [-2984, -2904]
    spots = [(x, y) for y in ROWS for x in COLS]
    for i, (blk, by, _org) in enumerate(ents):
        x, y = spots[i % len(spots)]
        p2.set_kv(blk, by, "origin", f"{x} {y} 72")
        p2.set_kv(blk, by, "angles", "0 270 0")
    for x in COLS:  # info_player_start over the first row (GMod/DarkRP)
        insert_entity(p2, text, world2, "info_player_start",
                      [("angles", "0 270 0")], origin=f"{x} {ROWS[0]} 72")

    # ---- props: автовокзал
    prop(TM, "-48 -3036 80", yaw=90)          # on the entrance step
    prop(TM, "288 -3036 80", yaw=90)
    prop(PAYPHONE, "340 -2960 72", yaw=90)
    prop(CLOCK, "-160 -3032 180", yaw=90)     # on the west pilaster
    for x in (16, 160, 304):
        prop(BENCH, f"{x} -2592 72", yaw=180)
    prop(BILLBOARD, "640 -2920 64", yaw=270)
    prop(DUMPSTER, "512 -2960 64", yaw=0)

    # ---- props: мэрия
    prop(BENCH, "1000 2000 64", yaw=90)
    prop(BENCH, "1240 2000 64", yaw=90)

    # ---- props: полицейский участок
    prop(BENCH, "3800 -680 72", yaw=180)
    prop(BENCH, "3800 -880 72", yaw=180)
    prop(PAYPHONE, "3864 -768 72", yaw=180)
    prop(DUMPSTER, "4448 -500 72", yaw=0)

    # ---- props: многоэтажка
    prop(BENCH, "3040 -1408 64", yaw=270)
    prop(BENCH, "3400 -1408 64", yaw=270)
    prop(PAYPHONE, "2896 -1464 64", yaw=270)
    prop(DUMPSTER, "3520 -1440 64", yaw=0)

    # ---- lights (templates cloned from the map itself)
    tpl_spot = None
    tpl_light = None
    for blk in find_blocks(text, "entity"):
        kvs, by = entity_info(text, blk)
        e = {k: v["value"] for k, v in by.items()}
        if e.get("classname") == "light_spot" and tpl_spot is None:
            tpl_spot = [(k, v) for k, v in e.items()
                        if k not in ("id", "editorid", "origin", "classname", "angles",
                                     "_light", "_distance", "_cone", "inner_cone")
                        and not k.startswith("target")]
        if e.get("classname") == "light" and tpl_light is None:
            tpl_light = [(k, v) for k, v in e.items()
                         if k not in ("id", "editorid", "origin", "classname", "angles",
                                      "_light", "_distance")
                         and not k.startswith("target")]
        if tpl_spot and tpl_light:
            break

    def spot(origin, angles, light, dist, cone=70, inner=35):
        kv = list(tpl_spot or [])
        kv += [("angles", angles), ("_light", light),
               ("_distance", str(dist)), ("_cone", str(cone)), ("_inner_cone", str(inner))]
        insert_entity(p2, text, world2, "light_spot", kv, origin=origin)

    def point(origin, light, dist):
        kv = list(tpl_light or [])
        kv += [("angles", "0 0 0"), ("_light", light), ("_distance", str(dist))]
        insert_entity(p2, text, world2, "light", kv, origin=origin)

    spot("128 -2944 150", "25 270 0", "255 235 200 260", 700, cone=45, inner=25)  # station sign wash
    point("128 -2680 180", "255 228 190 200", 512)                                # under canopy
    spot("960 2148 300", "-50 270 0", "255 235 200 250", 500)                     # meriya
    spot("1280 2148 300", "-50 270 0", "255 235 200 250", 500)
    point("1120 2080 240", "255 235 200 200", 600)
    spot("3876 -680 240", "-55 180 0", "255 238 205 250", 500)                    # police west
    spot("3876 -880 240", "-55 180 0", "255 238 205 250", 500)
    point("3800 -768 220", "255 238 205 200", 700)
    spot("2852 -2161 248", "-65 180 0", "255 232 195 250", 420)                   # mnogo entrance
    point("2780 -2161 170", "255 232 195 200", 512)

    # ---- worldtext signs (GMod point_worldtext, March 2025+)
    # yaw convention: text normal +Y -> 90, -Y -> 270
    insert_entity(p2, text, world2, "point_worldtext", [
        ("angles", "0 90 0"),
        ("targetname", "falls_bldg_marker"),
        ("message", "АВТОВОКЗАЛ"),
        ("color", "235 225 195"),
        ("font size", "64"),
    ], origin="128 -3046 276")
    insert_entity(p2, text, world2, "point_worldtext", [
        ("angles", "0 270 0"),
        ("targetname", "falls_bldg_marker2"),
        ("message", "МЭРИЯ"),
        ("color", "235 225 195"),
        ("font size", "56"),
    ], origin="1120 2150 292")
    insert_entity(p2, text, world2, "point_worldtext", [
        ("angles", "0 270 0"),
        ("targetname", "falls_bldg_marker3"),
        ("message", "ПОЛИЦИЯ"),
        ("color", "235 225 195"),
        ("font size", "56"),
    ], origin="4160 -1178 296")
    insert_entity(p2, text, world2, "point_worldtext", [
        ("angles", "0 90 0"),
        ("targetname", "falls_bldg_marker4"),
        ("message", "ЖИЛОЙ ДОМ"),
        ("color", "220 228 238"),
        ("font size", "48"),
    ], origin="3232 -1510 342")

    text3 = p2.apply()
    with open(PATH, "w", encoding="utf-8", newline="") as f:
        f.write(text3)
    print("phase 2 done: entities inserted")


if __name__ == "__main__":
    main()
