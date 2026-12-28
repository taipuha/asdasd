#!/usr/bin/env python3
"""Геометрический движок для сборки VMF-карты.

Обёртка над srctools.vmf с:
  - построением боксов/выпуклых полигонов с контролем ориентации нормалей;
  - автоподбором текстурных осей по нормали грани;
  - разделением world / func_detail / func_lod;
  - хелперами дверей (prop_door_rotating), ареапорталов, света, спавнов.
"""
from __future__ import annotations

import math
from collections import Counter

from srctools.math import Vec
from srctools.vmf import Entity, Output, Side, Solid, UVAxis, VMF

NODRAW = "tools/toolsnodraw"
AREAPORTAL_MAT = "tools/toolsareaportal"
HINT_MAT = "tools/toolshint"
SKIP_MAT = "tools/toolsskip"
SKY_MAT = "tools/toolsskybox"

# Кастомные fallsrp/* -> стоковые материалы HL2/GMod (есть в базовой игре,
# паковать в BSP ничего не нужно). Имена проверены по HL2-контенту.
STOCK_MATS = {
    "fallsrp/asphalt": "concrete/concretefloor026a",
    "fallsrp/awning_stripe": "plaster/plasterwall005c",
    "fallsrp/brick_dark": "brick/brickwall02a",
    "fallsrp/brick_red": "brick/brickwall01a",
    "fallsrp/concrete_floor": "concrete/concretefloor011a",
    "fallsrp/concrete_slab": "concrete/concretefloor005a",
    "fallsrp/concrete_wall": "concrete/concretefloor005a",
    "fallsrp/dirt": "nature/dirtfloor006a",
    "fallsrp/fence_chain": "metal/metalwall021a",
    "fallsrp/fence_wood": "wood/woodwall027c",
    "fallsrp/foliage_leaf": "nature/blendgrassgravel001b",
    "fallsrp/foliage_pine": "nature/blendgrassgravel001b",
    "fallsrp/glass": "glass/glasswindow070c",
    "fallsrp/grass": "nature/blendgrassgravel001b",
    "fallsrp/gravel": "concrete/concretefloor005a",
    "fallsrp/log_end": "wood/woodwall009a",
    "fallsrp/mark_white": "plaster/plasterwall039a",
    "fallsrp/metal_blue": "metal/metalwall021b",
    "fallsrp/metal_grey": "metal/metalwall021a",
    "fallsrp/metal_rust": "metal/metalwall021c",
    "fallsrp/plaster_cream": "plaster/plasterwall005c",
    "fallsrp/plaster_white": "plaster/plasterwall039a",
    "fallsrp/roof_metal": "metal/metalwall021a",
    "fallsrp/roof_slate": "tile/tileroof003a",
    "fallsrp/sign_police": "metal/metalwall021b",
    "fallsrp/sign_supermarket": "metal/metalwall021a",
    "fallsrp/stone_tile": "tile/tilefloor013a",
    "fallsrp/stone_wall": "brick/brickfloor001a",
    "fallsrp/water_expensive": "nature/water_coast01",
    "fallsrp/wood_floor": "wood/woodfloor006a",
    "fallsrp/wood_log": "wood/woodwall009a",
    "fallsrp/wood_plank": "wood/woodwall027c",
    "fallsrp/wood_plank_dark": "wood/woodwall009a",
}

# Ориентация модельной двери: при yaw=0 панель вытянута вдоль -Y от петли.
YAW_FOR_DIR = {
    (1, 0): 90.0,    # панель в +X
    (-1, 0): 270.0,  # панель в -X
    (0, -1): 0.0,    # панель в -Y
    (0, 1): 180.0,   # панель в +Y
}


def _normal(pts):
    (x1, y1, z1), (x2, y2, z2), (x3, y3, z3) = pts[0], pts[1], pts[2]
    ux, uy, uz = x2 - x1, y2 - y1, z2 - z1
    vx, vy, vz = x3 - x1, y3 - y1, z3 - z1
    nx = uy * vz - uz * vy
    ny = uz * vx - ux * vz
    nz = ux * vy - uy * vx
    ln = math.sqrt(nx * nx + ny * ny + nz * nz)
    if ln < 1e-9:
        raise ValueError(f"вырожденная грань: {pts}")
    return nx / ln, ny / ln, nz / ln


def _uv_axes(n):
    ax, ay, az = abs(n[0]), abs(n[1]), abs(n[2])
    if az >= ax and az >= ay:
        return (1.0, 0.0, 0.0), (0.0, -1.0, 0.0)
    if ay >= ax:
        return (1.0, 0.0, 0.0), (0.0, 0.0, -1.0)
    return (0.0, 1.0, 0.0), (0.0, 0.0, -1.0)


def _box_faces(x0, x1, y0, y1, z0, z1):
    return {
        "px": [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1)],
        "nx": [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1)],
        "py": [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1)],
        "ny": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1)],
        "pz": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1)],
        "nz": [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0)],
    }


class Map:
    def __init__(self):
        self.vmf = VMF()
        self.counts: Counter = Counter()
        self.materials_used: set[str] = set()
        self.issues: list[str] = []
        self._bounds = [1e18, -1e18, 1e18, -1e18, 1e18, -1e18]

    # ------------------------------------------------------------ низкий уровень
    def _mk_side(self, pts, mat, scale=0.25, vscale=None) -> Side:
        is_glass = mat.endswith("glass")
        mat = STOCK_MATS.get(mat, mat)
        n = _normal(pts)
        u, v = _uv_axes(n)
        sv = scale if vscale is None else vscale
        for p in pts:
            self._bounds[0] = min(self._bounds[0], p[0])
            self._bounds[1] = max(self._bounds[1], p[0])
            self._bounds[2] = min(self._bounds[2], p[1])
            self._bounds[3] = max(self._bounds[3], p[1])
            self._bounds[4] = min(self._bounds[4], p[2])
            self._bounds[5] = max(self._bounds[5], p[2])
        self.materials_used.add(mat)
        # lightmap: не больше 126 люкселей по оси (иначе vbsp: "surface too big")
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        zs = [p[2] for p in pts]
        ext = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
        lm = 64 if is_glass else 16
        while ext / lm > 126 and lm < 4096:
            lm *= 2
        return Side(
            self.vmf,
            planes=[Vec(*[round(c, 4) for c in p]) for p in pts],
            mat=mat,
            uaxis=UVAxis(u[0], u[1], u[2], 0.0, scale),
            vaxis=UVAxis(v[0], v[1], v[2], 0.0, sv),
            lightmap=lm,
        )

    def _check_orient(self, pts_list, sides_pts):
        """Нормали должны смотреть наружу от центра солида."""
        cx = sum(p[0] for f in sides_pts for p in f) / sum(len(f) for f in sides_pts)
        cy = sum(p[1] for f in sides_pts for p in f) / sum(len(f) for f in sides_pts)
        cz = sum(p[2] for f in sides_pts for p in f) / sum(len(f) for f in sides_pts)
        for f in sides_pts:
            n = _normal(f)
            fx = sum(p[0] for p in f) / len(f) - cx
            fy = sum(p[1] for p in f) / len(f) - cy
            fz = sum(p[2] for p in f) / len(f) - cz
            if n[0] * fx + n[1] * fy + n[2] * fz <= 0:
                raise ValueError(
                    f"инвертированная нормаль: face={f[:2]}... n={n}")

    def box(self, x0, x1, y0, y1, z0, z1, mat, mats=None, hide=(),
            scale=0.25, scales=None) -> Solid:
        """Бокс. mats: {'px':..} — материал по граням; hide: грани в nodraw."""
        if x1 <= x0 or y1 <= y0 or z1 <= z0:
            raise ValueError(f"вырожденный бокс: {(x0, x1, y0, y1, z0, z1)}")
        mats = mats or {}
        scales = scales or {}
        hide = set(hide)
        faces = _box_faces(x0, x1, y0, y1, z0, z1)
        sides = []
        for key, pts in faces.items():
            m = NODRAW if key in hide else mats.get(key, mat)
            sc = scales.get(key, scale)
            if isinstance(sc, tuple):
                s_u, s_v = sc
            else:
                s_u = s_v = sc
            sides.append(self._mk_side(pts, m, s_u, s_v))
        self._check_orient(None, [faces[k] for k in faces])
        self.counts["brush"] += 1
        return Solid(self.vmf, sides=sides)

    def poly(self, verts, face_idx, mat, mats=None, hide=(), scale=0.25,
             scales=None) -> Solid:
        """Выпуклый полигон: verts — точки, face_idx — список кортежей
        индексов вершин по часовой СВЕРХУ (CCW снаружи)."""
        mats = mats or {}
        scales = scales or {}
        hide = set(hide)
        faces_pts = []
        sides = []
        for i, idx in enumerate(face_idx):
            pts = [verts[j] for j in idx]
            faces_pts.append(pts)
            key = f"f{i}"
            m = NODRAW if key in hide else mats.get(key, mat)
            sc = scales.get(key, scale)
            if isinstance(sc, tuple):
                s_u, s_v = sc
            else:
                s_u = s_v = sc
            # srctools требует треугольники: веерная триангуляция (выпуклое)
            for t in range(1, len(pts) - 1):
                sides.append(self._mk_side(
                    [pts[0], pts[t], pts[t + 1]], m, s_u, s_v))
        self._check_orient(verts, faces_pts)
        self.counts["brush"] += 1
        return Solid(self.vmf, sides=sides)

    # ------------------------------------------------------------ сущности
    def add_world(self, *solids: Solid):
        for s in solids:
            self.vmf.add_brush(s)
            self.counts["world"] += 1

    def add_detail(self, *solids: Solid, color=(0, 170, 255)) -> Entity:
        if not solids:
            raise ValueError("func_detail без брашей")
        e = Entity(self.vmf, keys={"classname": "func_detail"},
                   solids=list(solids), editor_color=color)
        self.vmf.add_ent(e)
        self.counts["func_detail"] += 1
        self.counts["detail_brush"] += len(solids)
        return e

    def add_lod(self, *solids: Solid, fade_min: float, fade_max: float,
                name: str = "", color=(255, 170, 0)) -> Entity:
        if not solids:
            raise ValueError("func_lod без брашей")
        keys = {
            "classname": "func_lod",
            "fademindist": str(int(fade_min)),
            "fademaxdist": str(int(fade_max)),
        }
        if name:
            keys["targetname"] = name
        e = Entity(self.vmf, keys=keys, solids=list(solids),
                   editor_color=color)
        self.vmf.add_ent(e)
        self.counts["func_lod"] += 1
        self.counts["lod_brush"] += len(solids)
        return e

    def point(self, classname: str, **keys) -> Entity:
        e = Entity(self.vmf, keys={"classname": classname, **keys})
        self.vmf.add_ent(e)
        self.counts[classname] += 1
        return e

    def light(self, x, y, z, rgb=(255, 236, 205), intensity=200):
        return self.point(
            "light", origin=f"{x} {y} {z}",
            _light=f"{rgb[0]} {rgb[1]} {rgb[2]} {intensity}")

    # ------------------------------------------------------------ двери
    def add_door(self, name, hinge, direction, floor_z, door_h=96,
                 door_model="models/props_c17/Door01_left.mdl",
                 door_w=64, speed=100):
        """prop_door_rotating + связанный func_areaportal.

        hinge: (x, y) — точка петли у косяка;
        direction: единичный вектор (dx, dy) — куда вытянута панель в
        закрытом состоянии (вдоль стены).
        """
        hx, hy = hinge
        dx, dy = direction
        if (dx, dy) not in YAW_FOR_DIR:
            raise ValueError(f"направление двери должно быть оси-параллельным: {direction}")
        yaw = YAW_FOR_DIR[(dx, dy)]
        origin = (hx, hy, floor_z + door_h / 2.0)
        self.point(
            "prop_door_rotating",
            targetname=name,
            origin=f"{origin[0]} {origin[1]} {origin[2]}",
            angles=f"0 {yaw:g} 0",
            model=door_model,
            distance="90",
            speed=str(speed),
            spawnflags="0",
            spawnpos="0",
            opendir="0",
            axis=(f"({hx:g} {hy:g} {floor_z:g}) "
                  f"({hx:g} {hy:g} {floor_z + door_h:g})"),
        )
        return name

    def add_areaportal(self, door_name, x0, x1, y0, y1, z0, z1):
        """Ареапортал в дверном проёме; target → дверь.

        ВАЖНО: кисть расширяется за пределы проёма (вглубь стены — сильно,
        по ширине/высоте — чуть-чуть). Кисть точь-в-точь в размер проёма
        vbsp отбрасывает с "areaportal brush doesn't touch two areas",
        а portalnumber в энтити остаются → движок падает с
        "portalnum > numareaportals OR < 1".
        """
        dx, dy = x1 - x0, y1 - y0
        if dx <= dy:  # тонкая ось — X (стена вдоль Y)
            x0 -= 16; x1 += 16; y0 -= 4; y1 += 4
        else:         # тонкая ось — Y (стена вдоль X)
            y0 -= 16; y1 += 16; x0 -= 4; x1 += 4
        z0 -= 2; z1 += 2
        faces = _box_faces(x0, x1, y0, y1, z0, z1)
        sides = [self._mk_side(faces[k], AREAPORTAL_MAT) for k in faces]
        sol = Solid(self.vmf, sides=sides)
        self.counts["brush"] += 1
        e = Entity(
            self.vmf,
            keys={
                "classname": "func_areaportal",
                "targetname": f"ap_{door_name}",
                "target": door_name,
                "startopen": "0",
            },
            solids=[sol],
            editor_color=(255, 0, 255),
        )
        # страховка: жёсткая привязка через выходы двери
        door = self.find_ent(door_name)
        if door is not None:
            door.outputs.append(Output("onopen", f"ap_{door_name}", "open"))
            door.outputs.append(Output("onclose", f"ap_{door_name}", "close"))
        self.vmf.add_ent(e)
        self.counts["func_areaportal"] += 1
        return e

    def find_ent(self, targetname: str):
        for ent in self.vmf.entities:
            if ent.get("targetname") == targetname:
                return ent
        return None

    # ------------------------------------------------------------ вспомогательное
    def hint_brush(self, x0, x1, y0, y1, z0, z1, axis="x"):
        """Hint-браш: одна грань на плоскости разделения (tools/hint),
        остальные — tools/skip. Размещается ТОЛЬКО внутри геометрии либо
        там, где пересечение плоскости не режет реальные линии обзора."""
        faces = _box_faces(x0, x1, y0, y1, z0, z1)
        # Одна грань-плоскость разделения (та, что на x1/y1/z1), остальные skip.
        target = {"x": "px", "y": "py", "z": "pz"}[axis]
        mats = {k: (HINT_MAT if k == target else SKIP_MAT) for k in faces}
        sides = [self._mk_side(faces[k], mats[k]) for k in faces]
        sol = Solid(self.vmf, sides=sides)
        self.counts["brush"] += 1
        self.add_world(sol)
        self.counts["hint"] += 1
        return sol

    def export(self) -> str:
        return self.vmf.export()

    @property
    def bounds(self):
        return tuple(self._bounds)
