#!/usr/bin/env python3
"""Правый берег: грунтовки, деревня, заброшенная лесопилка, сосновый бор."""
from __future__ import annotations

import math

from geo import Map
from layout import (DOOR_H, DOOR_W, EXT_WALL, FLOOR_H, FOREST_E, FOREST_N,
                    FOREST_S, GRASS_RECT, INT_WALL, PATHS, SURF, YARD, Z0,
                    ZP, WIN_H, WIN_SILL, WIN_W)
import props
from parts_city import (METAL, ROOF_M, ROOF_S, SLABM, TILE, WOODF, WOODP,
                        _gable_x, _slab, _stair, building, tri_prism,
                        wall, window_fill)
from props import bench, deciduous, lamp, pine, urn

LOG = "fallsrp/wood_log"
LOGD = "fallsrp/wood_plank_dark"
BRICK_D = "fallsrp/brick_dark"
GRASS = "fallsrp/grass"
DIRT = "fallsrp/dirt"
GRAVEL = "fallsrp/gravel"
GLASS = "fallsrp/glass"
CONC = "fallsrp/concrete_wall"
CONCF = "fallsrp/concrete_floor"
STONE = "fallsrp/stone_wall"
FENCE_W = "fallsrp/fence_wood"


# ================================================== поверхность правого берега
def right_ground(m: Map):
    gx0, gx1, gy0, gy1 = GRASS_RECT
    # грунт (мир): верх — трава, борта к каналу/краям — камень
    m.add_world(m.box(gx0, gx1, gy0, gy1, SURF, -1, GRASS,
                      mats={"nx": STONE, "nz": "fallsrp/dirt"},
                      hide=("nz",)))
    # грунтовые дорожки (насыпь 2 ед.)
    for x0, x1, y0, y1 in PATHS:
        m.add_world(m.box(x0, x1, y0, y1, 0, 2, DIRT, hide=("nz",)))
    # гравийный двор лесопилки
    m.add_world(m.box(YARD[0] + 2, YARD[1] - 2, YARD[2] + 2, YARD[3] - 2,
                      0, 2, GRAVEL, hide=("nz",)))
    # грядки-клумбы (приподнятые)
    beds = [
        (2176, 2432, -640, -384),
        (1216, 1472, -2560, -2304),
        (3072, 3328, -1664, -1408),
        (1728, 1920, -2880, -2688),
    ]
    details = []
    for bx0, bx1, by0, by1 in beds:
        details.append(m.box(bx0, bx1, by0, by1, 0, 6, DIRT,
                             hide=("nz",)))
        t = 8
        details += [
            m.box(bx0 - t, bx1 + t, by0 - t, by0, 0, 14, FENCE_W),
            m.box(bx0 - t, bx1 + t, by1, by1 + t, 0, 14, FENCE_W),
            m.box(bx0 - t, bx0, by0, by1, 0, 14, FENCE_W),
            m.box(bx1, bx1 + t, by0, by1, 0, 14, FENCE_W),
        ]
    if details:
        m.add_detail(*details, color=(150, 220, 120))


# ================================================== изба
def izba(m: Map, x0, y0, w=384, d=320, label="iz", door_side="s",
         windows=True):
    """Бревенчатый дом: пустой интерьер под аренду."""
    ext = 16
    x1, y1 = x0 + w, y0 + d
    wall_top = ZP + 160          # стены z[0..176] (земля z0, пол 0..8)
    details = []
    # стороны: (ось, a0,a1,f0,f1, сторона)
    sides = {
        "s": ("x", x0 + ext, x1 - ext, y0, y0 + ext),
        "n": ("x", x0 + ext, x1 - ext, y1 - ext, y1),
        "w": ("y", y0, y1, x0, x0 + ext),
        "e": ("y", y0, y1, x1 - ext, x1),
    }
    door_c = {"s": (x0 + x1) / 2, "n": (x0 + x1) / 2,
              "w": (y0 + y1) / 2, "e": (y0 + y1) / 2}[door_side]
    for side, (axis, a0, a1, f0, f1) in sides.items():
        openings = []
        if side == door_side:
            openings.append((door_c, DOOR_W, Z0 + 8, Z0 + 8 + DOOR_H))
        if windows:
            if side in ("s", "n"):
                wc = [a0 + (a1 - a0) * 0.25, a0 + (a1 - a0) * 0.75]
            else:
                wc = [a0 + (a1 - a0) * 0.35]
            for c in wc:
                if side == door_side and abs(c - door_c) < (WIN_W + DOOR_W) / 2 + 16:
                    continue
                openings.append((c, WIN_W, Z0 + 64, Z0 + 64 + WIN_H))
        wall(m, axis, a0, a1, f0, f1, 0, wall_top, LOG,
             openings=openings, hide_bottom=True, hide_top=False)
        # заполнение окон
        if windows and side != door_side:
            if side in ("s", "n"):
                wc = [a0 + (a1 - a0) * 0.25, a0 + (a1 - a0) * 0.75]
            else:
                wc = [a0 + (a1 - a0) * 0.35]
            for c in wc:
                window_fill(m, axis, c, f0, f1, Z0 + 64,
                            Z0 + 64 + WIN_H, details)
        elif windows and side == door_side:
            if side in ("s", "n"):
                wc = [a0 + (a1 - a0) * 0.25, a0 + (a1 - a0) * 0.75]
            else:
                wc = [a0 + (a1 - a0) * 0.35]
            for c in wc:
                if abs(c - door_c) < (WIN_W + DOOR_W) / 2 + 16:
                    continue
                window_fill(m, axis, c, f0, f1, Z0 + 64,
                            Z0 + 64 + WIN_H, details)
    # дверь + портал
    if door_side in ("s", "n"):
        axis, a0, a1, f0, f1 = sides[door_side]
        mid = (f0 + f1) / 2
        if door_side == "s":
            hinge, dvec = (door_c - DOOR_W / 2, mid), (1, 0)
        else:
            hinge, dvec = (door_c + DOOR_W / 2, mid), (-1, 0)
        portal = (door_c - DOOR_W / 2, door_c + DOOR_W / 2, f0, f1,
                  Z0 + 8, Z0 + 8 + DOOR_H)
    else:
        axis, a0, a1, f0, f1 = sides[door_side]
        mid = (f0 + f1) / 2
        if door_side == "w":
            hinge, dvec = (mid, door_c + DOOR_W / 2), (0, -1)
        else:
            hinge, dvec = (mid, door_c - DOOR_W / 2), (0, 1)
        portal = (f0, f1, door_c - DOOR_W / 2, door_c + DOOR_W / 2,
                  Z0 + 8, Z0 + 8 + DOOR_H)
    dname = f"{label}_d"
    m.add_door(dname, hinge, dvec, Z0 + 8)
    m.add_areaportal(dname, *portal)
    # пол (мир, перекрывает)
    m.add_world(m.box(x0 + ext, x1 - ext, y0 + ext, y1 - ext, 0, 8, WOODF,
                      hide=("nz",)))
    # двускатная крыша
    span = min(w, d) / 2
    rise = min(88, span * 0.5)
    if w >= d:
        yc = (y0 + y1) / 2
        k = rise / ((y1 - y0) / 2)
        details.append(_gable_x(m, x0, x1, y0, y1, wall_top, wall_top + rise,
                                ROOF_S))
        m.add_world(_slab(m, x0 - 16, x1 + 16, y0 - 16, yc,
                          wall_top - k * 16, wall_top + rise, 10, ROOF_S))
        m.add_world(_slab(m, x0 - 16, x1 + 16, yc, y1 + 16,
                          wall_top + rise, wall_top - k * 16, 10, ROOF_S))
    else:
        xc = (x0 + x1) / 2
        k = rise / ((x1 - x0) / 2)
        # хребёт вдоль Y: строим через зеркальный вызов
        details.append(_gable_y(m, x0, x1, y0, y1, wall_top,
                                wall_top + rise, ROOF_S))
        m.add_world(_slab_x(m, x0, xc, y0 - 16, y1 + 16,
                            wall_top - k * 16, wall_top + rise, 10, ROOF_S))
        m.add_world(_slab_x(m, xc, x1 + 16, y0 - 16, y1 + 16,
                            wall_top + rise, wall_top - k * 16, 10, ROOF_S))
    # свет
    m.light((x0 + x1) / 2, (y0 + y1) / 2, wall_top - 40, intensity=150)
    if details:
        m.add_detail(*details, color=(0, 170, 255))


def _gable_y(m, x0, x1, y0, y1, zb, zr, mat):
    y0, y1 = y0 + 1, y1 - 1      # не касаемся плоскостей стен
    """Фронтон с хребтом вдоль Y (скос по X)."""
    xc = (x0 + x1) / 2
    verts = [
        (x0, y0, zb), (x1, y0, zb), (xc, y0, zr),
        (x0, y1, zb), (x1, y1, zb), (xc, y1, zr),
    ]
    # (0,1,2) — торец y0 (нормаль -Y); (3,4,5) — торец y1 (+Y)
    faces = [(0, 1, 2), (4, 3, 5), (0, 3, 4, 1), (1, 4, 5, 2),
             (2, 5, 3, 0)]
    return m.poly(verts, faces, mat)


def _slab_x(m, x0, x1, y0, y1, za0, za1, t, mat):
    """Наклонная плита: za0 — на x0, za1 — на x1."""
    verts = [
        (x0, y0, za0), (x1, y0, za1), (x1, y1, za1), (x0, y1, za0),
        (x0, y0, za0 + t), (x1, y0, za1 + t), (x1, y1, za1 + t),
        (x0, y1, za0 + t),
    ]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6),
             (0, 4, 7, 3), (1, 2, 6, 5)]
    return m.poly(verts, faces, mat)


# ================================================== деревня
def village(m: Map):
    izbas = [
        # (x0, y0, дверь)
        (768, 256, "s"),
        (1408, 448, "w"),
        (2432, 384, "s"),
        (3200, 320, "w"),
        (896, -880, "n"),
        (1856, -1440, "s"),
        (2688, -768, "w"),
        (3456, -1360, "s"),
        (1920, -2320, "n"),
        (2944, -2480, "s"),
        (1152, -2080, "e"),
        (3520, -2960, "n"),
    ]
    for i, (x0, y0, ds) in enumerate(izbas):
        izba(m, x0, y0, w=384, d=320, label=f"iz{i}", door_side=ds)
        # сарай рядом
        sx, sy = x0 + 420, y0 + 40
        if sx + 200 < 4224:
            m.add_world(m.box(sx, sx + 176, sy, sy + 144, 0, 128, LOGD,
                              hide=("nz",)))
            m.add_world(_gable_x(m, sx, sx + 176, sy, sy + 144, 128, 176,
                                 ROOF_S))
        # забор вокруг участка
        props.wood_fence(m, x0 - 64, y0 - 64, x0 + 464, y0 - 64, h=88,
                         z=Z0, gaps=((x0 + 140, x0 + 244),))
        props.wood_fence(m, x0 - 64, y0 + 384, x0 + 464, y0 + 384, h=88,
                         z=Z0)
        props.wood_fence(m, x0 - 64, y0 - 64, x0 - 64, y0 + 384, h=88,
                         z=Z0)
        props.wood_fence(m, x0 + 464, y0 - 64, x0 + 464, y0 + 384, h=88,
                         z=Z0)
    # теплицы (стекло + рама)
    for gx, gy in ((2304, -1900), (1500, -2900)):
        greenhouse(m, gx, gy)
    # мелочь у домов
    for i, (x0, y0, ds) in enumerate(izbas[:8]):
        props.crate(m, x0 + 400, y0 + 300, Z0, 36)
        if i % 2 == 0:
            bench(m, x0 + 192, y0 - 40, Z0, rot="x")
    # фонари вдоль главной дороги
    for lx in (900, 1600, 2300, 3000):
        lamp(m, lx, 120, Z0, h=260)
    for ly in (-600, -1300, -2000, -2700):
        lamp(m, 1450, ly, Z0, h=260)
    # колодец
    wx, wy = 1740, -420
    m.add_detail(
        m.box(wx - 40, wx + 40, wy - 40, wy + 40, 6, 78, LOG),
        m.box(wx - 52, wx + 52, wy - 52, wy + 52, 78, 90, LOGD),
        m.box(wx - 6, wx + 6, wy - 46, wy - 34, 90, 182, LOGD),
        m.box(wx - 6, wx + 6, wy + 34, wy + 46, 90, 182, LOGD),
        m.box(wx - 56, wx + 56, wy - 8, wy + 8, 176, 200, ROOF_S),
        color=(180, 140, 90))


def greenhouse(m: Map, x0, y0):
    w, d, h = 288, 176, 96
    x1, y1 = x0 + w, y0 + d
    solids = [
        m.box(x0, x1, y0, y0 + 6, Z0, Z0 + h, GLASS),
        m.box(x0, x1, y1 - 6, y1, Z0, Z0 + h, GLASS),
        m.box(x0, x0 + 6, y0 + 6, y1 - 6, Z0, Z0 + h, GLASS),
        m.box(x1 - 6, x1, y0 + 6, y1 - 6, Z0, Z0 + h, GLASS),
    ]
    # рама
    for px in (x0, x1):
        for py in (y0, y1):
            solids.append(m.box(px - 5, px + 5, py - 5, py + 5, Z0 + 1,
                                Z0 + h + 8, LOGD))
    for px in range(int(x0) + 64, int(x1) - 32, 64):
        solids.append(m.box(px - 3, px + 3, y0 + 1, y0 + 5,
                            Z0 + 1, Z0 + h - 1, LOGD))
        solids.append(m.box(px - 3, px + 3, y1 - 5, y1 - 1,
                            Z0 + 1, Z0 + h - 1, LOGD))
    # скатная крыша из стекла
    yc = (y0 + y1) / 2
    solids.append(_slab(m, x0 - 8, x1 + 8, y0 - 8, yc, Z0 + h,
                        Z0 + h + 36, 5, GLASS))
    solids.append(_slab(m, x0 - 8, x1 + 8, yc, y1 + 8, Z0 + h + 36,
                        Z0 + h, 5, GLASS))
    m.add_detail(*solids, color=(170, 240, 200))


# ================================================== лесопилка
def factory(m: Map):
    x0, x1, y0, y1 = 2176, 3584, 2176, 3072
    ext = 24
    h_full = 320
    details = []
    # южная стена (к воротам двора): дверь-проём + окна
    wall(m, "x", x0 + ext, x1 - ext, y0, y0 + ext, 0, h_full, BRICK_D,
         openings=[(2880, 192, 0, 208),
                   (2400, WIN_W, 96, 96 + WIN_H),
                   (3300, WIN_W, 96, 96 + WIN_H)],
         hide_bottom=True, hide_top=False)
    # северная стена — полуразрушена (два сегмента разной высоты)
    m.add_world(m.box(x0 + ext, 2704, y1 - ext, y1, 0, h_full, BRICK_D,
                      hide=("nz",)))
    m.add_world(m.box(2832, x1 - ext, y1 - ext, y1, 0, 256, BRICK_D,
                      hide=("nz",)))
    # западная стена — с провалом
    m.add_world(m.box(x0, x0 + ext, y0 + ext, 2600, 0, h_full, BRICK_D,
                      hide=("nz",)))
    m.add_world(m.box(x0, x0 + ext, 2760, y1 - ext, 0, 280, BRICK_D,
                      hide=("nz",)))
    # восточная стена — с большим проёмом под технику
    wall(m, "y", y0 + ext, 2500, x1 - ext, x1, 0, 300, BRICK_D,
         openings=[(2300, WIN_W, 120, 120 + WIN_H)],
         hide_bottom=True, hide_top=False)
    wall(m, "y", 2700, y1 - ext, x1 - ext, x1, 0, 300, BRICK_D,
         openings=[], hide_bottom=True, hide_top=False)
    # внутренний пол
    m.add_world(m.box(x0 + ext, x1 - ext, y0 + ext, y1 - ext, 0, 8, CONCF,
                      hide=("nz",)))
    # частичная кровля + балки
    m.add_world(m.box(x0 + ext, 2704, y0 + ext, 2704, h_full, h_full + 14,
                      "fallsrp/metal_rust", hide=("nz",)))
    for bx in range(x0 + 64, x1 - 64, 224):
        details.append(m.box(bx, bx + 14, y0 + ext, y1 - ext, h_full,
                             h_full + 18, LOGD))
    # окна-заполнения южной стены
    for c in (2400, 3300):
        window_fill(m, "x", c, y0, y0 + ext, 96, 96 + WIN_H, details)
    window_fill(m, "y", 2300, x1 - ext, x1, 120, 120 + WIN_H, details)
    # заводская труба (сужающийся штабель)
    cx0, cx1, cy0, cy1 = 3328, 3456, 2560, 2688
    segs = [(0, 300, 128), (300, 600, 112), (600, 900, 96), (900, 1080, 80)]
    for za, zb, wd in segs:
        ox = (128 - wd) / 2
        m.add_world(m.box(cx0 + ox, cx1 - ox, cy0 + ox, cy1 - ox, za, zb,
                          BRICK_D, hide=("nz",) if za == 0 else ()))
    m.add_detail(m.box(cx0 + 8, cx1 - 8, cy0 + 8, cy1 - 8, 1080, 1104,
                       "fallsrp/brick_red"),
                 color=(180, 90, 70))
    # деревянная водонапорная башня
    tx0, ty0 = 3840, 1792
    tower = []
    for px in (tx0, tx0 + 144):
        for py in (ty0, ty0 + 144):
            tower.append(m.box(px - 8, px + 8, py - 8, py + 8, 0, 384,
                               LOGD))
    tower.append(m.box(tx0 - 16, tx0 + 160, ty0 - 16, ty0 + 160, 384, 512,
                       LOGD))
    tower.append(m.box(tx0 - 24, tx0 + 168, ty0 - 24, ty0 + 168, 512, 528,
                       ROOF_S))
    # раскосы
    tower.append(m.box(tx0 - 8, tx0 + 152, ty0 + 68, ty0 + 76, 120, 132,
                       LOGD))
    tower.append(m.box(tx0 + 68, tx0 + 76, ty0 - 8, ty0 + 152, 240, 252,
                       LOGD))
    m.add_detail(*tower, color=(200, 150, 90))
    # кран-балка
    crane = [
        m.box(1792, 1848, 2304, 2360, 0, 480, METAL),
        m.box(1848, 2240, 2316, 2348, 440, 476, METAL),
        m.box(1744, 1792, 2316, 2348, 400, 476, "fallsrp/metal_rust"),
        m.box(2180, 2190, 2326, 2338, 280, 440, METAL),
        m.box(2160, 2210, 2316, 2348, 250, 280, METAL),
        m.box(1808, 1832, 2320, 2344, 480, 560, METAL),
    ]
    m.add_detail(*crane, color=(255, 200, 80))
    # штабеля бревен
    for sx, sy in ((1820, 2560), (1820, 2680), (2460, 2860)):
        stack = []
        for row in range(4):
            for layer in range(2 if row < 3 else 1):
                zz = Z0 + 8 + row * 44
                ya = sy + layer * 44
                stack.append(m.box(sx, sx + 300, ya, ya + 40, zz, zz + 40,
                                   LOG,
                                   mats={"px": "fallsrp/log_end",
                                         "nx": "fallsrp/log_end"}))
        m.add_detail(*stack, color=(210, 170, 110))
    # навес со штабелем
    shed = []
    for px in (3712, 4016):
        for py in (2944, 3184):
            shed.append(m.box(px - 8, px + 8, py - 8, py + 8, 0, 220,
                              LOGD))
    shed.append(_slab(m, 3696, 4032, 2928, 3200, 220, 256, 10,
                      "fallsrp/metal_rust"))
    m.add_detail(*shed, color=(200, 150, 90))
    # мусор/ящики во дворе
    props.crate(m, 3400, 2260, Z0, 48)
    props.crate(m, 3460, 2320, Z0, 40)
    props.crate(m, 2050, 3250, Z0, 44)
    if details:
        m.add_detail(*details, color=(0, 170, 255))
    # забор двора (сетка) с воротами на юге
    fy0, fy1 = YARD[2], YARD[3]
    fx0, fx1 = YARD[0], YARD[1]
    props.fence_run(m, fx0, fy1, fx1, fy1, h=176, z=Z0,
                    gaps=((2760, 3000),))          # юг (к воротам)
    props.fence_run(m, fx0, fy0, fx0, fy1, h=176, z=Z0)
    props.fence_run(m, fx1, fy0, fx1, fy1, h=176, z=Z0)
    props.fence_run(m, fx0, fy0, fx1, fy0, h=176, z=Z0)
    # фонарь у ворот
    lamp(m, 2700, 1720, Z0, h=280)


# ================================================== сосновый бор
def forest(m: Map):
    import numpy as np
    rng = np.random.default_rng(42)

    def band(x0, x1, y0, y1, step=176, s=(0.8, 1.15)):
        xs = np.arange(x0 + 48, x1 - 32, step)
        ys = np.arange(y0 + 48, y1 - 32, step)
        for x in xs:
            for y in ys:
                jx = float(rng.integers(-40, 41))
                jy = float(rng.integers(-40, 41))
                sc = float(rng.uniform(*s))
                if rng.random() < 0.72:
                    pine(m, float(x) + jx, float(y) + jy, Z0, s=sc)
                else:
                    deciduous(m, float(x) + jx, float(y) + jy, Z0, s=sc * 0.9)

    band(*FOREST_E)
    band(*FOREST_N)
    band(*FOREST_S)
    # роща между избами
    scattered = [
        (640, 1200), (1050, 1520), (2100, 900), (2700, 1300),
        (3600, 700), (3900, -400), (640, -1400), (1250, -1150),
        (2450, -1150), (3800, -1900), (760, -2500), (1560, -3150),
        (2450, -3100), (3300, -3300), (4000, -2900), (4050, -1000),
        (4050, 200), (600, 3300), (1800, 3350), (3300, 3480),
        (3900, 1450), (1100, 1050), (2900, 700),
    ]
    for i, (x, y) in enumerate(scattered):
        if i % 3 == 0:
            deciduous(m, x, y, Z0, s=0.95)
        else:
            pine(m, x, y, Z0, s=float(rng.uniform(0.85, 1.2)))
    # зелень вдоль набережной правого берега
    for y in (600, 1300, -900, -2300, 3000):
        deciduous(m, 560, y, Z0, s=0.8)
