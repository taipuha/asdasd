#!/usr/bin/env python3
"""Левый берег: гетто-квартал, супермаркет, мэрия со сквером, полиция, особняк."""
from __future__ import annotations

import math

from geo import Map
from layout import (DOOR_H, DOOR_W, EXT_WALL, FLOOR_H, INT_WALL, WIN_H,
                    WIN_MARGIN, WIN_SPACING, WIN_SILL, WIN_W, Z0, ZP)
import props
from props import bench, deciduous, lamp, urn

BRICK = "fallsrp/brick_red"
BRICK_D = "fallsrp/brick_dark"
CREAM = "fallsrp/plaster_cream"
WHITE = "fallsrp/plaster_white"
CONC = "fallsrp/concrete_wall"
CONCF = "fallsrp/concrete_floor"
SLABM = "fallsrp/concrete_slab"
TILE = "fallsrp/stone_tile"
STONE = "fallsrp/stone_wall"
ROOF_S = "fallsrp/roof_slate"
ROOF_M = "fallsrp/roof_metal"
WOODF = "fallsrp/wood_floor"
WOODP = "fallsrp/wood_plank"
GLASS = "fallsrp/glass"
METAL = "fallsrp/metal_grey"


# ---------------------------------------------------------------- проёмы
def wall(m, axis, a0, a1, f0, f1, z0, z1, mat, openings=(), hide_bottom=True,
         hide_top=False):
    """Стена (world) с проёмами."""
    pts = {a0, a1}
    for c, w, _, _ in openings:
        pts.add(c - w / 2)
        pts.add(c + w / 2)
    brk = sorted(p for p in pts if a0 - 1e-6 <= p <= a1 + 1e-6)
    if brk[0] > a0:
        brk = [a0] + brk
    if brk[-1] < a1:
        brk = brk + [a1]
    hide = set()
    if hide_bottom:
        hide.add("nz")
    if hide_top:
        hide.add("pz")
    solids = []
    for i in range(len(brk) - 1):
        p, q = brk[i], brk[i + 1]
        if q - p < 1:
            continue
        cover = sorted((oz0, oz1) for (c, w, oz0, oz1) in openings
                       if c - w / 2 <= p + 1e-6 and c + w / 2 >= q - 1e-6)
        cur, spans = z0, []
        for a, b in cover:
            if a > cur:
                spans.append((cur, a))
            cur = max(cur, b)
            if cur >= z1:
                break
        if cur < z1:
            spans.append((cur, z1))
        for sz0, sz1 in spans:
            if sz1 - sz0 < 1:
                continue
            if axis == "x":
                sol = m.box(p, q, f0, f1, sz0, sz1, mat, hide=tuple(hide))
            else:
                sol = m.box(f0, f1, p, q, sz0, sz1, mat, hide=tuple(hide))
            solids.append(sol)
    m.add_world(*solids)
    return solids


def window_fill(m, axis, center, f0, f1, z0, z1, details):
    """Стекло + рама + подоконник (func_detail) для окна."""
    w = WIN_W
    a_lo, a_hi = center - w / 2, center + w / 2
    thick = f1 - f0
    fc = (f0 + f1) / 2
    if axis == "x":
        details.append(m.box(a_lo + 1, a_hi - 1, fc - 2, fc + 2,
                             z0 + 1, z1 - 1, GLASS))
        # рама: каждая грань на своём сдвиге — без копланарности
        details.append(m.box(a_lo + 2, a_lo + 7, f0 + 4, f1 - 4,
                             z0, z0 + 7, METAL))
        details.append(m.box(a_hi - 7, a_hi - 2, f0 + 4, f1 - 4,
                             z0, z0 + 7, METAL))
        details.append(m.box(a_lo + 2, a_hi - 2, f0 + 4, f1 - 4,
                             z1 - 7, z1, METAL))
        details.append(m.box(center - 3, center + 3, f0 + 5, f1 - 5,
                             z0 + 2, z1 - 2, METAL))  # средник
        # подоконник снаружи (наружная грань стены)
        out_f = f0 if f0 < (Z0 + 1000) and axis == "x" else f1
        details.append(m.box(a_lo - 6, a_hi + 6,
                             min(f0 - 8, f0), max(f1, f1 + 8),
                             z0 - 6, z0 - 1, SLABM))
    else:
        details.append(m.box(fc - 2, fc + 2, a_lo + 1, a_hi - 1,
                             z0 + 1, z1 - 1, GLASS))
        details.append(m.box(f0 + 4, f1 - 4, a_lo + 2, a_lo + 7,
                             z0, z0 + 7, METAL))
        details.append(m.box(f0 + 4, f1 - 4, a_hi - 7, a_hi - 2,
                             z0, z0 + 7, METAL))
        details.append(m.box(f0 + 4, f1 - 4, a_lo + 2, a_hi - 2,
                             z1 - 7, z1, METAL))
        details.append(m.box(f0 + 5, f1 - 5, center - 3, center + 3,
                             z0 + 2, z1 - 2, METAL))
        details.append(m.box(min(f0 - 8, f0), max(f1, f1 + 8),
                             a_lo - 6, a_hi + 6, z0 - 6, z0 - 1, SLABM))


def _win_centers(a0, a1, doors, floors_z):
    """Центры окон вдоль стены, без пересечения с дверными проёмами."""
    length = a1 - a0
    n = max(1, int((length - 2 * WIN_MARGIN) // WIN_SPACING))
    cands = []
    for i in range(n + 1):
        c = a0 + WIN_MARGIN + i * WIN_SPACING
        if c + WIN_W / 2 > a1 - 12 or c - WIN_W / 2 < a0 + 12:
            continue
        cands.append(c)
    # центрируем ряд
    if cands:
        mid = (cands[0] + cands[-1]) / 2
        shift = (a0 + a1) / 2 - mid
        cands = [c + shift for c in cands]
    # отбрасываем пересекающиеся с дверями
    out = []
    for c in cands:
        clash = False
        for dc, dw in doors:
            if abs(c - dc) < (WIN_W + dw) / 2 + 8:
                clash = True
                break
        if not clash:
            out.append(c)
    return out


# ---------------------------------------------------------------- здание
def building(m, x0, x1, y0, y1, *, floors=2, wall_mat=BRICK,
             floor_mat=CONCF, upper_mat=WOODF, roof="flat",
             roof_mat=ROOF_S, doors=(), windows=True, partition=True,
             stairs=True, interior=True, chimneys=0, parapet=True,
             wall_bottom=ZP + 1, wall_top=None, label="", roof_over=16,
             flat_roof_mat=STONE, passages=(), stair_rect=None):
    """Универсальный корпус: стены с проёмами, этажи, крыша, двери+порталы."""
    if wall_top is None:
        wall_top = ZP + floors * FLOOR_H
    details = []
    # двери: (side, center, width)
    door_specs = list(doors)
    side_walls = {  # (ось, a0, a1, f0, f1, сторона)
        "s": ("x", x0 + EXT_WALL, x1 - EXT_WALL, y0, y0 + EXT_WALL),
        "n": ("x", x0 + EXT_WALL, x1 - EXT_WALL, y1 - EXT_WALL, y1),
        "w": ("y", y0, y1, x0, x0 + EXT_WALL),
        "e": ("y", y0, y1, x1 - EXT_WALL, x1),
    }
    win_doors = {k: [] for k in side_walls}
    for side, c, w in door_specs:
        win_doors[side].append((c, w))
    pass_specs = {k: [] for k in side_walls}
    for side, c, w, top in passages:
        pass_specs[side].append((c, w, top))

    # --- наружные стены
    for side, (axis, a0, a1, f0, f1) in side_walls.items():
        openings = []
        # двери (только 1-й этаж)
        for c, w in win_doors[side]:
            openings.append((c, w, ZP + 3, ZP + 3 + DOOR_H))
        # открытые проходы (арки и т.п.)
        for c, w, top in pass_specs[side]:
            openings.append((c, w, ZP, top))
        # окна
        if windows:
            centers = _win_centers(
                a0, a1,
                win_doors[side] + [(c, w) for c, w, _ in pass_specs[side]],
                None)
            for f in range(floors):
                sill = ZP + f * FLOOR_H + WIN_SILL
                hdr = sill + WIN_H
                if hdr > wall_top - 8:
                    continue
                for c in centers:
                    openings.append((c, WIN_W, sill, hdr))
        wall(m, axis, a0, a1, f0, f1, wall_bottom, wall_top, wall_mat,
             openings=openings, hide_bottom=True,
             hide_top=(roof == "flat"))
        # заполнение окон + двери/порталы
        if windows:
            centers = _win_centers(
                a0, a1,
                win_doors[side] + [(c, w) for c, w, _ in pass_specs[side]],
                None)
            for f in range(floors):
                sill = ZP + f * FLOOR_H + WIN_SILL
                hdr = sill + WIN_H
                if hdr > wall_top - 8:
                    continue
                for c in centers:
                    window_fill(m, axis, c, f0, f1, sill, hdr, details)
        for c, w in win_doors[side]:
            dname = f"{label}_d{side}_{c:g}"
            mid = (f0 + f1) / 2
            if axis == "x":
                if side == "s":
                    hinge, dvec = (c - w / 2, mid), (1, 0)
                else:
                    hinge, dvec = (c + w / 2, mid), (-1, 0)
                portal = (c - w / 2, c + w / 2, f0, f1, ZP + 3, ZP + 3 + DOOR_H)
            else:
                if side == "w":
                    hinge, dvec = (mid, c + w / 2), (0, -1)
                else:
                    hinge, dvec = (mid, c - w / 2), (0, 1)
                portal = (f0, f1, c - w / 2, c + w / 2, ZP + 3, ZP + 3 + DOOR_H)
            m.add_door(dname, hinge, dvec, ZP + 3)
            m.add_areaportal(dname, *portal)

    # --- внутренние перегородки + этажи
    if interior:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        ix0, ix1 = x0 + EXT_WALL, x1 - EXT_WALL
        iy0, iy1 = y0 + EXT_WALL, y1 - EXT_WALL
        span_x, span_y = ix1 - ix0, iy1 - iy0
        # пол первого этажа (2 ед. над плитой — без z-fight)
        m.add_world(m.box(ix0 + 1, ix1 - 1, iy0 + 1, iy1 - 1, ZP + 1, ZP + 3, floor_mat,
                          hide=("nz",)))
        # перегородка между комнатами (по длинной стороне)
        part_open = []
        if partition and min(span_x, span_y) >= 320:
            if span_x >= span_y:
                px = round(cx / 8) * 8
                part_open = [("y", px - INT_WALL / 2, px + INT_WALL / 2,
                              iy0, iy1, cy)]
                for f in range(floors):
                    fz = ZP + f * FLOOR_H
                    wall(m, "y", iy0, iy1, px - INT_WALL / 2,
                         px + INT_WALL / 2, fz, fz + FLOOR_H - 8, wall_mat,
                         openings=[(cy, DOOR_W, fz, fz + DOOR_H)],
                         hide_bottom=False, hide_top=True)
                    dname = f"{label}_p{f}"
                    m.add_door(dname, (px, cy + DOOR_W / 2), (0, -1), fz)
                    m.add_areaportal(dname, px - INT_WALL / 2,
                                     px + INT_WALL / 2,
                                     cy - DOOR_W / 2, cy + DOOR_W / 2,
                                     fz, fz + DOOR_H)
            else:
                py = round(cy / 8) * 8
                for f in range(floors):
                    fz = ZP + f * FLOOR_H
                    wall(m, "x", ix0, ix1, py - INT_WALL / 2,
                         py + INT_WALL / 2, fz, fz + FLOOR_H - 8, wall_mat,
                         openings=[(cx, DOOR_W, fz, fz + DOOR_H)],
                         hide_bottom=False, hide_top=True)
                    dname = f"{label}_p{f}"
                    m.add_door(dname, (cx + DOOR_W / 2, py), (-1, 0), fz)
                    m.add_areaportal(dname, cx - DOOR_W / 2,
                                     cx + DOOR_W / 2,
                                     py - INT_WALL / 2, py + INT_WALL / 2,
                                     fz, fz + DOOR_H)
        # межэтажные перекрытия + лестница
        if floors > 1 and stair_rect is None:
            if span_x >= span_y:
                sx = ix0 + 32
                stair_rect = (sx, sx + 192, iy1 - 40, iy1 - 2)
            else:
                sy = iy0 + 32
                stair_rect = (ix1 - 40, ix1 - 2, sy, sy + 192)
        for f in range(1, floors):
            fz_top = ZP + f * FLOOR_H
            fz0 = fz_top - 8
            hole = stair_rect if (stairs and f == 1 and stair_rect) else None
            _floor_slab(m, ix0, ix1, iy0, iy1, fz0, fz_top, upper_mat,
                        hole)
        # лестница
        if stairs and stair_rect and floors > 1:
            rr = stair_rect
            long_side = max(rr[1] - rr[0], rr[3] - rr[2])
            for sf in range(floors - 1):
                _stair(m, rr, ZP + 3 + sf * (FLOOR_H + 2),
                       steps=8, rise=FLOOR_H // 8,
                       run=max(10, round(long_side / 8)))
        # свет в комнатах
        for f in range(floors):
            fz = ZP + f * FLOOR_H + FLOOR_H - 24
            if f == floors - 1 and roof == "flat":
                fz = wall_top - 36
            m.light(cx - (span_x / 4 if span_x >= span_y else 0),
                    cy - (span_y / 4 if span_y > span_x else 0), fz,
                    intensity=170)
            m.light(cx + (span_x / 4 if span_x >= span_y else 0),
                    cy + (span_y / 4 if span_y > span_x else 0), fz,
                    intensity=170)

    # --- крыша
    if roof == "flat":
        m.add_world(m.box(x0 + 1, x1 - 1, y0 + 1, y1 - 1,
                          wall_top, wall_top + 16,
                          flat_roof_mat, hide=("nz",)))
        # потолок верхнего этажа (косметика)
        details.append(m.box(x0 + EXT_WALL, x1 - EXT_WALL,
                             y0 + EXT_WALL, y1 - EXT_WALL,
                             wall_top - 8, wall_top, WHITE))
        if parapet:
            t = 16
            hp = wall_top + 16
            details += [
                m.box(x0, x1, y0, y0 + t, hp, hp + 32, wall_mat),
                m.box(x0, x1, y1 - t, y1, hp, hp + 32, wall_mat),
                m.box(x0, x0 + t, y0 + t, y1 - t, hp, hp + 32, wall_mat),
                m.box(x1 - t, x1, y0 + t, y1 - t, hp, hp + 32, wall_mat),
            ]
        # вентиляция
        details.append(m.box(x0 + 64, x0 + 128, y0 + 64, y0 + 128,
                             wall_top + 16, wall_top + 56, METAL))
        details.append(m.box(x0 + 64, x0 + 88, y0 + 64, y0 + 88,
                             wall_top + 56, wall_top + 120, METAL))
        details.append(m.box(x1 - 160, x1 - 112, y1 - 128, y1 - 80,
                             wall_top + 16, wall_top + 48, METAL))
        for i in range(chimneys):
            chx = x0 + 48 + i * 96
            chy = y1 - 72
            details.append(m.box(chx, chx + 36, chy, chy + 36,
                                 wall_top + 16, wall_top + 112, BRICK_D))
            details.append(m.box(chx - 6, chx + 42, chy - 6, chy + 42,
                                 wall_top + 112, wall_top + 124, STONE))
    else:  # двускатная
        ov = roof_over
        span = (y1 - y0) / 2
        rise = min(96, span * 0.45)
        zr = wall_top + rise
        yc = (y0 + y1) / 2
        k = rise / span
        details.append(_gable_x(m, x0, x1, y0, y1, wall_top, zr, roof_mat))
        # свесы
        m.add_world(_slab(m, x0 - ov, x1 + ov, y0 - ov, yc,
                          wall_top - k * ov, zr, 12, roof_mat))
        m.add_world(_slab(m, x0 - ov, x1 + ov, yc, y1 + ov,
                          zr, wall_top - k * ov, 12, roof_mat))
        if chimneys:
            for i in range(chimneys):
                chx = x0 + 64 + i * 120
                details.append(m.box(chx, chx + 36, yc - 18, yc + 18,
                                     zr, zr + 40, BRICK_D))
                details.append(m.box(chx - 6, chx + 42, yc - 24, yc + 24,
                                     zr + 40, zr + 52, STONE))
    if details:
        m.add_detail(*details, color=(0, 170, 255))
    return dict(wall_top=wall_top)


def _floor_slab(m, ix0, ix1, iy0, iy1, z0, z1, mat, hole=None):
    """Перекрытие с проёмом под лестницу (hole: x0,x1,y0,y1)."""
    ix0, ix1, iy0, iy1 = ix0 + 1, ix1 - 1, iy0 + 1, iy1 - 1
    if hole is not None:
        hx0, hx1, hy0, hy1 = hole
        hole = (max(hx0, ix0), min(hx1, ix1),
                max(hy0, iy0), min(hy1, iy1))
        if hole[1] - hole[0] < 8 or hole[3] - hole[2] < 8:
            hole = None
    if hole is None:
        m.add_world(m.box(ix0, ix1, iy0, iy1, z0, z1, mat,
                          mats={"nz": WHITE}, hide=("nz",)))
        return
    hx0, hx1, hy0, hy1 = hole
    parts = [
        (ix0, ix1, iy0, hy0),
        (ix0, ix1, hy1, iy1),
        (ix0, hx0, hy0, hy1),
        (hx1, ix1, hy0, hy1),
    ]
    for a, b, c, d in parts:
        if b - a < 1 or d - c < 1:
            continue
        m.add_world(m.box(a, b, c, d, z0, z1, mat, mats={"nz": WHITE}))


def _stair(m, rect, z0, steps=8, rise=14, run=24):
    """Прямая лестница: ступени вдоль X, примыкающая к стене (y1 — стена)."""
    x0, x1, y0, y1 = rect
    solids = []
    total_run = steps * run
    if x1 - x0 >= y1 - y0:
        sx = x0
        for i in range(steps):
            a = sx + i * run
            b = a + run
            if b > x1:
                break
            solids.append(m.box(a, b, y0, y1, z0, z0 + rise * (i + 1),
                                SLABM, hide=("nz",)))
    else:
        sy = y0
        for i in range(steps):
            a = sy + i * run
            b = a + run
            if b > y1:
                break
            solids.append(m.box(x0, x1, a, b, z0, z0 + rise * (i + 1),
                                SLABM, hide=("nz",)))
    if solids:
        m.add_detail(*solids, color=(200, 200, 60))
    return total_run


def _slab(m, x0, x1, y0, y1, za0, za1, t, mat, hide=()):
    """Наклонная плита (заат по Y: za0 — на y0, za1 — на y1)."""
    verts = [
        (x0, y0, za0), (x1, y0, za0), (x1, y1, za1), (x0, y1, za1),
        (x0, y0, za0 + t), (x1, y0, za0 + t), (x1, y1, za1 + t),
        (x0, y1, za1 + t),
    ]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6),
             (0, 4, 7, 3), (1, 2, 6, 5)]
    return m.poly(verts, faces, mat, hide=hide)


def _gable_x(m, x0, x1, y0, y1, zb, zr, mat):
    """Треумная фронтона (хребёт вдоль X)."""
    x0, x1 = x0 + 1, x1 - 1      # не касаемся плоскостей стен
    yc = (y0 + y1) / 2
    verts = [
        (x0, y0, zb), (x0, y1, zb), (x0, yc, zr),
        (x1, y0, zb), (x1, y1, zb), (x1, yc, zr),
    ]
    faces = [(0, 1, 4, 3), (0, 3, 5, 2), (2, 5, 4, 1), (0, 2, 1), (3, 4, 5)]
    return m.poly(verts, faces, mat)


def tri_prism(m, pts2d, a0, a1, axis="y", mat=WHITE):
    """Треольная призма: pts2d — 3 точки в плоскости (для axis='y': x,z),
    вытягивается вдоль Y от a0 до a1."""
    if axis == "y":
        verts = [(p[0], a0, p[1]) for p in pts2d] + \
                [(p[0], a1, p[1]) for p in pts2d]
    else:
        verts = [(a0, p[0], p[1]) for p in pts2d] + \
                [(a1, p[0], p[1]) for p in pts2d]
    # ориентация зависит от обхода pts2d (в плоскости u,z)
    (u0, z0), (u1, z1), (u2, z2) = pts2d
    area2 = (u1 - u0) * (z2 - z0) - (u2 - u0) * (z1 - z0)
    if abs(area2) < 1e-9:
        raise ValueError("вырожденный треугольник")
    if area2 < 0:   # обход по часовой в (u,z) — базовая ориентация
        faces = [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4),
                 (2, 0, 3, 5)]
    else:
        faces = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2),
                 (2, 5, 3, 0)]
    return m.poly(verts, faces, mat)


def octagon(m, cx, cy, r, z0, z1, mat, phase=0.0, hide=()):
    verts = []
    for i in range(8):
        a = phase + i * math.pi / 4
        verts.append((cx + r * math.cos(a), cy + r * math.sin(a), z0))
    for i in range(8):
        a = phase + i * math.pi / 4
        verts.append((cx + r * math.cos(a), cy + r * math.sin(a), z1))
    faces = [tuple(range(7, -1, -1)), tuple(range(8, 16))]
    for i in range(8):
        j = (i + 1) % 8
        faces.append((i, j, 8 + j, 8 + i))
    return m.poly(verts, faces, mat, hide=hide)


def ring_sector(m, cx, cy, r_out, r_in, z0, z1, a0, a1, mat):
    def pt(r, a, z):
        return (cx + r * math.cos(a), cy + r * math.sin(a), z)
    verts = [pt(r_out, a0, z0), pt(r_out, a1, z0), pt(r_in, a1, z0),
             pt(r_in, a0, z0), pt(r_out, a0, z1), pt(r_out, a1, z1),
             pt(r_in, a1, z1), pt(r_in, a0, z1)]
    faces = [(4, 5, 6, 7), (0, 3, 2, 1), (0, 1, 5, 4), (2, 3, 7, 6),
             (3, 0, 4, 7), (1, 2, 6, 5)]
    return m.poly(verts, faces, mat)


# =========================================================== ГЕТТО (NW)
def old_town(m: Map):
    b = []
    # (x0,x1,y0,y1,floors,мат,label,двери)
    spec = [
        (-4288, -3904, 640, 2816, 3, BRICK, "ot1",
         [("s", -4096, 64)]),
        (-4288, -3200, 2816, 3168, 3, BRICK, "ot2",
         [("n", -3744, 64)]),
        (-3584, -3200, 1152, 2816, 2, BRICK, "ot3",
         [("e", 2400, 64)]),
        (-3904, -3200, 800, 1152, 2, BRICK, "ot4", []),
        (-4288, -3664, -640, 448, 2, CREAM, "ot5",
         [("s", -3968, 64)]),
        (-3584, -2960, -640, 448, 3, BRICK_D, "ot6",
         [("s", -3272, 64)]),
        (-3200, -2752, 1152, 2496, 3, BRICK, "ot7",
         [("e", -2960, 64)]),
        (-3200, -2752, 2496, 3168, 2, BRICK, "ot8",
         [("n", -2976, 64)]),
    ]
    passage_ot4 = []
    for x0, x1, y0, y1, fl, mat, lab, doors in spec:
        if lab == "ot4":
            passage_ot4 = [("s", -3696, 128, 120), ("n", -3696, 128, 120)]
        building(m, x0, x1, y0, y1, floors=fl, wall_mat=mat, doors=doors,
                 chimneys=1 if fl >= 3 else 0, label=lab,
                 partition=True, stairs=True, passages=passage_ot4,
                 stair_rect=(-3872, -3784, 1088, 1126) if lab == "ot4"
                 else None)
        passage_ot4 = []

    # --- арочный проход в ot4 (сквозной, с севера на юг)
    ax0, ax1 = -3760, -3632   # проём по X
    ceil = 120                # потолок прохода = низ перекрытия 2-го этажа
    details = []
    # перегородки по бокам прохода с дверями в комнаты
    for fx0, fx1, dv, nm in ((-3776, -3760, (1, 0), "arch_w"),
                             (-3632, -3616, (-1, 0), "arch_e")):
        wall(m, "y", 824, 1128, fx0, fx1, ZP, ceil, BRICK,
             openings=[(976, DOOR_W, ZP + 3, ZP + 3 + DOOR_H)],
             hide_bottom=True, hide_top=True)
        if dv[0] > 0:
            hinge = (fx1, 976 + DOOR_W / 2)
        else:
            hinge = (fx0, 976 - DOOR_W / 2)
        portal = (fx0, fx1, 976 - DOOR_W / 2, 976 + DOOR_W / 2,
                  ZP, ZP + DOOR_H)
        m.add_door(nm, hinge, dv, ZP + 3)
        m.add_areaportal(nm, *portal)
    # клинья-имитация арка на обоих торцах прохода
    for y_face, y_in in ((800, 824), (1152, 1128)):
        details.append(tri_prism(
            m, [(ax0, ceil), (ax0 + 40, ceil), (ax0, ceil - 36)],
            min(y_face, y_in), max(y_face, y_in), mat=BRICK))
        details.append(tri_prism(
            m, [(ax1, ceil), (ax1 - 40, ceil), (ax1, ceil - 36)],
            min(y_face, y_in), max(y_face, y_in), mat=BRICK))
    # фонарь и деревья во дворе
    lamp(m, -3744, 1500, ZP, h=260)
    lamp(m, -3744, 2400, ZP, h=260)
    deciduous(m, -3820, 1750, ZP, s=0.9)
    deciduous(m, -3660, 2550, ZP, s=0.8)
    bench(m, -3860, 2100, ZP, rot="y")
    # бельевые верёвки между стенами двора
    lines = []
    for ly in (1400, 1850, 2300):
        lines.append(m.box(-3904, -3584, ly, ly + 2, 236, 238, METAL))
        for cx in (-3830, -3760, -3680, -3620):
            lines.append(m.box(cx, cx + 26, ly, ly + 2, 196, 236, WHITE))
    m.add_detail(*lines, color=(240, 240, 240))
    # дымоходы/парапеты уже в building(); урны и фонари по улицам
    for ux in (-4440, -3080):
        lz = Z0 if ux < -4288 else ZP
        lamp(m, ux, 1200, lz)
        lamp(m, ux, 2600, lz)
        urn(m, ux + 40, 1800, lz)
    lamp(m, -4440, -300, Z0)
    lamp(m, -3080, -300, ZP)


# =========================================================== СУПЕРМАРКЕТ
def supermarket(m: Map):
    x0, x1, y0, y1 = -2176, -960, 1792, 2944
    wall_top = ZP + 160
    ext = EXT_WALL
    details = []
    # южная витрина: два больших окна + двойные двери по центру
    south_open = [
        (-1856, 448, ZP + 24, ZP + 144),   # витрина запад (-2080..-1632)
        (-1216, 400, ZP + 24, ZP + 144),   # витрина восток (-1416..-1016)
        (-1568, DOOR_W, ZP + 3, ZP + 3 + DOOR_H),  # дверь 1 (-1600..-1536)
        (-1504, DOOR_W, ZP + 3, ZP + 3 + DOOR_H),  # дверь 2 (-1536..-1472)
    ]
    wall(m, "x", x0 + ext, x1 - ext, y0, y0 + ext, ZP + 1, wall_top, CONC,
         openings=south_open, hide_top=True)
    # север, запад, восток — обычные стены + окна-налётчики
    wall(m, "x", x0 + ext, x1 - ext, y1 - ext, y1, ZP + 1, wall_top, CONC,
         openings=[(-1600, WIN_W, ZP + 48, ZP + 112),
                   (-1300, WIN_W, ZP + 48, ZP + 112)],
         hide_top=True)
    wall(m, "y", y0, y1, x0, x0 + ext, ZP + 1, wall_top, CONC,
         openings=[(2400, WIN_W, ZP + 48, ZP + 112)], hide_top=True)
    # восточная стена с проёмом под погрузочный бокс
    wall(m, "y", y0, y1, x1 - ext, x1, ZP + 1, wall_top, CONC,
         openings=[(-2176, 256, ZP + 3, ZP + 3 + 128)], hide_top=True)
    # окна севера и запава: заполнение
    for c in (-1600, -1300):
        window_fill(m, "x", c, y1 - ext, y1, ZP + 48, ZP + 112, details)
    window_fill(m, "y", 2400, x0, x0 + ext, ZP + 48, ZP + 112, details)
    # стекла витрин + средники
    for c, w, za, zb in south_open[:2]:
        details.append(m.box(c - w / 2, c + w / 2, y0 + ext / 2 - 3,
                             y0 + ext / 2 + 3, za + 1, zb - 1, GLASS))
        xx = c - w / 2
        while xx < c + w / 2:
            details.append(m.box(xx - 5, xx + 5, y0 + 4, y0 + ext - 4,
                                 za, zb - 8, METAL))
            xx += 112
        details.append(m.box(c - w / 2, c + w / 2, y0 + 4, y0 + ext - 4,
                             zb - 8, zb, METAL))
    # двери + порталы
    m.add_door("sm_d1", (-1600, y0), (1, 0), ZP, speed=140)
    m.add_areaportal("sm_d1", -1600, -1536, y0, y0 + ext, ZP + 3, ZP + 3 + DOOR_H)
    m.add_door("sm_d2", (-1472, y0), (-1, 0), ZP, speed=140)
    m.add_areaportal("sm_d2", -1536, -1472, y0, y0 + ext, ZP + 3, ZP + 3 + DOOR_H)
    # погрузочный проём (без двери — открытый бокс) + портал-зона не нужна
    # торцевая стена бокса снаружи
    bay = [
        # стены бокса (север/юг)
        m.box(x1, x1 + 112, -2304, -2280, 0, ZP + 144, CONC, hide=("nz",)),
        m.box(x1, x1 + 112, -2072, -2048, 0, ZP + 144, CONC, hide=("nz",)),
        # крыша бокса
        m.box(x1, x1 + 112, -2304, -2048, ZP + 144, ZP + 160, ROOF_M,
              hide=("nz",)),
        # док-платформа
        m.box(x1 + 16, x1 + 96, -2264, -2088, 0, ZP + 32, CONC,
              hide=("nz",)),
    ]
    m.add_world(*bay)
    # интерьер: стойки касс
    fixtures = []
    for i in range(4):
        cx = -1900 + i * 130
        fixtures.append(m.box(cx, cx + 64, y0 + ext + 40, y0 + ext + 72,
                              ZP, ZP + 40, WOODP))
        fixtures.append(m.box(cx + 8, cx + 56, y0 + ext + 44, y0 + ext + 68,
                              ZP + 40, ZP + 52, METAL))
    # стеллажи у северной стены
    fixtures.append(m.box(x0 + ext + 40, x1 - ext - 40, y1 - ext - 88,
                          y1 - ext - 40, ZP, ZP + 96, WOODP))
    # офис у северо-востока: перегородка с дверью
    ox = -1344
    wall(m, "y", y1 - ext - 256, y1 - ext, ox - INT_WALL / 2,
         ox + INT_WALL / 2, ZP, ZP + FLOOR_H, CONC,
         openings=[(y1 - ext - 128, DOOR_W, ZP + 3, ZP + 3 + DOOR_H)],
         hide_bottom=False, hide_top=True)
    m.add_door("sm_office", (ox + INT_WALL / 2, y1 - ext - 128 + DOOR_W / 2),
               (0, -1), ZP + 3)
    m.add_areaportal("sm_office", ox - INT_WALL / 2, ox + INT_WALL / 2,
                     y1 - ext - 128 - DOOR_W / 2, y1 - ext - 128 + DOOR_W / 2,
                     ZP, ZP + DOOR_H)
    # пол + потолок
    m.add_world(m.box(x0 + ext + 1, x1 - ext - 1, y0 + ext + 1,
                      y1 - ext - 1, ZP + 1, ZP + 3, CONCF, hide=("nz",)))
    m.add_world(m.box(x0 + 1, x1 - 1, y0 + 1, y1 - 1, wall_top, wall_top + 16, ROOF_M,
                      hide=("nz",)))
    details.append(m.box(x0 + ext, x1 - ext, y0 + ext, y1 - ext,
                         wall_top - 8, wall_top, WHITE))
    # вентиляция на крыше
    for vx, vy in ((-2000, 2600), (-1840, 2600), (-1120, 2100)):
        details.append(m.box(vx, vx + 96, vy, vy + 96, wall_top + 16,
                             wall_top + 56, METAL))
        details.append(m.box(vx + 24, vx + 72, vy + 24, vy + 72,
                             wall_top + 56, wall_top + 88, METAL))
    # парапет
    t = 16
    hp = wall_top + 16
    details += [
        m.box(x0, x1, y0, y0 + t, hp, hp + 28, CONC),
        m.box(x0, x1, y1 - t, y1, hp, hp + 28, CONC),
        m.box(x0, x0 + t, y0 + t, y1 - t, hp, hp + 28, CONC),
        m.box(x1 - t, x1, y0 + t, y1 - t, hp, hp + 28, CONC),
    ]
    # ВЫВЕСКА «СУПЕРМАРКЕТ» (512x128 на южном фасаде)
    sx0 = -1600 - 256
    m.add_detail(m.box(sx0, sx0 + 512, y0 - 16, y0, ZP + 24, ZP + 152,
                       METAL,
                       mats={"ny": "fallsrp/sign_supermarket"},
                       scales={"ny": (1.0, 1.0)}),
                 color=(255, 60, 60))
    # торговые лавки с маркизами перед фасадом
    for i, cx in enumerate((-1984, -1744, -1360, -1120)):
        stalls = [
            m.box(cx - 64, cx + 64, 1504, 1552, ZP, ZP + 40, WOODP),
            m.box(cx - 64, cx + 64, 1552, 1560, ZP, ZP + 88, WOODP),
            m.box(cx - 60, cx - 52, 1472, 1504, ZP, ZP + 96, METAL),
            m.box(cx + 52, cx + 60, 1472, 1504, ZP, ZP + 96, METAL),
        ]
        # маркиза (скос к югу)
        stalls.append(_slab(m, cx - 76, cx + 76, 1456, 1568,
                            ZP + 84, ZP + 108, 6, "fallsrp/awning_stripe"))
        m.add_detail(*stalls, color=(255, 120, 80))
        urn(m, cx + 96, 1480, ZP)
    # стеклянная киоска-будка
    kx0, ky0 = -1040, 1216
    kiosk = [
        m.box(kx0, kx0 + 96, ky0, ky0 + 8, ZP, ZP + 96, GLASS),
        m.box(kx0, kx0 + 96, ky0 + 88, ky0 + 96, ZP, ZP + 96, GLASS),
        m.box(kx0, kx0 + 8, ky0 + 8, ky0 + 88, ZP, ZP + 96, GLASS),
        m.box(kx0 + 88, kx0 + 96, ky0 + 8, ky0 + 88, ZP, ZP + 96, GLASS),
        m.box(kx0 - 4, kx0 + 100, ky0 - 4, ky0 + 100, ZP + 96, ZP + 112,
              METAL),
    ]
    for px in (kx0, kx0 + 88):
        for py in (ky0, ky0 + 88):
            kiosk.append(m.box(px - 4, px + 4, py - 4, py + 4, ZP,
                               ZP + 100, METAL))
    m.add_detail(*kiosk, color=(140, 220, 255))
    # мусорный контейнер и ящики у разгрузки
    props.container(m, -952, -832, 2560, 2656, ZP)
    props.crate(m, -1150, 2740, ZP, 48)
    props.crate(m, -1080, 2760, ZP, 40)
    if details:
        m.add_detail(*details, color=(0, 170, 255))
    for lx in (-2050, -1700, -1400, -1080):
        lamp(m, lx, 1400, ZP)
    lamp(m, -2260, 2400, ZP)
    lamp(m, -840, 2400, ZP)
    # деревья вдоль северной улицы
    for tx in (-2240, -1900, -1500, -1100, -840):
        deciduous(m, tx, 3080, ZP, s=0.85)


# =========================================================== МЭРИЯ + СКВЕР
def cityhall(m: Map):
    x0, x1, y0, y1 = -2176, -1280, -96, 576
    floors = 2
    wall_top = ZP + floors * FLOOR_H
    ext = EXT_WALL
    details = []
    # стены: восток (фасад) — с дверью и окнами; остальные обычные
    wall(m, "y", y0, y1, x1 - ext, x1, ZP + 1, wall_top, WHITE,
         openings=[(240, DOOR_W, ZP + 3, ZP + 3 + DOOR_H),
                   (448, WIN_W, ZP + WIN_SILL, ZP + WIN_SILL + WIN_H),
                   (32, WIN_W, ZP + WIN_SILL, ZP + WIN_SILL + WIN_H),
                   (448, WIN_W, ZP + FLOOR_H + WIN_SILL,
                    ZP + FLOOR_H + WIN_SILL + WIN_H),
                   (32, WIN_W, ZP + FLOOR_H + WIN_SILL,
                    ZP + FLOOR_H + WIN_SILL + WIN_H)],
         hide_top=True)
    wall(m, "y", y0, y1, x0, x0 + ext, ZP + 1, wall_top, WHITE,
         openings=[(240, WIN_W, ZP + WIN_SILL, ZP + WIN_SILL + WIN_H),
                   (240, WIN_W, ZP + FLOOR_H + WIN_SILL,
                    ZP + FLOOR_H + WIN_SILL + WIN_H)],
         hide_top=True)
    wall(m, "x", x0 + ext, x1 - ext, y0, y0 + ext, ZP + 1, wall_top, WHITE,
         openings=[(-1664, WIN_W, ZP + WIN_SILL, ZP + WIN_SILL + WIN_H)],
         hide_top=True)
    # северная стена (пересечена окнами; y1=576)
    wall(m, "x", x0 + ext, x1 - ext, y1 - ext, y1, ZP + 1, wall_top, WHITE,
         openings=[(-1728, WIN_W, ZP + WIN_SILL, ZP + WIN_SILL + WIN_H),
                   (-1472, WIN_W, ZP + WIN_SILL, ZP + WIN_SILL + WIN_H)],
         hide_top=True)
    m.add_door("ch_main", (x1, 240 - DOOR_W / 2), (0, 1), ZP, speed=80)
    m.add_areaportal("ch_main", x1 - ext, x1, 240 - DOOR_W / 2,
                     240 + DOOR_W / 2, ZP + 3, ZP + 3 + DOOR_H)
    # окна-заполнения
    for f in (0, 1):
        sill = ZP + f * FLOOR_H + WIN_SILL
        window_fill(m, "y", 448, x1 - ext, x1, sill, sill + WIN_H, details)
        window_fill(m, "y", 32, x1 - ext, x1, sill, sill + WIN_H, details)
        window_fill(m, "y", 240, x0, x0 + ext, sill, sill + WIN_H, details)
        window_fill(m, "x", -1664, y0, y0 + ext, sill, sill + WIN_H, details)
        window_fill(m, "x", -1728, y1 - ext, y1, sill, sill + WIN_H, details)
        window_fill(m, "x", -1472, y1 - ext, y1, sill, sill + WIN_H, details)
    # интерьер
    m.add_world(m.box(x0 + ext + 1, x1 - ext - 1, y0 + ext + 1,
                      y1 - ext - 1, ZP + 1, ZP + 3, WOODF, hide=("nz",)))
    ix0, ix1, iy0, iy1 = x0 + ext, x1 - ext, y0 + ext, y1 - ext
    # перегородка с двумя дверями
    py = 240
    wall(m, "x", ix0, ix1, py - INT_WALL / 2, py + INT_WALL / 2, ZP + 3,
         ZP + FLOOR_H - 5, WHITE,
         openings=[(-1900, DOOR_W, ZP + 3, ZP + 3 + DOOR_H),
                   (-1560, DOOR_W, ZP + 3, ZP + 3 + DOOR_H)],
         hide_bottom=False, hide_top=True)
    for dc in (-1900, -1560):
        dnm = f"ch_r{dc}"
        m.add_door(dnm, (dc + DOOR_W / 2, py - INT_WALL / 2), (-1, 0), ZP + 3)
        m.add_areaportal(dnm, dc - DOOR_W / 2, dc + DOOR_W / 2,
                         py - INT_WALL / 2, py + INT_WALL / 2,
                         ZP, ZP + DOOR_H)
    # лестница и перекрытие
    stair = (ix0 + 24, ix0 + 216, iy0, iy0 + 40)
    _stair(m, stair, ZP + 3, steps=8, rise=FLOOR_H // 8)
    _floor_slab(m, ix0, ix1, iy0, iy1, ZP + FLOOR_H - 5, ZP + FLOOR_H + 3,
                WOODF, hole=stair)
    # потолок и крыша
    m.add_world(m.box(x0 + 1, x1 - 1, y0 + 1, y1 - 1, wall_top, wall_top + 16, STONE,
                      hide=("nz",)))
    details.append(m.box(ix0, ix1, iy0, iy1, wall_top - 8, wall_top, WHITE))
    t, hp = 16, wall_top + 16
    details += [
        m.box(x0, x1, y0, y0 + t, hp, hp + 36, WHITE),
        m.box(x0, x1, y1 - t, y1, hp, hp + 36, WHITE),
        m.box(x0, x0 + t, y0 + t, y1 - t, hp, hp + 36, WHITE),
        m.box(x1 - t, x1, y0 + t, y1 - t, hp, hp + 36, WHITE),
    ]
    # --- ПОРТИК: колонны, антаблемент, фронтон
    col_x = x1 + 24          # центр колонн (выступают на 24+)
    for cy in range(-40, 577, 112):
        details.append(octagon(m, col_x, cy, 14, ZP, ZP + 144, WHITE,
                               phase=math.pi / 8))
        details.append(m.box(col_x - 15, col_x + 15, cy - 15, cy + 15,
                             ZP, ZP + 12, WHITE))
        details.append(m.box(col_x - 18, col_x + 18, cy - 18, cy + 18,
                             ZP + 144, ZP + 160, WHITE))
    details.append(m.box(x1 - 8, col_x + 24, y0 - 32, y1 + 32,
                         ZP + 160, ZP + 192, WHITE))      # антаблемент
    apex_x = ((x1 - 8) + (col_x + 24)) / 2
    details.append(tri_prism(m, [(x1 - 8, ZP + 192), (col_x + 24, ZP + 192),
                                 (apex_x, ZP + 244)],
                             y0 - 32, y1 + 32, mat=WHITE))  # фронтон
    # ступени к площади
    details += [
        m.box(x1, x1 + 32, 176, 304, 0, 32, SLABM, hide=("nz",)),
        m.box(x1 + 32, x1 + 64, 176, 304, 0, 24, SLABM, hide=("nz",)),
        m.box(x1 + 64, x1 + 96, 176, 304, 0, 16, SLABM,
              hide=("nz", "pz")),
    ]
    if details:
        m.add_detail(*details, color=(0, 170, 255))
    for f in (0, 1):
        m.light(-1728, 240, ZP + f * FLOOR_H + 88, intensity=180)
    # ---- СКВЕР
    fx, fy = -1024, 32
    # чаша фонтана (8 секторов)
    for i in range(8):
        a0 = i * math.pi / 4
        a1 = a0 + math.pi / 4
        m.add_detail(ring_sector(m, fx, fy, 96, 80, ZP, ZP + 32,
                                 a0, a1, TILE),
                     color=(120, 200, 255))
    # вода (world)
    m.add_world(octagon(m, fx, fy, 78, ZP + 1, ZP + 24,
                        "fallsrp/water_expensive", hide=("nz",)))
    # центральная колонна
    m.add_detail(
        octagon(m, fx, fy, 16, ZP, ZP + 80, TILE),
        octagon(m, fx, fy, 34, ZP + 80, ZP + 92, TILE),
        octagon(m, fx, fy, 8, ZP + 92, ZP + 120, TILE),
        color=(120, 200, 255))
    # скамейки и фонари
    bench(m, fx - 176, fy, ZP, rot="y")
    bench(m, fx + 176, fy, ZP, rot="y")
    bench(m, fx, fy - 176, ZP, rot="x")
    bench(m, fx, fy + 176, ZP, rot="x")
    for lx, ly in ((-1216, -400), (-1216, 464), (-848, -400), (-848, 464),
                   (-1024, -560), (-1024, 624)):
        lamp(m, lx, ly, ZP)
    # деревья сквера
    for tx, ty in ((-1216, -176), (-1216, 240), (-848, -176), (-848, 240),
                   (-1152, 608), (-900, -576)):
        deciduous(m, tx, ty, ZP, s=0.9)
    urn(m, -1120, -480, ZP)
    urn(m, -928, 544, ZP)
    # беседка в юго-востоке сквера
    gx0, gy0 = -900, -560
    gazebo = []
    for px in (gx0, gx0 + 96):
        for py in (gy0, gy0 + 96):
            gazebo.append(m.box(px - 6, px + 6, py - 6, py + 6, ZP,
                                ZP + 104, WOODP))
    gazebo.append(m.box(gx0 - 14, gx0 + 110, gy0 - 14, gy0 + 110,
                        ZP + 104, ZP + 118, ROOF_S))
    gazebo.append(m.box(gx0 + 12, gx0 + 84, gy0 + 40, gy0 + 56, ZP + 14,
                        ZP + 18, WOODP))
    m.add_detail(*gazebo, color=(220, 180, 120))


# =========================================================== ПОЛИЦИЯ
def police(m: Map):
    x0, x1, y0, y1 = -2176, -1536, -2816, -1792
    floors = 2
    wall_top = ZP + floors * FLOOR_H
    ext = EXT_WALL
    details = []
    # северный фасад (выходит к улице): дверь + окна
    wall(m, "x", x0 + ext, x1 - ext, y1 - ext, y1, ZP + 1, wall_top, CONC,
         openings=[(-1792, DOOR_W, ZP + 3, ZP + 3 + DOOR_H),
                   (-2048, WIN_W, ZP + WIN_SILL, ZP + WIN_SILL + WIN_H),
                   (-1664, WIN_W, ZP + WIN_SILL, ZP + WIN_SILL + WIN_H),
                   (-2048, WIN_W, ZP + FLOOR_H + WIN_SILL,
                    ZP + FLOOR_H + WIN_SILL + WIN_H),
                   (-1664, WIN_W, ZP + FLOOR_H + WIN_SILL,
                    ZP + FLOOR_H + WIN_SILL + WIN_H)],
         hide_top=True)
    wall(m, "x", x0 + ext, x1 - ext, y0, y0 + ext, ZP + 1, wall_top, CONC,
         openings=[(-1920, WIN_W, ZP + WIN_SILL, ZP + WIN_SILL + WIN_H)],
         hide_top=True)
    wall(m, "y", y0, y1, x0, x0 + ext, ZP + 1, wall_top, CONC,
         openings=[(-2500, WIN_W, ZP + WIN_SILL, ZP + WIN_SILL + WIN_H),
                   (-2100, WIN_W, ZP + WIN_SILL, ZP + WIN_SILL + WIN_H)],
         hide_top=True)
    # восточная стена: окно + дверь во двор
    wall(m, "y", y0, y1, x1 - ext, x1, ZP + 1, wall_top, CONC,
         openings=[(-2568, DOOR_W, ZP + 3, ZP + 3 + DOOR_H),
                   (-2200, WIN_W, ZP + WIN_SILL, ZP + WIN_SILL + WIN_H),
                   (-1950, WIN_W, ZP + WIN_SILL, ZP + WIN_SILL + WIN_H)],
         hide_top=True)
    m.add_door("po_n", (-1792 - DOOR_W / 2, y1), (-1, 0), ZP + 3)
    m.add_areaportal("po_n", -1792 - DOOR_W / 2, -1792 + DOOR_W / 2,
                     y1 - ext, y1, ZP + 3, ZP + 3 + DOOR_H)
    m.add_door("po_e", (x1, -2568 - DOOR_W / 2), (0, 1), ZP + 3)
    m.add_areaportal("po_e", x1 - ext, x1, -2568 - DOOR_W / 2,
                     -2568 + DOOR_W / 2, ZP + 3, ZP + 3 + DOOR_H)
    # окна-заполнения
    for f in (0, 1):
        sill = ZP + f * FLOOR_H + WIN_SILL
        for c in (-2048, -1664):
            window_fill(m, "x", c, y1 - ext, y1, sill, sill + WIN_H, details)
        window_fill(m, "x", -1920, y0, y0 + ext, sill, sill + WIN_H, details)
        window_fill(m, "y", -2500, x0, x0 + ext, sill, sill + WIN_H, details)
        window_fill(m, "y", -2100, x0, x0 + ext, sill, sill + WIN_H, details)
    for c in (-2200, -1950):
        window_fill(m, "y", c, x1 - ext, x1, ZP + WIN_SILL,
                    ZP + WIN_SILL + WIN_H, details)
    # интерьер
    ix0, ix1, iy0, iy1 = x0 + ext, x1 - ext, y0 + ext, y1 - ext
    m.add_world(m.box(ix0 + 1, ix1 - 1, iy0 + 1, iy1 - 1, ZP + 1, ZP + 3,
                      CONCF, hide=("nz",)))
    # дежурная часть: перегородка с дверью
    py = -2360
    wall(m, "x", ix0, ix1, py - INT_WALL / 2, py + INT_WALL / 2, ZP,
         ZP + FLOOR_H, CONC,
         openings=[(-1900, DOOR_W, ZP + 3, ZP + 3 + DOOR_H)],
         hide_bottom=False, hide_top=True)
    m.add_door("po_duty", (-1900 + DOOR_W / 2, py - INT_WALL / 2), (-1, 0), ZP + 3)
    m.add_areaportal("po_duty", -1900 - DOOR_W / 2, -1900 + DOOR_W / 2,
                     py - INT_WALL / 2, py + INT_WALL / 2,
                     ZP, ZP + DOOR_H)
    # КПЗ: 3 бокса с решётками в южной части
    cell_y1 = iy0 + 160
    cells_x = [ix0 + 40 + i * 152 for i in range(4)]
    # перегородки ячеек (4 шт., включая восточную стенку последней)
    for a in cells_x:
        m.add_detail(m.box(a - 6, a + 6, iy0, cell_y1, ZP + 1, ZP + 145, CONC),
                     color=(150, 150, 150))
    for i in range(3):
        a, b = cells_x[i], cells_x[i + 1]
        # решётчатая стенка ячейки (фронт)
        bars = []
        bx = a + 12
        while bx < b - 10:
            bars.append(m.box(bx, bx + 4, cell_y1 - 6, cell_y1, ZP + 1,
                              ZP + 141, METAL))
            bx += 16
        bars.append(m.box(a + 6, b - 6, cell_y1 - 6, cell_y1, ZP + 137,
                          ZP + 145, METAL))
        bars.append(m.box(a + 6, b - 6, cell_y1 - 6, cell_y1, ZP + 1, ZP + 9,
                          METAL))
        m.add_detail(*bars, color=(200, 200, 60))
    m.light(-1900, -2600, ZP + 96, rgb=(230, 240, 255), intensity=140)
    # лестница и второй этаж
    stair = (ix1 - 216, ix1 - 24, iy1 - 48, iy1)
    _stair(m, stair, ZP + 3, steps=8, rise=FLOOR_H // 8)
    _floor_slab(m, ix0, ix1, iy0, iy1, ZP + FLOOR_H - 5, ZP + FLOOR_H + 3,
                CONCF, hole=stair)
    # крыша + парапет + антенна
    m.add_world(m.box(x0 + 1, x1 - 1, y0 + 1, y1 - 1, wall_top, wall_top + 16, ROOF_M,
                      hide=("nz",)))
    details.append(m.box(ix0, ix1, iy0, iy1, wall_top - 8, wall_top, WHITE))
    t, hp = 16, wall_top + 16
    details += [
        m.box(x0, x1, y0, y0 + t, hp, hp + 32, CONC),
        m.box(x0, x1, y1 - t, y1, hp, hp + 32, CONC),
        m.box(x0, x0 + t, y0 + t, y1 - t, hp, hp + 32, CONC),
        m.box(x1 - t, x1, y0 + t, y1 - t, hp, hp + 32, CONC),
    ]
    ax, ay = x0 + 96, y0 + 96
    details += [
        m.box(ax - 6, ax + 6, ay - 6, ay + 6, hp, hp + 140, METAL),
        m.box(ax - 40, ax + 40, ay - 4, ay + 4, hp + 100, hp + 106, METAL),
        m.box(ax - 4, ax + 4, ay - 40, ay + 40, hp + 64, hp + 70, METAL),
    ]
    # ВЫВЕСКА «ПОЛИЦИЯ» на северном фасаде (512x128)
    sx0 = -1792 - 256
    details.append(m.box(sx0, sx0 + 512, y1, y1 + 16, ZP + 96, ZP + 224,
                         METAL,
                         mats={"py": "fallsrp/sign_police"},
                         scales={"py": (1.0, 1.0)}))
    # во двор: контейнер, стеллажи, ворота
    props.container(m, -1470, -1278, -2740, -2644, ZP)
    props.crate(m, -1180, -2700, ZP, 44)
    props.crate(m, -1120, -2660, ZP, 36)
    if details:
        m.add_detail(*details, color=(0, 170, 255))
    # ограждение двора (сетка), ворота на юге
    props.fence_run(m, -1536, -1984, -960, -1984, h=160, z=ZP)
    props.fence_run(m, -960, -1984, -960, -2816, h=160, z=ZP)
    props.fence_run(m, -1536, -2816, -960, -2816, h=160, z=ZP,
                   gaps=((-1250, -1100),))
    # фонари у участка
    lamp(m, -2260, -1600, ZP)
    lamp(m, -1620, -3040, ZP)
    lamp(m, -900, -2400, ZP)
    for f in (0, 1):
        m.light(-1850, -2300, ZP + f * FLOOR_H + 88, intensity=170)
        m.light(-2050, -1950, ZP + f * FLOOR_H + 88, intensity=170)


# =========================================================== ОСОБНЯК
def mansion(m: Map):
    building(m, -3936, -3200, -2432, -1792, floors=2, wall_mat=CREAM,
             roof="gable", roof_mat=ROOF_S, doors=[("s", -3568, DOOR_W)],
             chimneys=1, label="mn")
    # дорожка к дороге
    m.add_world(m.box(-3600, -3536, -1792, -1024, ZP + 1, ZP + 3, TILE,
                      hide=("nz",)))
    # огороженная лужайка: частокол по периметру плиты с калиткой
    props.wood_fence(m, -4240, -3056, -2800, -3056, h=96, z=ZP,
                     gaps=((-3584, -3456),))
    props.wood_fence(m, -4240, -1072, -2800, -1072, h=96, z=ZP)
    props.wood_fence(m, -4240, -3056, -4240, -1072, h=96, z=ZP)
    props.wood_fence(m, -2800, -3056, -2800, -1072, h=96, z=ZP)
    # лужайка: газон уже — плиты grass; деревья и цветы-ящики
    for tx, ty in ((-4120, -2900), (-4120, -1250), (-2950, -2900),
                   (-2950, -1250), (-3800, -1400)):
        deciduous(m, tx, ty, ZP, s=0.95)
    for bx in (-3700, -3450):
        m.add_detail(m.box(bx, bx + 80, -1140, -1100, ZP + 3, ZP + 27, WOODP),
                     color=(200, 160, 90))
    lamp(m, -3600, -1600, ZP)
    lamp(m, -4000, -2600, ZP)
    urn(m, -3536, -1300, ZP)
