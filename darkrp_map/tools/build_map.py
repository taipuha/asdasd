#!/usr/bin/env python3
"""Сборка карты FALLS RP диорама: небо, грунт, мосты, админ-зона,
hint-кисти, свет, спавны. Запуск: .venv/bin/python build_map.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import layout as L
import parts_city as C
import parts_rural as R
import props as P
from geo import Map, SKY_MAT
from parts_city import CONC, SLABM, STONE, WOODP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
m = Map()
m.vmf.spawn["skyname"] = L.SKYNAME


def left_ground(mm):
    """Плиты тротуаров/блоков левого берега (func_detail, z 0..16)."""
    for name, x0, x1, y0, y1, mat in L.PLATES:
        if name.startswith("edge_"):
            continue
        mm.add_detail(mm.box(x0, x1, y0, y1, 0, 16, mat, hide=("nz",)))

# ============================================================ 1. SKYBOX
# Стены неба по периметру + пол-небо.
m.add_world(m.box(-4632, 4624, -3616, -3584, -512, 7168, SKY_MAT))
m.add_world(m.box(-4632, 4624, 3584, 3616, -512, 7168, SKY_MAT))
m.add_world(m.box(-4632, -4608, -3584, 3584, -512, 7168, SKY_MAT))
m.add_world(m.box(4608, 4632, -3584, 3584, -512, 7168, SKY_MAT))
m.add_world(m.box(-4656, 4656, -3640, 3640, -544, -512, SKY_MAT))
# наружные стенки объёма
m.add_world(m.box(-4656, -4632, -3640, 3640, -512, 7168, SKY_MAT))
m.add_world(m.box(4632, 4656, -3640, 3640, -512, 7168, SKY_MAT))
m.add_world(m.box(-4656, 4656, -3640, -3616, -512, 7168, SKY_MAT))
m.add_world(m.box(-4656, 4656, 3616, 3640, -512, 7168, SKY_MAT))
# потолок неба (без него vbsp находит утечку наверх из outdoor-области)
m.add_world(m.box(-4656, 4656, -3640, 3640, 7168, 7192, SKY_MAT))

# ============================================================ 2. ГРУНТ
# левый берег: грунт-асфальт до уровня плит (z=0)
m.add_world(m.box(-4608, -288, -3584, 3584, -512, -1, "fallsrp/asphalt",
                  mats={"pz": "fallsrp/asphalt"},
                  hide=("nz", "px", "nx", "py", "ny")))
# правый берег: грунт под травой (трава — в parts_rural)
m.add_world(m.box(288, 4608, -3584, 3584, -512, -16, CONC,
                  hide=("nz", "px", "nx", "py", "ny")))
# дно канала (верх — камень)
m.add_world(m.box(-288, 288, -3584, 3584, -512, -160, STONE,
                  hide=("nz", "px", "nx", "py", "ny")))
# каменные стены канала
for a, b in ((-288, -264), (264, 288)):
    m.add_world(m.box(a, b, -3584, 3584, -512, 0, STONE,
                      hide=("nz", "ny", "py")))
# вода
m.add_world(m.box(-288, 288, -3584, 3584, -48, -32, "fallsrp/water_expensive",
                  hide=("nz", "ny", "py", "px", "nx")))

# ============================================================ 3. БЕРЕГА
left_ground(m)
R.right_ground(m)

# ============================================================ 4. ГОРОД
C.old_town(m)
C.supermarket(m)
C.cityhall(m)
C.police(m)
C.mansion(m)

# ============================================================ 5. ПРАВЫЙ БЕРЕГ
R.village(m)
R.factory(m)
R.forest(m)

# ============================================================ 6. МОСТЫ
# автодорожный: ступени-рампы + настил + парапеты
for a, b, h in ((-704, -640, 8), (-640, -576, 16), (-576, -544, 24),
                (544, 576, 24), (576, 640, 16), (640, 704, 8)):
    m.add_world(m.box(a, b, -192, 192, 0, h, CONC))
m.add_world(m.box(-544, 544, -192, 192, 24, 32, CONC))
for y0, y1 in ((-192, -164), (164, 192)):
    m.add_world(m.box(-544, 544, y0, y1, 32, 60, CONC))
# деревянный пешеходный
m.add_world(m.box(-384, 448, -1408, -1248, 0, 24, WOODP))
for a, b, h in ((-480, -432, 8), (-432, -384, 16),
                (448, 496, 16), (496, 544, 8)):
    m.add_world(m.box(a, b, -1408, -1248, 0, h, WOODP))
for y0, y1 in ((-1408, -1400), (-1256, -1248)):
    m.add_world(m.box(-384, 448, y0, y1, 24, 56, WOODP))

# ============================================================ 7. АДМИН-ЗОНА
# Вне неба, под картой: ровно 10 пустых закрытых комнат + 1 бан-комната.
AX0, AX1 = -1976, 1976
CY_N0, CY_N1 = 112, 128
CY_S0, CY_S1 = -128, -112
RF0, RF1 = -4592, -4576
RC0, RC1 = -4384, -4368
RW0, RW1 = 128, 504
BW0, BW1 = -504, -128
ROOM_W = 384
GRAY = CONC

m.add_world(m.box(-1976, 1976, -504, 504, -4608, -4592, GRAY))
m.add_world(m.box(-1976, 1976, -504, 504, -4368, -4352, GRAY))
m.add_world(m.box(-1976, 1976, 504, 528, -4608, -4352, GRAY))
m.add_world(m.box(-1976, 1976, -528, -504, -4608, -4352, GRAY))
m.add_world(m.box(-2000, -1976, -528, 528, -4608, -4352, GRAY))
m.add_world(m.box(1976, 2000, -528, 528, -4608, -4352, GRAY))

room_cx = [AX0 + ROOM_W * k + ROOM_W // 2 for k in range(10)]
for k in range(1, 10):
    c = AX0 + ROOM_W * k
    m.add_world(m.box(c - 12, c + 12, RW0, RW1, RF1, RC1, GRAY))
for k, cx in enumerate(room_cx):
    rx0 = AX0 if k == 0 else cx - 180
    rx1 = AX1 if k == 9 else cx + 180
    m.add_world(m.box(rx0, rx1, RW0 + 1, RW1 - 1, RF0, RF1, SLABM))
    m.add_world(m.box(rx0, rx1, RW0 + 1, RW1 - 1, RC0, RC1, GRAY))
C.wall(m, "y", CY_N0, CY_N1, AX0, AX1, RF0, RC1, GRAY,
       openings=[(cx, L.DOOR_W, RF1, RF1 + L.DOOR_H) for cx in room_cx])
C.wall(m, "y", CY_S0, CY_S1, AX0, AX1, RF0, RC1, GRAY,
       openings=[(0, L.DOOR_W, RF1, RF1 + L.DOOR_H)])
m.add_world(m.box(AX0, AX1, BW0, BW1, RF0, RF1, SLABM))
m.add_world(m.box(AX0, AX1, BW0, BW1, RC0, RC1, GRAY))

for k, cx in enumerate(room_cx):
    name = f"adm_d{k}"
    m.add_door(name, (cx - L.DOOR_W // 2, CY_N0), (0, 1), RF1)
    m.add_areaportal(name, cx - L.DOOR_W // 2, cx + L.DOOR_W // 2,
                     CY_N0, CY_N1, RF1, RF1 + L.DOOR_H)
    m.light(cx, (RW0 + RW1) // 2, RC0 - 40, (255, 240, 210), 160)
m.add_door("adm_ban", (-L.DOOR_W // 2, CY_S1), (0, -1), RF1)
m.add_areaportal("adm_ban", -L.DOOR_W // 2, L.DOOR_W // 2,
                 CY_S0, CY_S1, RF1, RF1 + L.DOOR_H)
m.light(0, (BW0 + BW1) // 2, RC0 - 40, (255, 200, 180), 200)
for x in (-1200, 0, 1200):
    m.light(x, 0, RC0 - 40, (220, 230, 255), 140)

# ============================================================ 8. HINT/SKIP
# Консервативные плоскости PVS: поперёк улиц вдоль реки и вдоль берегов.
for y in (-1792, 0, 1792):
    m.hint_brush(-4608, 4608, y - 4, y, 0, 300, axis="y")
for x in (-2688, 2688):
    m.hint_brush(x, x + 4, -3584, 3584, 0, 300, axis="x")

# ============================================================ 9. СВЕТ
m.point("light_environment",
        origin="0 0 1400", angles="-40 315 0", pitch="-40",
        _light="255 242 218 200", _ambient="110 130 165 70",
        _SunSpreadAngle="5")
for i, (x, y) in enumerate(((-3000, 0), (-1500, 1800), (-1500, -1800),
                            (1500, 1800), (1500, -1800), (3000, 0),
                            (0, 2600), (0, -2600))):
    m.light(x, y, 600, (200, 215, 240), 90)

# ============================================================ 10. СПАВНЫ
SPAWNS = [
    (-4560, 2200, 270), (-4440, 400, 270), (-4320, -600, 270),
    (-4440, -2400, 270), (-2560, 1600, 180), (-1600, 2600, 180),
    (-760, 2400, 180), (-4320, 3300, 0), (-2700, -3000, 90),
    (-1500, -2900, 90), (-760, -2200, 90), (-3400, 800, 0),
    (760, 2400, 180), (1600, 2600, 180), (2560, 1600, 180),
    (4440, 400, 90), (4320, -600, 90), (4440, -2400, 90),
    (760, -2400, 90), (1500, -2900, 0), (2700, -3000, 0),
    (3800, 1600, 270), (4440, 2400, 270), (3800, -1600, 270),
]
def plate_z(x, y):
    if x > 0:
        return 0
    for name, px0, px1, py0, py1, _mat in L.PLATES:
        if name.startswith("edge_"):
            continue
        if px0 <= x <= px1 and py0 <= y <= py1:
            return L.ZP
    return 0


for i, (x, y, a) in enumerate(SPAWNS):
    m.point("info_player_start", origin=f"{x} {y} {plate_z(x, y)}",
            angles=f"0 {a} 0", targetname=f"spawn{i}")

# ============================================================ 11. ПРОЧЕЕ
m.point("env_cubemap", origin="-2600 1800 80", cubemapsize="64")
m.point("env_cubemap", origin="2600 -1800 80", cubemapsize="64")

# переходы (маркировка)
for cx, cy, along in ((-2560, 896, "y"), (-2560, -832, "y"),
                      (-2560, 3328, "y"), (-2560, -3296, "y"),
                      (-576, 896, "y"), (-576, -832, "y"),
                      (-576, 3328, "y"), (-576, -3296, "y"),
                      (-4560, 3328, "y"), (-4560, -3296, "y"),
                      (-4560, 896, "y"), (-4560, -832, "y")):
    P.crosswalk(m, cx, cy, along=along, z=0)

# ============================================================ ЭКСПОРТ
out = os.path.join(ROOT, "fallsrp_diorama.vmf")
text = m.export()
with open(out, "w", encoding="utf-8") as f:
    f.write(text)

doors = [e for e in m.vmf.entities if e.get("classname") == "prop_door_rotating"]
aps = [e for e in m.vmf.entities if e.get("classname") == "func_areaportal"]
print(f"VMF: {out} ({len(text) // 1024} KB)")
print("counts:", dict(m.counts))
print(f"doors={len(doors)} areaportals={len(aps)} "
      f"lights={m.counts['light']} spawns={m.counts['info_player_start']}")
mat_dir = os.path.join(L.ROOT, "output", "materials", "fallsrp")
missing = sorted(mat for mat in m.materials_used
                 if mat.startswith("fallsrp/")
                 and not os.path.exists(os.path.join(
                     mat_dir, mat.split("/", 1)[1] + ".vmt")))
print("missing materials:", missing if missing else "OK")
print("bounds:", m.bounds)
