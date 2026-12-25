#!/usr/bin/env python3
"""Валидация собранной VMF: структура, пары дверь/areaportal, материалы,
потенциально-конфликтующие копланарные грани (z-fight), границы, ключи
дверей. Запуск: .venv/bin/python validate_map.py
"""
import io
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import layout as L
from srctools.vmf import VMF

VMF_PATH = os.path.join(L.ROOT, "fallsrp_diorama.vmf")
MAT_DIR = os.path.join(L.ROOT, "output", "materials", "fallsrp")

errors = []
warns = []

# ---------------------------------------------------------- 1. структура
text = open(VMF_PATH, encoding="utf-8").read()
depth = 0
for i, ch in enumerate(text):
    if ch == "{":
        depth += 1
    elif ch == "}":
        depth -= 1
        if depth < 0:
            errors.append(f"лишняя }} на позиции {i}")
            break
if depth != 0:
    errors.append(f"несбалансированные скобки: depth={depth}")

vmf = VMF.parse(VMF_PATH)

# ---------------------------------------------------------- 2. двери/порты
doors = {e["targetname"]: e for e in vmf.entities
         if e["classname"] == "prop_door_rotating"}
aps = [e for e in vmf.entities if e["classname"] == "func_areaportal"]
ap_targets = {e["target"] for e in aps}

for name, d in doors.items():
    if name not in ap_targets:
        errors.append(f"дверь {name} без areaportal")
    if d.get("spawnflags", "0") != "0":
        errors.append(f"{name}: spawnflags != 0")
    if d.get("spawnpos", "0") != "0":
        errors.append(f"{name}: spawnpos != 0 (Starts Open должен быть OFF)")
    if d.get("distance") != "90":
        errors.append(f"{name}: distance={d.get('distance')} != 90")
    if d.get("opendir") != "0":
        errors.append(f"{name}: opendir != 0")
    if not d.get("axis"):
        errors.append(f"{name}: нет axis (петля)")
    if not d.get("model"):
        errors.append(f"{name}: нет model")
for e in aps:
    if e["target"] not in doors:
        errors.append(f"areaportal {e.get('targetname')} → нет двери "
                      f"{e['target']}")

# ---------------------------------------------------------- 3. материалы
mats_used = set()
face_count = Counter()
zfight = defaultdict(list)   # (плоскость, нормаль, материал) -> [описание]
bounds = [1e18, -1e18, 1e18, -1e18, 1e18, -1e18]


def scan_solid(sol, owner):
    global bounds
    for side in sol.sides:
        mats_used.add(side.mat)
        face_count[side.mat] += 1
        pts = [(v.x, v.y, v.z) for v in side.planes]
        for p in pts:
            bounds[0] = min(bounds[0], p[0]); bounds[1] = max(bounds[1], p[0])
            bounds[2] = min(bounds[2], p[1]); bounds[3] = max(bounds[3], p[1])
            bounds[4] = min(bounds[4], p[2]); bounds[5] = max(bounds[5], p[2])
        # нормаль и смещение плоскости
        (x1, y1, z1), (x2, y2, z2), (x3, y3, z3) = pts[0], pts[1], pts[2]
        ux, uy, uz = x2 - x1, y2 - y1, z2 - z1
        vx, vy, vz = x3 - x1, y3 - y1, z3 - z1
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        ln = (nx * nx + ny * ny + nz * nz) ** 0.5 or 1.0
        nx, ny, nz = nx / ln, ny / ln, nz / ln
        d = nx * x1 + ny * y1 + nz * z1
        key = (round(nx, 3), round(ny, 3), round(nz, 3), round(d, 1))
        ax = max(range(3), key=lambda i: abs((nx, ny, nz)[i]))
        uv = [i for i in range(3) if i != ax]
        poly = [(p[uv[0]], p[uv[1]]) for p in pts]
        cu = sum(u for u, _ in poly) / len(poly)
        cv = sum(v for _, v in poly) / len(poly)
        zfight[key].append((owner, side.mat, poly, round(cu), round(cv)))


for brush in vmf.brushes:
    scan_solid(brush, "world")
for ent in vmf.entities:
    for sol in ent.solids:
        scan_solid(sol, ent["classname"])

missing = sorted(m for m in mats_used
                 if m.startswith("fallsrp/")
                 and not os.path.exists(os.path.join(
                     MAT_DIR, m.split("/", 1)[1] + ".vmt")))
if missing:
    errors.append(f"нет VMT: {missing}")

# ---------------------------------------------------------- 4. z-fight
# копланарные грани с одной нормалью и одним материалом у разных солидов
def sat_overlap(A, B, slack=0.5):
    """Выпуклые полигоны пересекаются с учётом допуска (касание = нет)."""
    for poly in (A, B):
        n = len(poly)
        for i in range(n):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % n]
            ax, ay = -(y2 - y1), (x2 - x1)
            la = [px * ax + py * ay for px, py in A]
            lb = [px * ax + py * ay for px, py in B]
            if max(la) <= min(lb) + slack or max(lb) <= min(la) + slack:
                return False
    return True


zf_total = 0
zf_pairs = 0
for key, faces in zfight.items():
    if len(faces) < 2:
        continue
    pairs = []
    n_pairs = 0
    for i in range(len(faces)):
        for j in range(i + 1, len(faces)):
            oa, ma, pa, cua, cva = faces[i]
            ob, mb, pb, cub, cvb = faces[j]
            if ma.startswith("tools/") or mb.startswith("tools/"):
                continue  # nodraw/skip/hint/sky не рисуются — нет z-fight
            if oa == ob:
                continue  # тот же solid — внутренние грани одной конструкции
            if ma == mb and "foliage" in ma:
                continue  # хвоя/крона: допустимые микроперекрытия
            if sat_overlap(pa, pb):
                n_pairs += 1
                if len(pairs) < 4:
                    pairs.append(f"{ma[:18]}/{mb[:18]}@({cua},{cva})-({cub},{cvb})")
    if n_pairs:
        zf_total += 1
        zf_pairs += n_pairs
        if zf_total <= 20:
            warns.append(f"z-fight n=({key[0]},{key[1]},{key[2]}) d={key[3]}: "
                         + " || ".join(pairs))
if zf_total:
    warns.append(f"реальных z-fight: плоскостей={zf_total}, пар={zf_pairs}")
else:
    warns.append("z-fight: перекрытий не найдено")

# ---------------------------------------------------------- 5. прочее
for x0, x1, y0, y1, z0, z1 in ((bounds[0], bounds[1], bounds[2], bounds[3],
                                bounds[4], bounds[5]),):
    if min(x0, y0, z0) < -16384 or max(x1, y1, z1) > 16384:
        errors.append(f"вне ±16384: {bounds}")

spawns = [e for e in vmf.entities if e["classname"] == "info_player_start"]
in_admin = [e for e in spawns
            if float(e["origin"].split()[2]) < -4000]
if in_admin:
    errors.append(f"спавны в админ-зоне: {len(in_admin)}")

lights = [e for e in vmf.entities if e["classname"] == "light"]
hints = face_count.get("tools/toolshint", 0)
nodraw = face_count.get("tools/toolsnodraw", 0)
total_faces = sum(face_count.values())

adm_rooms = [e for e in vmf.entities
             if e["classname"] == "prop_door_rotating"
             and e["targetname"].startswith("adm_d")]
ban = [e for e in vmf.entities
       if e["classname"] == "prop_door_rotating"
       and e["targetname"] == "adm_ban"]
if len(adm_rooms) != 10:
    errors.append(f"админ-комнат: {len(adm_rooms)} != 10")
if len(ban) != 1:
    errors.append(f"бан-комнат: {len(ban)} != 1")

print(f"VMF: {VMF_PATH}")
print(f"границы: {tuple(round(v) for v in bounds)}")
print(f"граней всего: {total_faces}, nodraw: {nodraw} "
      f"({100 * nodraw // max(total_faces, 1)}%), hint: {hints}")
print(f"дверей: {len(doors)}, areaportal: {len(aps)}, свет: {len(lights)}, "
      f"спавнов: {len(spawns)}, админ-комнат: {len(adm_rooms)}+ban")
print(f"материалов used: {len(mats_used)}")
if warns:
    print("WARN:")
    for w in warns:
        print("  -", w)
if errors:
    print("ERRORS:")
    for e in errors:
        print("  !", e)
    sys.exit(1)
print("VALIDATION OK")
