#!/usr/bin/env python3
"""Готовые объекты: деревья, фонари, скамейки, урны, заборы, контейнеры и т.п."""
from __future__ import annotations

import math

from geo import Map
from layout import FADE_SMALL, FADE_TREES, ZP

PINE_MAT = "fallsrp/foliage_pine"
LEAF_MAT = "fallsrp/foliage_leaf"
TRUNK_MAT = "fallsrp/wood_plank_dark"
METAL_MAT = "fallsrp/metal_grey"


# ------------------------------------------------------------------ деревья
def pine(m: Map, x, y, z=0, s=1.0, fade=FADE_TREES):
    """Сосна: ствол + крестовые плоскости кроны (3 яруса)."""
    solids = []
    tw = 18 * s
    th = 150 * s
    solids.append(m.box(x - tw / 2, x + tw / 2, y - tw / 2, y + tw / 2,
                        z, z + th, TRUNK_MAT, hide=("nz",)))
    jit = ((int(abs(x) * 13 + abs(y) * 7)) % 7) - 3
    jx = ((int(abs(x) * 7 + abs(y) * 3)) % 7) - 3
    jy = ((int(abs(x) * 5 + abs(y) * 11)) % 13) - 6 + 0.5
    tiers = [
        (110 * s, 300 * s, 210 * s),
        (240 * s, 430 * s, 150 * s),
        (360 * s, 530 * s, 92 * s),
    ]
    for z0, z1, w in tiers:
        z0, z1 = z0 + jit, z1 + jit
        half = w / 2
        t = 4 * s
        cx, cy = x + jx, y + jy
        solids.append(m.box(cx - half, cx + half, cy - t, cy + t,
                            z + 1 + z0, z + 1 + z1, PINE_MAT))
        solids.append(m.box(cx - t, cx + t, cy - half, cy + half,
                            z + 1 + z0, z + 1 + z1, PINE_MAT))
    m.add_lod(*solids, fade_min=fade[0], fade_max=fade[1])


def deciduous(m: Map, x, y, z=0, s=1.0, fade=FADE_TREES):
    """Лиственное дерево: ствол + два яруса крест-накрест."""
    solids = []
    tw = 20 * s
    th = 170 * s
    solids.append(m.box(x - tw / 2, x + tw / 2, y - tw / 2, y + tw / 2,
                        z, z + th, TRUNK_MAT, hide=("nz",)))
    jit = ((int(abs(x) * 13 + abs(y) * 7)) % 7) - 3
    jx = ((int(abs(x) * 7 + abs(y) * 3)) % 7) - 3
    jy = ((int(abs(x) * 5 + abs(y) * 11)) % 13) - 6 + 0.5
    tiers = [
        (130 * s, 400 * s, 260 * s),
        (300 * s, 520 * s, 170 * s),
    ]
    for z0, z1, w in tiers:
        z0, z1 = z0 + jit, z1 + jit
        half = w / 2
        t = 4 * s
        cx, cy = x + jx, y + jy
        solids.append(m.box(cx - half, cx + half, cy - t, cy + t,
                            z + 1 + z0, z + 1 + z1, LEAF_MAT))
        solids.append(m.box(cx - t, cx + t, cy - half, cy + half,
                            z + 1 + z0, z + 1 + z1, LEAF_MAT))
    m.add_lod(*solids, fade_min=fade[0], fade_max=fade[1])


# ------------------------------------------------------------------ улица
def lamp(m: Map, x, y, z=0, h=300):
    """Фонарь: столб + плафон + источник света. Fade по ТЗ 1500/2500."""
    solids = [
        m.box(x - 5, x + 5, y - 5, y + 5, z, z + h, METAL_MAT),
        m.box(x - 14, x + 14, y - 9, y + 9, z + h, z + h + 14, METAL_MAT),
        m.box(x - 6, x + 6, y - 6, y + 6, z - 8, z + 6, METAL_MAT),
    ]
    m.add_lod(*solids, fade_min=FADE_SMALL[0], fade_max=FADE_SMALL[1])
    m.light(x, y, z + h + 6, rgb=(255, 216, 158), intensity=140)


def bench(m: Map, x, y, z=0, rot="x"):
    z = z + 1
    """Скамейка (осевая: rot 'x' — вдоль X)."""
    if rot == "x":
        solids = [
            m.box(x - 30, x + 30, y - 7, y + 7, z + 14, z + 18,
                  "fallsrp/wood_plank"),
            m.box(x - 30, x + 30, y + 5, y + 8, z + 18, z + 42,
                  "fallsrp/wood_plank"),
            m.box(x - 26, x - 20, y - 7, y + 7, z, z + 14, METAL_MAT),
            m.box(x + 20, x + 26, y - 7, y + 7, z, z + 14, METAL_MAT),
        ]
    else:
        solids = [
            m.box(x - 7, x + 7, y - 30, y + 30, z + 14, z + 18,
                  "fallsrp/wood_plank"),
            m.box(x - 8, x - 5, y - 30, y + 30, z + 18, z + 42,
                  "fallsrp/wood_plank"),
            m.box(x - 7, x + 7, y - 26, y - 20, z, z + 14, METAL_MAT),
            m.box(x - 7, x + 7, y + 20, y + 26, z, z + 14, METAL_MAT),
        ]
    m.add_lod(*solids, fade_min=FADE_SMALL[0], fade_max=FADE_SMALL[1])


def urn(m: Map, x, y, z=0):
    z = z + 1
    solids = [
        m.box(x - 11, x + 11, y - 11, y + 11, z, z + 34, METAL_MAT),
        m.box(x - 14, x + 14, y - 14, y + 14, z + 34, z + 40, METAL_MAT),
    ]
    m.add_lod(*solids, fade_min=FADE_SMALL[0], fade_max=FADE_SMALL[1])


# ------------------------------------------------------------------ заборы
_POSTS = set()


def fence_run(m: Map, x0, y0, x1, y1, mat="fallsrp/fence_chain",
              h=160, z=0, post_every=192, gaps=()):
    """Забор по отрезку (ось-параллельный). gaps — список (a,b) проёмы."""
    horiz = abs(x1 - x0) >= abs(y1 - y0)
    length = (x1 - x0) if horiz else (y1 - y0)
    sign = 1 if length >= 0 else -1
    lo, hi = (x0, x1) if horiz else (y0, y1)
    solids = []

    def add(a, b):
        if b - a < 4:
            return
        # панели не доходят до концов ряда — углы без пересечений
        a = max(a, lo + 8)
        b = min(b, hi - 8)
        if b - a < 4:
            return
        if horiz:
            solids.append(m.box(a, b, min(y0, y1) - 2, max(y0, y1) + 2,
                                z + 1, z + 1 + h, mat))
        else:
            solids.append(m.box(min(x0, x1) - 2, max(x0, x1) + 2, a, b,
                                z + 1, z + 1 + h, mat))

    # панели между проёмами
    cursor = lo
    for ga, gb in sorted(gaps):
        add(cursor, min(ga, gb))
        cursor = max(ga, gb)
    add(cursor, hi)

    # столбы (повторные позиции от соседних рядов не дублируем)
    n = int(abs(length) // post_every) + 1
    cross = round((y0 + y1) / 2, 1) if horiz else round((x0 + x1) / 2, 1)
    for i in range(n + 1):
        p = lo + sign * min(abs(length), i * post_every)
        gaps_hit = any(min(ga, gb) <= p <= max(ga, gb)
                       for ga, gb in gaps)
        if gaps_hit:
            continue
        key = (horiz, round(p, 1), cross)
        if key in _POSTS:
            continue
        _POSTS.add(key)
        pz = z + 2 + (0 if horiz else 1)   # столбы не в одной плоскости
        if horiz:
            solids.append(m.box(p - 6, p + 6, min(y0, y1) - 6,
                                max(y0, y1) + 6, pz, pz + h + 10, METAL_MAT))
        else:
            solids.append(m.box(min(x0, x1) - 6, max(x0, x1) + 6,
                                p - 6, p + 6, pz, pz + h + 10, METAL_MAT))
    if solids:
        m.add_detail(*solids, color=(120, 220, 120))


def wood_fence(m: Map, x0, y0, x1, y1, h=96, z=0, gaps=()):
    """Деревянный частокол: доски + лаги."""
    fence_run(m, x0, y0, x1, y1, mat="fallsrp/fence_wood", h=h, z=z,
              post_every=160, gaps=gaps)


# ------------------------------------------------------------------ мелочь
def container(m: Map, x0, x1, y0, y1, z0, h=96):
    z0 = z0 + 1
    solids = [m.box(x0, x1, y0, y1, z0, z0 + h, "fallsrp/metal_blue")]
    m.add_detail(*solids, color=(40, 90, 200))


def crate(m: Map, x, y, z=0, size=40):
    z = z + 1
    m.add_detail(m.box(x - size / 2, x + size / 2, y - size / 2,
                       y + size / 2, z, z + size, "fallsrp/wood_plank_dark"),
                 color=(200, 160, 80))


def lamp_post_row(m: Map, xs, y, z=0):
    for x in xs:
        lamp(m, x, y, z)


def crosswalk(m: Map, cx, cy, along="x", n=5, z=0):
    z = z + 1
    """Пешеходный переход: полосы маркизов."""
    solids = []
    for i in range(n):
        off = (i - (n - 1) / 2) * 48
        if along == "x":
            solids.append(m.box(cx - 64, cx + 64,
                                cy + off - 12, cy + off + 12,
                                z, z + 1, "fallsrp/mark_white"))
        else:
            solids.append(m.box(cx + off - 12, cx + off + 12,
                                cy - 64, cy + 64,
                                z, z + 1, "fallsrp/mark_white"))
    m.add_detail(*solids, color=(255, 255, 255))
