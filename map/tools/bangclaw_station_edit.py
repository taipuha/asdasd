#!/usr/bin/env python3
"""
FALLS RP: turn the central building of rp_bangclaw_d into an автовокзал
(bus station) with a spawn plaza in front, based on the reference photo:
light-tiled facade, entrance portal, canopy on columns with benches,
roof sign board, ticket kiosk, planters, interior waiting hall.

Coordinates (Hammer units, central building = the 3-storey courtyard
building X 1920..3200, Y -1088..-64, south facade at Y=-64):
  - canopy slab over the south sidewalk/street, columns, fascia
  - entrance portal pilasters + header + step (existing doors kept)
  - roof sign board (plain) + point_worldtext "АВТОВОКЗАЛ"
  - planter boxes flanking the entrance, ticket kiosk west end
  - props: benches under canopy + in lobby/atrium, ticket machines,
    payphone, clock, info billboard, dumpster (all models already used
    by this map, so assets exist in GMod/CS:S)
  - light_spot entities under canopy and in the lobby
  - spawns moved: all info_player_terrorist -> plaza row behind the
    columns; new info_player_start row under the canopy, facing the
    entrance. Ground slabs: street top Z=64 (concretefloor033k_c17),
    lobby floor top Z=72, atrium floor top Z=80.
  - south facade retexture (only outward +Y faces): lower band ->
    concrete/concretewall059d, upper bands -> tile/tilewall007e.
    Window faces (building_template013l) are left untouched.

New brushes use axis-aligned box plane patterns whose winding was
verified against existing faces of this file (VMF plane normals point
into the brush). Boxes only touch existing geometry, never overlap it.

Idempotent: if the marker worldtext is already present, exits.
Usage: python3 map/tools/bangclaw_station_edit.py [path/to/rp_bangclaw_d.vmf]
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
GLASS = "glass/glasswindowbreak070a"
GRASS = "nature/grassfloor002a"
FLOOR = "tile/tilefloor010a"
WALL_SET = {
    "brick/brickwall045a", "brick/brickwall045d", "plaster/plasterwall005a",
    "plaster/plasterwall043b", "plaster/plasterwall008a", "concrete/concretewall038d",
}


def fmt(v):
    return str(int(v)) if float(v) == int(v) else ("%g" % v)


def plane_normal(p):
    ax, ay, az = p[1][0] - p[0][0], p[1][1] - p[0][1], p[1][2] - p[0][2]
    bx, by, bz = p[2][0] - p[0][0], p[2][1] - p[0][1], p[2][2] - p[0][2]
    return (ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx)


def face_key(n):
    ax = max(range(3), key=lambda i: abs(n[i]))
    sign = "+" if n[ax] > 0 else "-"
    return sign + {0: "X", 1: "Y", 2: "Z"}[ax]


def main():
    with open(PATH, encoding="utf-8", errors="ignore", newline="") as f:
        text = f.read()
    if "falls_station_marker" in text:
        print("already applied, nothing to do")
        return
    nl = "\r\n" if "\r\n" in text else "\n"
    patcher = Patcher(text)

    world = find_blocks(text, "world")[0]

    # ------------------------------------------------------------------
    # 1) axis-aligned box patterns. VMF plane winding: cross(p2-p1, p3-p1)
    #    points INTO the brush, so triples below are ordered accordingly
    #    (verified against existing faces of this file). Sym coords are
    #    corner flags: 0 = bbox min, 1 = bbox max, per axis (x, y, z).
    # ------------------------------------------------------------------
    BOX_FACES = [
        # key       points (x,y,z flags)                              uaxis              vaxis
        ("+Z", [("1","1","1"), ("1","0","1"), ("0","0","1")], "[1 0 0 0] 0.25",  "[0 1 0 0] 0.25"),
        ("-Z", [("1","0","0"), ("1","1","0"), ("0","0","0")], "[1 0 0 0] 0.25",  "[0 1 0 0] 0.25"),
        ("+Y", [("0","1","1"), ("0","1","0"), ("1","1","0")], "[1 0 0 0] 0.25",  "[0 0 -1 0] 0.25"),
        ("-Y", [("1","0","1"), ("1","0","0"), ("0","0","0")], "[-1 0 0 0] 0.25", "[0 0 -1 0] 0.25"),
        ("+X", [("1","1","1"), ("1","1","0"), ("1","0","0")], "[0 1 0 0] 0.25",  "[0 0 -1 0] 0.25"),
        ("-X", [("0","0","1"), ("0","0","0"), ("0","1","0")], "[0 1 0 0] 0.25",  "[0 0 -1 0] 0.25"),
    ]
    # sanity: outward normal (=-cross in VMF convention) must match the key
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
        """mats: face_key -> material. Returns VMF solid block text."""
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

    boxes = []  # (name, bbox) for overlap reporting

    def add_box(name, bbox, mats):
        boxes.append((name, bbox))
        return box_solid(*bbox, mats)

    all_solids = []
    # canopy over south sidewalk/street + fascia + dark columns
    all_solids.append(add_box("canopy", (2048, 3136, -48, 272, 328, 344),
                              {"+Z": ROOF, "-Z": CEIL, "+Y": TILE, "-Y": CONC,
                               "+X": TILE, "-X": TILE}))
    all_solids.append(add_box("fascia", (2048, 3136, 240, 272, 288, 328),
                              allmat(TILE, bottom=CONC2)))
    for cx in (2112, 2464, 2816, 3088):
        all_solids.append(add_box(f"column{cx}", (cx - 12, cx + 12, 224, 248, 64, 288),
                                  allmat(DARK, top=CONC2, bottom=CONC2)))
    # entrance portal: pilasters + header (existing doors kept) + step
    all_solids.append(add_box("pilasterL", (2352, 2400, -64, -16, 72, 288), allmat(TILE, bottom=CONC)))
    all_solids.append(add_box("pilasterR", (2720, 2768, -64, -16, 72, 288), allmat(TILE, bottom=CONC)))
    all_solids.append(add_box("header", (2352, 2768, -64, -16, 288, 328),
                              allmat(TILE, bottom=CONC, top=CONC2)))
    all_solids.append(add_box("step", (2408, 2712, 0, 80, 64, 80),
                              allmat(CONC, top=FLOOR)))
    # roof sign board + legs
    all_solids.append(add_box("signboard", (2200, 2920, -128, -104, 512, 640),
                              {"+Z": CONC2, "-Z": CONC2, "+Y": TILE, "-Y": CONC2,
                               "+X": CONC2, "-X": CONC2}))
    all_solids.append(add_box("signlegL", (2264, 2288, -128, -104, 480, 512), allmat(CONC2)))
    all_solids.append(add_box("signlegR", (2856, 2880, -128, -104, 480, 512), allmat(CONC2)))
    # planters flanking the entrance (grass top)
    all_solids.append(add_box("planterL", (2200, 2340, 8, 104, 64, 112), allmat(CONC, top=GRASS)))
    all_solids.append(add_box("planterR", (2780, 2920, 8, 104, 64, 112), allmat(CONC, top=GRASS)))
    # ticket kiosk west of the entrance (photo: separate КАССА booth)
    all_solids.append(add_box("kiosk", (1920, 2080, 16, 160, 64, 256), allmat(TILE, top=CONC, bottom=CONC)))
    all_solids.append(add_box("kioskroof", (1904, 2096, 0, 176, 256, 272),
                              allmat(CONC, top=ROOF, bottom=CEIL)))
    _kw = allmat(CONC2)
    _kw["+Y"] = GLASS
    all_solids.append(add_box("kioskwindow", (1952, 2048, 160, 176, 144, 208), _kw))
    all_solids.append(add_box("kioskcounter", (1944, 2056, 160, 184, 132, 144), allmat(CONC)))

    # overlap report (touching faces are fine, volume overlap is not)
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i][1], boxes[j][1]
            if not (a[1] <= b[0] or b[1] <= a[0] or a[3] <= b[2] or b[3] <= a[2]
                    or a[5] <= b[4] or b[5] <= a[4]):
                print(f"WARNING overlap: {boxes[i][0]} vs {boxes[j][0]}")

    patcher.edit(world["close"], world["close"], "".join(all_solids))

    # ------------------------------------------------------------------
    # 2) spawns: move terrorists to the plaza, add info_player_start row
    # ------------------------------------------------------------------
    ents = []
    for blk in find_blocks(text, "entity"):
        kvs, by = entity_info(text, blk)
        e = {k: v["value"] for k, v in by.items()}
        if e.get("classname") == "info_player_terrorist":
            ents.append((blk, by, parse_vec(e.get("origin", ""))))
    ents.sort(key=lambda t: ((t[2][0] if t[2] else 0), (t[2][1] if t[2] else 0)))
    print(f"moving {len(ents)} terrorist spawns to the station plaza")
    for i, (blk, by, _org) in enumerate(ents):
        x = 2120 + i * 76
        patcher.set_kv(blk, by, "origin", f"{x} 288 64")
        patcher.set_kv(blk, by, "angles", "0 270 0")

    # ------------------------------------------------------------------
    # 3) south facade retexture: outward (+Y) wall faces only
    # ------------------------------------------------------------------
    solids = [b for b in find_blocks(text, "solid") if world["start"] < b["start"] < world["close"]]
    side_blocks = find_blocks(text, "side")
    side_by_solid = {}
    for sb in side_blocks:
        for sol in solids:
            if sol["start"] < sb["start"] < sol["close"]:
                side_by_solid.setdefault(id(sol), []).append(sb)
                break
    changed = 0
    for sol in solids:
        pts = []
        stext = text[sol["open"]:sol["close"]]
        for p in re.findall(r'"plane"\s+"([^"]+)"', stext):
            pts += [tuple(float(x) for x in pt.split()) for pt in re.findall(r"\(([^)]+)\)", p)]
        if not pts:
            continue
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]; zs = [p[2] for p in pts]
        # candidate solids: anything touching the Y -80..-64 wall band
        # (per-face criteria below do the real filtering; some wall
        # solids are L-shaped and extend far north, hence no bbox gate)
        if not (min(ys) <= -64 <= max(ys) and max(xs) >= 1900 and min(xs) <= 3230):
            continue
        for sb in side_by_solid.get(id(sol), []):
            kvs, by = entity_info(text, sb)
            kv = {k: v["value"] for k, v in by.items()}
            if kv.get("material") not in WALL_SET:
                continue
            spts = [tuple(float(x) for x in pt.split())
                    for pt in re.findall(r"\(([^)]+)\)", kv.get("plane", ""))]
            if len(spts) != 3:
                continue
            n = plane_normal(spts)
            # outward south face: VMF winding => cross normal is -Y, on Y=-64 plane
            if n[1] < 0 and abs(n[0]) < 1e-6 and abs(n[2]) < 1e-6 \
                    and all(abs(p[1] + 64) < 0.01 for p in spts) \
                    and min(p[0] for p in spts) >= 1900 and max(p[0] for p in spts) <= 3230:
                newmat = DARK if max(p[2] for p in spts) <= 208 else TILE
                mkv = by["material"]
                patcher.edit(mkv["v_start"], mkv["v_end"], newmat)
                changed += 1
    print(f"retextured {changed} south facade faces")

    text2 = patcher.apply()
    with open(PATH, "w", encoding="utf-8", newline="") as f:
        f.write(text2)
    print(f"phase 1 done: {len(all_solids)} new brushes")

    # ------------------------------------------------------------------
    # 4) phase 2: new entities (spawns, props, lights, worldtext)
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

    BENCH = "models/props_trainstation/bench_indoor001a.mdl"
    # benches under the canopy (between spawn row and columns)
    for x in (2300, 2560, 2820):
        prop(BENCH, f"{x} 210 64", yaw=180)
    # waiting lobby (south wing, floor top Z=72)
    for x in (2320, 2560, 2800):
        prop(BENCH, f"{x} -170 72", yaw=0)
    # atrium island benches (floor top Z=80)
    prop(BENCH, "2560 -576 80", yaw=180)
    prop(BENCH, "2560 -648 80", yaw=0)
    # ticket machines in the lobby
    TM = "models/props/cs_assault/ticketmachine.mdl"
    prop(TM, "2320 -252 72", yaw=90)
    prop(TM, "2880 -252 72", yaw=90)
    # payphone in the lobby
    prop("models/props_trainstation/payphone001a.mdl", "2140 -200 72", yaw=90)
    # station clock over the entrance
    prop("models/props_trainstation/trainstation_clock001.mdl", "2560 0 308", yaw=90)
    # info billboard east of the canopy + dumpster by the low wall
    prop("models/props/cs_assault/billboard.mdl", "3220 180 64", yaw=270)
    prop("models/props_junk/trashdumpster01a.mdl", "3180 300 64", yaw=0)

    # light_spot template from the map itself
    tpl_kvs = None
    for blk in find_blocks(text, "entity"):
        kvs, by = entity_info(text, blk)
        e = {k: v["value"] for k, v in by.items()}
        if e.get("classname") == "light_spot":
            tpl_kvs = [(k, v) for k, v in e.items()
                       if k not in ("id", "editorid", "origin", "classname", "angles",
                                    "_light", "_distance", "_cone", "_inner_cone")]
            break

    def spot(origin, angles, light, dist, cone=70, inner=35):
        kv = list(tpl_kvs or [])
        kv += [("angles", angles), ("_light", light),
               ("_distance", str(dist)), ("_cone", str(cone)),
               ("_inner_cone", str(inner))]
        insert_entity(p2, text, world2, "light_spot", kv, origin=origin)

    for x in (2200, 2560, 2920):  # under the canopy
        spot(f"{x} 120 324", "-90 180 0", "255 225 190 350", 420)
    for x in (2350, 2750):        # lobby
        spot(f"{x} -180 204", "-90 180 0", "255 240 200 300", 260, cone=80, inner=40)
    # sign wash from the plaza
    spot("2560 140 280", "35 270 0", "255 235 200 260", 700, cone=45, inner=25)

    # roof sign text (GMod point_worldtext, March 2025+)
    insert_entity(p2, text, world2, "point_worldtext", [
        ("angles", "0 90 0"),
        ("targetname", "falls_station_marker"),
        ("message", "АВТОВОКЗАЛ"),
        ("color", "235 225 195"),
        ("font size", "64"),
    ], origin="2560 -96 576")

    # player spawns under the canopy, facing the entrance (-Y)
    for x in (2225, 2375, 2525, 2675, 2825, 2975):
        insert_entity(p2, text, world2, "info_player_start",
                      [("angles", "0 270 0")], origin=f"{x} 160 64")

    text3 = p2.apply()
    with open(PATH, "w", encoding="utf-8", newline="") as f:
        f.write(text3)
    print("phase 2 done: entities inserted")


if __name__ == "__main__":
    main()
