#!/usr/bin/env python3
"""Генератор карты rp_zarechye_v1: VMF + собственные материалы вывесок + данные для тестов.

Единицы Hammer: игрок 72x32, ступень <= 18, дверь 48x110.
+X - восток (посёлок), -X - запад (город), +Y - север.
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vmflib import VMF, Disp, box, hexa, fmt, write_vtf, NODRAW  # noqa: E402
import textures  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CI = os.path.join(ROOT, 'ci_out', 'gmod')
MAPNAME = 'rp_zarechye_v1'
CUSTOM = 'rp_zarechye'
rng = random.Random(20261223)

# ---------------------------------------------------------------- материалы
M = dict(
    paving='concrete/concretefloor023a', sidewalk='concrete/concretefloor011a',
    cobble='cs_italy/cobble06', plaza='cs_italy/cobble04', lawn='nature/grassfloor002a',
    soil='nature/dirtfloor012a', terrain='nature/blendgrassdirt01', curb='concrete/concretetrim001a',
    quay='stone/stonewall006a', bed='nature/gravelfloor002a', water='nature/water_canals_water2',
    conc='concrete/concretewall001a', conc_dark='concrete/concretefloor014a',
    white='rp_zarechye/panel_white', orange='rp_zarechye/panel_orange', blue='concrete/concretewall076a',
    police='concrete/concretewall041b', cream='cs_italy/plasterwall02', yellow='cs_italy/marketwall02',
    column='concrete/concretewall015a', base='concrete/concretewall001a', trim='wood/woodwall047f',
    int_wall='rp_zarechye/int_white', int_wall2='rp_zarechye/int_warm', int_floor='rp_zarechye/parquet',
    int_floor2='rp_zarechye/parquet_dark', ceil='rp_zarechye/ceiling', tile='rp_zarechye/floor_tile',
    stair='concrete/concretefloor011a', stone_floor='rp_zarechye/hall_tile',
    roof_red='cs_italy/tileroof01', roof_grey='metal/metalroof002a', roof_dark='building_template/roof_template001a',
    roof_brown='de_tides/tides_roof_1', roof_flat='concrete/concretefloor014a',
    brick='brick/brickwall052c', brick_red='brick/brickwall031a', chimney='brick/brickwall001a',
    glass='rp_zarechye/glass', frame='wood/woodwall047f', frame_dark='metal/metalroof002a',
    metal='metal/metalroof002a', fence='wood/woodwall037a', fence_white='wood/woodwall047f',
    hedge='cs_italy/ivy05', wood='wood/woodfloor001a',
    sky='tools/toolsskybox', clip='tools/toolsplayerclip',
)
HOUSE_WALLS = ['rp_zarechye/siding_' + c for c in ('red', 'slate', 'beige', 'white', 'ochre', 'blue', 'green', 'brown')]
HOUSE_ROOFS = ['roof_grey', 'roof_red', 'roof_brown', 'roof_grey', 'roof_brown', 'roof_red', 'roof_dark', 'roof_grey']

v = VMF()
props = []          # для манифеста
doors = []
targets = []        # точки, до которых обязан дойти игрок (проверяется в игре)
MODELS = json.load(open(os.path.join(CI, 'models.json')))


def check_model(m):
    assert m in MODELS, 'нет модели в серверных VPK: ' + m


def prop(model, x, y, z, yaw=0, solid=True, scale_note=None, fade=0, pitch=0):
    m = 'models/' + model + '.mdl'
    check_model(m)
    assert MODELS[m]['staticprop'], 'не static prop: ' + m
    zmin = MODELS[m]['min'][2]
    kv = dict(model=m, angles='%s %s 0' % (fmt(pitch), fmt(yaw % 360)), solid=6 if solid else 0, skin=0,
              fademindist=int(fade * 0.8) if fade else -1, fademaxdist=fade, fadescale=1,
              disableshadows=0, disablevertexlighting=0)
    cls = 'prop_static'
    if any(n in m for n in ('cs_office/chair_office', 'cs_office/file_cabinet1', 'trashbin01a')):
        # у этих моделей есть prop_data: VBSP удаляет их из prop_static
        cls = 'prop_dynamic_override'
    v.ent(cls, (x, y, z - zmin if zmin > -100 else z), **kv)
    props.append(m)


def light(x, y, z, bright=200, col=(255, 232, 204), d50=140, d0=520):
    v.ent('light', (x, y, z), _light='%d %d %d %d' % (col + (bright,)), _lightHDR='-1 -1 -1 1',
          _lightscaleHDR=1, _fifty_percent_distance=d50, _zero_percent_distance=d0, style=0)


def lamp(x, y, z=0, yaw=0):
    """Парковый фонарь (de_inferno) + свет под плафоном."""
    prop('props/de_inferno/light_streetlight', x, y, z, yaw)
    light(x, y, z + 182, 90, (255, 214, 160), 160, 640)


def target(name, x, y, z):
    targets.append(dict(name=name, pos=[x, y, z]))


def D(*a):
    return v.d(box(*a))


def W(*a):
    return v.w(box(*a))


# ---------------------------------------------------------------- стены с проёмами
def wall(axis, c0, c1, a0, a1, z0, z1, mat_lo, mat_hi, openings=(), world=False, reveal=None):
    """axis='x': стена тянется вдоль X от a0 до a1, толщина по Y [c0,c1].
    mat_lo - материал грани со стороны меньших координат, mat_hi - больших.
    openings: (b0, b1, zb, zt) вдоль оси стены."""
    cuts = sorted({a0, a1} | {max(a0, min(a1, o[i])) for o in openings for i in (0, 1)})
    add = W if world else D
    reveal = reveal or mat_lo
    lo, hi = ('-y', '+y') if axis == 'x' else ('-x', '+x')
    for s0, s1 in zip(cuts, cuts[1:]):
        mid = (s0 + s1) / 2
        holes = sorted((o[2], o[3]) for o in openings if o[0] <= mid <= o[1])
        z = z0
        spans = []
        for hb, ht in holes:
            if hb > z:
                spans.append((z, min(hb, z1)))
            z = max(z, ht)
        if z < z1:
            spans.append((z, z1))
        for b, t in spans:
            mats = {lo: mat_lo, hi: mat_hi, '*': reveal}
            if axis == 'x':
                add(s0, c0, b, s1, c1, t, mats)
            else:
                add(c0, s0, b, c1, s1, t, mats)


def abox(axis, a0, c0, z0, a1, c1, z1, mat):
    if axis == 'x':
        return D(a0, c0, z0, a1, c1, z1, mat)
    return D(c0, a0, z0, c1, a1, z1, mat)


def window(axis, c0, c1, b0, b1, zb, zt, out, frame=None, sill=True):
    """Стекло + переплёт в проёме стены. out=+1/-1: направление наружу по поперечной оси."""
    frame = frame or M['frame']
    cm = (c0 + c1) / 2
    glass = box(b0, cm - 1, zb, b1, cm + 1, zt, M['glass']) if axis == 'x' else \
        box(cm - 1, b0, zb, cm + 1, b1, zt, M['glass'])
    for f in glass.faces:
        ax = 1 if axis == 'x' else 0
        if abs(f.n[ax]) < 0.9:
            f.mat = NODRAW
    e = v.ent('func_brush', Solidity=0, disableshadows=1, renderamt=200, rendermode=0, targetname='')
    e.brushes.append(glass)
    face_out = c1 if out > 0 else c0
    t0, t1 = sorted((face_out - out * 2, face_out + out * 2))
    fw = 4
    abox(axis, b0, t0, zb, b0 + fw, t1, zt, frame)
    abox(axis, b1 - fw, t0, zb, b1, t1, zt, frame)
    abox(axis, b0 + fw, t0, zt - fw, b1 - fw, t1, zt, frame)
    abox(axis, b0 + fw, t0, zb, b1 - fw, t1, zb + fw, frame)
    mid = (b0 + b1) / 2
    abox(axis, mid - 2, cm - 3, zb + fw, mid + 2, cm + 3, zt - fw, frame)
    if sill:
        s0, s1 = sorted((face_out, face_out + out * 8))
        abox(axis, b0 - 6, s0, zb - 6, b1 + 6, s1, zb, M['curb'])
    # невидимая преграда, чтобы нельзя было пройти через стекло
    abox(axis, b0, cm - 2, zb, b1, cm + 2, zt, M['clip'])


def door(name, axis, c0, c1, b0, zf, hinge_left=True, skin=0, label=None, kind='apartment'):
    """prop_door_rotating в проёме 48x110. Модель door01_left: петля в origin, полотно по +Y."""
    cm = (c0 + c1) / 2
    if axis == 'x':
        org = (b0 + 0.5, cm, zf + 54.5) if hinge_left else (b0 + 47.5, cm, zf + 54.5)
        yaw = 270 if hinge_left else 90
    else:
        org = (cm, b0 + 0.5, zf + 54.5) if hinge_left else (cm, b0 + 47.5, zf + 54.5)
        yaw = 0 if hinge_left else 180
    check_model('models/props_c17/door01_left.mdl')
    v.ent('prop_door_rotating', org, model='models/props_c17/door01_left.mdl', angles='0 %d 0' % yaw,
          targetname=name, skin=skin, distance=90, speed=110, hardware=1, spawnflags=8192,
          spawnpos=0, returndelay=-1, axis='%s %s %s, %s %s %s' % (org + (org[0], org[1], org[2] + 1)),
          opendir=0, forceclosed=0, health=0, disableshadows=1)
    doors.append(dict(name=name, kind=kind, pos=list(org), label=label or name))


# ---------------------------------------------------------------- вывески
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
if not os.path.exists(FONT):
    FONT = os.path.join(ROOT, 'tools', 'DejaVuSans-Bold.ttf')
_signs = {}


def sign_material(key, text, w, h, bg, fg):
    if key not in _signs:
        _signs[key] = (text, w, h, bg, fg)
    return CUSTOM + '/' + key


def sign(key, text, face, x, y, z, width, height, bg=(30, 60, 120), fg=(240, 240, 240), thick=4):
    """face: направление, куда смотрит вывеска ('+x','-x','+y','-y'); (x,y,z) - центр на стене."""
    tw = 512 if width >= 96 else 128
    th = max(32, min(tw, 2 ** int(round(math.log2(tw * height / width)))))
    mat = sign_material(key, text, tw, th, bg, fg)
    hw = width / 2
    hh = height / 2
    if face[1] == 'x':
        s = 1 if face[0] == '+' else -1
        b = box(x, y - hw, z - hh, x + s * thick, y + hw, z + hh, {face: mat, '*': M['frame_dark']})
        u = (0, s, 0)
    else:
        s = 1 if face[0] == '+' else -1
        b = box(x - hw, y, z - hh, x + hw, y + s * thick, z + hh, {face: mat, '*': M['frame_dark']})
        u = (-s, 0, 0)
    for f in b.faces:
        if f.mat == mat:
            f.u, f.v = u, (0, 0, -1)
            f.fit(tw, th)
    v.d(b)


def bake_signs(out):
    d = os.path.join(out, 'materials', CUSTOM)
    os.makedirs(d, exist_ok=True)
    for key, (text, w, h, bg, fg) in _signs.items():
        im = Image.new('RGB', (w, h), bg)
        dr = ImageDraw.Draw(im)
        dr.rectangle([3, 3, w - 4, h - 4], outline=fg, width=max(2, h // 32))
        size = h
        while size > 6:
            f = ImageFont.truetype(FONT, size)
            bb = dr.multiline_textbbox((0, 0), text, font=f, align='center')
            if bb[2] - bb[0] <= w * 0.86 and bb[3] - bb[1] <= h * 0.72:
                break
            size -= 2
        dr.multiline_text(((w - (bb[2] - bb[0])) / 2 - bb[0], (h - (bb[3] - bb[1])) / 2 - bb[1]),
                          text, font=f, fill=fg, align='center')
        write_vtf(os.path.join(d, key + '.vtf'), np.asarray(im))
        open(os.path.join(d, key + '.vmt'), 'w').write(
            '"LightmappedGeneric"\n{\n\t"$basetexture" "%s/%s"\n\t"$surfaceprop" "metal"\n}\n' % (CUSTOM, key))


# ================================================================ МИР
XMIN, XMAX, YMIN, YMAX, ZSKY = -3712, 3712, -2304, 2304, 1792
RIVER_W, RIVER_E = -384, 384
CITY_E = RIVER_W
VIL_W = 512
WATER_Z = -48
BED_Z = -224

# небо
for b in [(XMIN - 64, YMIN - 64, -288, XMIN, YMAX + 64, ZSKY), (XMAX, YMIN - 64, -288, XMAX + 64, YMAX + 64, ZSKY),
          (XMIN, YMIN - 64, -288, XMAX, YMIN, ZSKY), (XMIN, YMAX, -288, XMAX, YMAX + 64, ZSKY),
          (XMIN - 64, YMIN - 64, ZSKY, XMAX + 64, YMAX + 64, ZSKY + 64),
          (XMIN - 64, YMIN - 64, -352, XMAX + 64, YMAX + 64, -288)]:
    W(*b, M['sky'])

# ---------------------------------------------------------------- земля города (растр материалов)
CELL = 32
gx0, gx1, gy0, gy1 = XMIN, CITY_E, YMIN, YMAX
NX, NY = (gx1 - gx0) // CELL, (gy1 - gy0) // CELL
grid = [['lawn'] * NX for _ in range(NY)]


def paint(x0, y0, x1, y1, m):
    for j in range(max(0, (y0 - gy0) // CELL), min(NY, (y1 - gy0 + CELL - 1) // CELL)):
        for i in range(max(0, (x0 - gx0) // CELL), min(NX, (x1 - gx0 + CELL - 1) // CELL)):
            grid[j][i] = m


# пешеходные улицы (вместо автодорог)
paint(-3456, -2112, -3328, 2112, 'sidewalk')       # западная аллея
paint(-800, -2112, -640, 2112, 'sidewalk')         # набережная
paint(-3456, 1984, -640, 2112, 'sidewalk')         # северная
paint(-3456, -2240, -640, -2112, 'sidewalk')       # южная
paint(-3328, 672, -800, 832, 'cobble')             # ул. перед сквером
paint(-3328, -768, -800, -608, 'cobble')           # ул. Южная
paint(-800, -96, -384, 96, 'cobble')               # подход к мосту
# площадь
paint(-2336, -608, -800, 672, 'plaza')
paint(-2624, -64, -2336, 320, 'plaza')             # перед мэрией
# дом и двор
paint(-2880, 1184, -1216, 1920, 'paving')
paint(-2112, 832, -1984, 1184, 'sidewalk')         # дорожка сквера к подъезду
paint(-3328, 992, -800, 1088, 'sidewalk')
paint(-2720, 1088, -2624, 1184, 'sidewalk')
# полиция
paint(-3328, -1664, -2496, -1024, 'paving')
paint(-2496, -1408, -800, -1280, 'sidewalk')
paint(-2656, -1024, -2528, -768, 'paving')
paint(-3264, -2048, -2624, -1696, 'paving')
# торговый ряд
paint(-2304, -1280, -800, -768, 'paving')
paint(-2304, -1696, -800, -1408, 'sidewalk')

# слить одинаковые клетки в крупные прямоугольники
done = [[False] * NX for _ in range(NY)]
for j in range(NY):
    for i in range(NX):
        if done[j][i]:
            continue
        m = grid[j][i]
        w = 1
        while i + w < NX and not done[j][i + w] and grid[j][i + w] == m:
            w += 1
        h = 1
        while j + h < NY and all(not done[j + h][i + k] and grid[j + h][i + k] == m for k in range(w)):
            h += 1
        for jj in range(j, j + h):
            for ii in range(i, i + w):
                done[jj][ii] = True
        W(gx0 + i * CELL, gy0 + j * CELL, -16, gx0 + (i + w) * CELL, gy0 + (j + h) * CELL, 0,
          {'top': M[m], '*': NODRAW})
W(XMIN, YMIN, -288, CITY_E - 16, YMAX, -16, NODRAW)

# бордюры между газоном и мощением
for horiz in (True, False):
    for k in range(1, NY if horiz else NX):
        start = None
        L = NX if horiz else NY
        for t in range(L + 1):
            edge = None
            if t < L:
                a = grid[k - 1][t] if horiz else grid[t][k - 1]
                b = grid[k][t] if horiz else grid[t][k]
                if (a == 'lawn') != (b == 'lawn'):
                    edge = 1 if a == 'lawn' else -1
            if start and start[1] != edge:
                s, side = start
                p = (gy0 if horiz else gx0) + k * CELL
                q0 = (gx0 if horiz else gy0) + s * CELL
                q1 = (gx0 if horiz else gy0) + t * CELL
                c0, c1 = (p - 6, p) if side == 1 else (p, p + 6)
                if horiz:
                    D(q0, c0, 0, q1, c1, 4, M['curb'])
                else:
                    D(c0, q0, 0, c1, q1, 4, M['curb'])
                start = None
            if edge is not None and start is None:
                start = (t, edge)

# ---------------------------------------------------------------- река
wb = box(RIVER_W, YMIN, BED_Z, VIL_W, YMAX, WATER_Z, {'top': M['water'], '*': NODRAW})
v.w(wb)
W(RIVER_W, YMIN, -288, VIL_W, YMAX, BED_Z, {'top': M['bed'], '*': NODRAW})
# каменная набережная города с карнизом
W(CITY_E - 16, YMIN, -288, CITY_E, YMAX, 0, {'+x': M['quay'], 'top': M['curb'], '*': NODRAW})
for ya, yb in ((YMIN, -96), (96, YMAX)):
    D(CITY_E - 8, ya, -8, CITY_E + 8, yb, 4, M['curb'])
# берег посёлка: пологий откос, по которому можно выбраться из воды
v.w(hexa([(RIVER_E, YMIN, BED_Z), (VIL_W, YMIN, BED_Z), (VIL_W, YMAX, BED_Z), (RIVER_E, YMAX, BED_Z)],
         [(RIVER_E, YMIN, -96), (VIL_W, YMIN, 0), (VIL_W, YMAX, 0), (RIVER_E, YMAX, -96)],
         NODRAW, top_mat=M['soil']))
# лестницы из воды на городской стороне
for yc in (-640, 640):
    for i in range(11):
        D(CITY_E, yc + i * 20 - 120, BED_Z, CITY_E + 64, yc + i * 20 - 100, -80 + i * 8, M['stair'])
    D(CITY_E, yc + 100, BED_Z, CITY_E + 64, yc + 164, 4, M['stair'])


def rail(axis, a0, a1, c, z, h=40, gap=96):
    """Металлическое ограждение: стойки + две перекладины + невидимая преграда."""
    n = max(1, int(round((a1 - a0) / gap)))
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        a = round(min(max(a, a0 + 3), a1 - 3))
        abox(axis, a - 3, c - 3, z, a + 3, c + 3, z + h, M['metal'])
    abox(axis, a0, c - 3, z + h, a1, c + 3, z + h + 5, M['metal'])
    abox(axis, a0, c - 1.5, z + h * 0.5, a1, c + 1.5, z + h * 0.5 + 3, M['metal'])


for ya, yb in ((YMIN, -704), (-576, -96), (96, 704), (804, YMAX)):
    rail('y', ya, yb, CITY_E - 8, 4)

# ---------------------------------------------------------------- пешеходный мост
BX0, BX1 = -400, 528
W(RIVER_W, -96, -20, VIL_W, 96, -2, {'top': NODRAW, '*': M['curb']})
D(BX0, -96, -2, BX1, 96, 1, {'top': M['wood'], '*': M['curb']})
for x in (-176, 112, 336):
    D(x - 20, -80, BED_Z, x + 20, 80, -20, M['conc'])
    D(x - 30, -92, -36, x + 30, 92, -20, M['curb'])
for s in (-1, 1):
    D(BX0, s * 96 - 8, 1, BX1, s * 96 + 8, 8, M['curb'])
    rail('x', BX0, BX1, s * 96, 8, 36, 116)
    D(BX0, s * 96 - (10 if s > 0 else -2), -40, BX1, s * 96 + (-2 if s > 0 else 10), -20, M['metal'])
for x in (-384, 64, 512):
    for s in (-1, 1):
        prop('props/de_inferno/light_streetlight', x, s * 108, -2, 90, solid=False)
        light(x, s * 80, 170, 60, (255, 214, 160), 140, 520)

# ================================================================ ЖИЛОЙ ДОМ
AX0, AX1, AY0, AY1 = -2816, -1280, 1248, 1856
AZ, FH, NF = 8, 144, 5
MX0, MX1 = -2160, -1936
ATOP = AZ + FH * NF

# цоколь и плита первого этажа
W(AX0, AY0, 0, AX1, AY1, AZ, {'top': M['int_floor'], '*': M['base']})
D(MX0, AY0 - 48, 0, MX1, AY0, 4, M['stair'])


def win_list(a0, a1, n, w, zb, zt):
    step = (a1 - a0) / n
    return [(int(a0 + step * (i + 0.5) - w / 2), int(a0 + step * (i + 0.5) + w / 2), zb, zt) for i in range(n)]


apt_no = 0
for f in range(NF):
    z = AZ + FH * f
    top = z + FH - 16
    wm = M['white']
    # окна фасадов
    south, north = [], []
    for a0, a1 in ((AX0 + 16, MX0 - 8), (MX1 + 8, AX1 - 16)):
        south += win_list(a0, a1, 4, 72, z + 40, z + 104)
        north += win_list(a0, a1, 4, 72, z + 40, z + 104)
    south_open = list(south)
    if f == 0:
        south_open.append((MX0 + 56, MX0 + 168, z, z + 112))   # вход в подъезд
    else:
        south_open += [(MX0 + 64, MX0 + 160, z + 40, z + 104)]
    north_open = north + [(MX0 + 64, MX0 + 160, z + 56, z + 104)]
    wall('x', AY0, AY0 + 16, AX0, AX1, z, z + FH, wm, M['int_wall'], south_open, world=False)
    wall('x', AY1 - 16, AY1, AX0, AX1, z, z + FH, M['int_wall'], wm, north_open, world=False)
    for o in south_open:
        if o[2] > z:
            window('x', AY0, AY0 + 16, o[0], o[1], o[2], o[3], -1)
    for o in north_open:
        window('x', AY1 - 16, AY1, o[0], o[1], o[2], o[3], 1)
    # торцы
    for c0, c1, lo, hi, out in ((AX0, AX0 + 16, wm, M['int_wall'], -1), (AX1 - 16, AX1, M['int_wall'], wm, 1)):
        ops = [(1328, 1400, z + 40, z + 104), (1712, 1784, z + 40, z + 104)]
        wall('y', c0, c1, AY0 + 16, AY1 - 16, z, z + FH, lo, hi, ops, world=False)
        for o in ops:
            window('y', c0, c1, o[0], o[1], o[2], o[3], out)
    # стены коридора с дверями квартир
    for ci, (c0, c1) in enumerate(((1488, 1496), (1608, 1616))):
        for side, (a0, a1) in enumerate(((AX0 + 16, MX0 - 8), (MX1 + 8, AX1 - 16))):
            apt_no += 1
            dx = a1 - 112 if side == 0 else a0 + 64
            wall('x', c0, c1, a0, a1, z, top, M['int_wall2'], M['int_wall2'], [(dx, dx + 48, z, z + 110)])
            name = 'apt_%02d' % apt_no
            door(name, 'x', c0, c1, dx, z, hinge_left=(side == 1), label='Квартира %d' % apt_no)
            face, yy = ('+y', c1) if ci == 0 else ('-y', c0)
            sign('apt%d' % apt_no, str(apt_no), face, dx + (62 if side == 0 else -14), yy, z + 92, 16, 16,
                 (40, 40, 40), thick=1)
            # перегородка: прихожая/комната + спальня, открытый проём
            px = (a0 + a1) // 2 + (-40 if side == 0 else 40)
            ya, yb = (AY0 + 16, 1488) if ci == 0 else (1616, AY1 - 16)
            wall('y', px - 4, px + 4, ya, yb, z, top, M['int_wall'], M['int_wall'],
                 [(ya + 56, ya + 120, z, z + 112)])
            ym = (ya + yb) / 2
            for lx in ((a0 + px) / 2, (px + a1) / 2):
                light(lx, ym, z + 104, 75)
                D(lx - 10, ym - 10, top - 4, lx + 10, ym + 10, top, 'lights/white002')
            target(name + '_a', (a0 + px) / 2, ym, z + 8)
            target(name + '_b', (px + a1) / 2, ym, z + 8)
        # коридорный участок напротив средней полосы открыт (лестница/холл)
    # боковые стены лестницы и холла
    for c0, c1 in ((MX0 - 8, MX0), (MX1, MX1 + 8)):
        wall('y', c0, c1, AY0 + 16, 1496, z, top, M['int_wall2'], M['int_wall2'])
        wall('y', c0, c1, 1608, AY1 - 16, z, top, M['int_wall2'], M['int_wall2'])
    for lx, ly in ((-2500, 1552), (-2048, 1552), (-1600, 1552), (-2048, 1370), (-2048, 1808)):
        light(lx, ly, z + 108, 60)
        if (lx, ly) == (-2048, 1808):      # над межэтажной площадкой: плафон на стене, не на потолке
            D(lx - 12, AY1 - 18, z + 112, lx + 12, AY1 - 16, z + 124, 'lights/white002')
        else:
            D(lx - 8, ly - 8, top - 4, lx + 8, ly + 8, top, 'lights/white002')
    # перекрытие над этажом (в лестничной клетке оставлен проём)
    mats = {'top': M['int_floor'], 'bottom': M['ceil'], '*': M['int_wall2']}
    zs0, zs1 = z + FH - 16, z + FH
    if f < NF - 1:
        for a0, a1, b0, b1 in ((AX0 + 16, MX0, AY0 + 16, AY1 - 16), (MX1, AX1 - 16, AY0 + 16, AY1 - 16),
                               (MX0, MX1, AY0 + 16, 1680)):
            W(a0, b0, zs0, a1, b1, zs1, mats)
    # лестница: два марша по 8 ступеней (9x12)
    if f < NF - 1:
        for i in range(8):
            t = z + 9 * (i + 1)
            D(MX0, 1680 + 12 * i, t - 18 if i else z, MX0 + 104, 1692 + 12 * i, t, M['stair'])
            t2 = z + 72 + 9 * (i + 1)
            D(MX1 - 104, 1776 - 12 * (i + 1), t2 - 18, MX1, 1776 - 12 * i, t2, M['stair'])
        D(MX0, 1776, z + 58, MX1, AY1 - 16, z + 72, M['stair'])
        # перила по центру
        for i in range(8):
            D(MX0 + 104, 1680 + 12 * i, z + 9 * i + 18, MX0 + 108, 1692 + 12 * i, z + 9 * i + 54, M['metal'])
            D(MX1 - 108, 1764 - 12 * i, z + 9 * i + 90, MX1 - 104, 1776 - 12 * i, z + 9 * i + 126, M['metal'])
    if f == NF - 1:
        rail('x', MX0, MX0 + 120, 1678, z, 44, 60)
    # оранжевые вставки и балконы (декор, без дверей)
    for x in (-2640, -2304, -1792, -1456):
        D(x - 24, AY0 - 3, z + 8, x + 24, AY0, z + FH - 8, M['orange'])
    if f:
        for x0 in (-2560, -2392, -1704, -1536):
            D(x0, AY0 - 40, z - 4, x0 + 112, AY0, z + 4, M['curb'])
            D(x0, AY0 - 40, z + 4, x0 + 112, AY0 - 36, z + 36, M['white'] if (f + x0 // 168) % 3 else M['orange'])
            D(x0, AY0 - 36, z + 4, x0 + 4, AY0, z + 36, M['white'])
            D(x0 + 108, AY0 - 36, z + 4, x0 + 112, AY0, z + 36, M['white'])
    # пояса на фасаде
    for ya, yb in ((AY0 - 4, AY0), (AY1, AY1 + 4)):
        D(AX0 - 4, ya, z + FH - 8, AX1 + 4, yb, z + FH, M['curb'])

# крыша
W(AX0 + 16, AY0 + 16, ATOP - 16, AX1 - 16, AY1 - 16, ATOP, {'bottom': M['ceil'], '*': M['roof_flat']})
for b in ((AX0, AY0, AX1, AY0 + 16), (AX0, AY1 - 16, AX1, AY1), (AX0, AY0 + 16, AX0 + 16, AY1 - 16),
          (AX1 - 16, AY0 + 16, AX1, AY1 - 16)):
    D(b[0], b[1], ATOP, b[2], b[3], ATOP + 32, {'top': M['curb'], '*': M['white']})
for x in (-2600, -2080, -1520):
    D(x, 1490, ATOP, x + 96, 1586, ATOP + 56, M['conc'])
    D(x - 6, 1484, ATOP + 56, x + 102, 1592, ATOP + 62, M['metal'])
# козырёк подъезда и табличка
D(MX0 + 24, AY0 - 72, AZ + 122, MX1 - 24, AY0, AZ + 132, M['metal'])
sign('adres', 'ул. Речная, 1', '-y', MX0 + 112, AY0 - 72, AZ + 127, 128, 16, thick=2)
door('apt_entrance', 'x', AY0, AY0 + 16, MX0 + 64, AZ, True, kind='public')
door('apt_entrance2', 'x', AY0, AY0 + 16, MX0 + 112, AZ, False, kind='public')
D(MX0 + 56, AY0, AZ + 110, MX0 + 168, AY0 + 16, AZ + 112, M['frame_dark'])
D(MX0 + 56, AY0, AZ, MX0 + 64, AY0 + 16, AZ + 110, M['frame_dark'])
D(MX0 + 160, AY0, AZ, MX0 + 168, AY0 + 16, AZ + 110, M['frame_dark'])
target('apt_lobby', -2048, 1380, AZ + 8)
target('apt_floor5', -2048, 1400, AZ + FH * 4 + 8)


# ================================================================ общие элементы зданий
def stairs_x(x0, x1, y0, y1, z0, z1, mat, rise=8):
    """Прямой марш, поднимается в сторону +X."""
    n = int((z1 - z0) / rise)
    run = (x1 - x0) / n
    for i in range(n):
        t = z0 + (z1 - z0) * (i + 1) / n
        D(x0 + run * i, y0, z0, x0 + run * (i + 1), y1, t, mat)


def roof_gable(x0, y0, x1, y1, z, h, mat, wallmat, ridge='x', over=24, th=8):
    """Двускатная крыша со свесами и фронтонами."""
    if ridge == 'x':
        ym = (y0 + y1) / 2
        half = (y1 - y0) / 2
        drop = h * over / half
        for s in (-1, 1):
            ye = ym + s * (half + over)
            lo = [(x0 - over, ye, z - drop), (x1 + over, ye, z - drop), (x1 + over, ym, z + h), (x0 - over, ym, z + h)]
            v.d(hexa(lo, [(p[0], p[1], p[2] + th) for p in lo], M['trim'], top_mat=M[mat], bottom_mat=M['wood']))
        for xa, xb in ((x0, x0 + 10), (x1 - 10, x1)):
            v.d(hexa([(xa, y0, z), (xa, y1, z), (xa, ym, z + h)], [(xb, y0, z), (xb, y1, z), (xb, ym, z + h)], wallmat))
        D(x0 - over, ym - 6, z + h + th - 4, x1 + over, ym + 6, z + h + th + 4, M['frame_dark'])
    else:
        xm = (x0 + x1) / 2
        half = (x1 - x0) / 2
        drop = h * over / half
        for s in (-1, 1):
            xe = xm + s * (half + over)
            lo = [(xe, y0 - over, z - drop), (xm, y0 - over, z + h), (xm, y1 + over, z + h), (xe, y1 + over, z - drop)]
            v.d(hexa(lo, [(p[0], p[1], p[2] + th) for p in lo], M['trim'], top_mat=M[mat], bottom_mat=M['wood']))
        for ya, yb in ((y0, y0 + 10), (y1 - 10, y1)):
            v.d(hexa([(x0, ya, z), (x1, ya, z), (xm, ya, z + h)], [(x0, yb, z), (x1, yb, z), (xm, yb, z + h)], wallmat))
        D(xm - 6, y0 - over, z + h + th - 4, xm + 6, y1 + over, z + h + th + 4, M['frame_dark'])


def ceiling_lamp(x, y, z, bright=100):
    D(x - 12, y - 12, z - 4, x + 12, y + 12, z, 'lights/white002')
    light(x, y, z - 24, int(bright * 0.65))


# ================================================================ МЭРИЯ
HX0, HX1, HY0, HY1 = -3264, -2688, -192, 448
HZ, HF = 24, 176
# цоколь + крыльцо
W(HX0, HY0, 0, HX1, HY1, HZ, {'top': M['stone_floor'], '*': M['base']})
W(HX1, HY0 + 96, 0, HX1 + 96, HY1 - 96, HZ, {'top': M['stone_floor'], '*': M['base']})
for i, t in enumerate((16, 8)):
    D(HX1 + 96 + 16 * i, HY0 + 96, 0, HX1 + 112 + 16 * i, HY1 - 96, t, M['stair'])
for f in range(2):
    z = HZ + HF * f
    zt = z + HF
    front = [(HY0 + 56, HY0 + 120, z + 40, z + 136), (HY0 + 168, HY0 + 232, z + 40, z + 136),
             (HY1 - 232, HY1 - 168, z + 40, z + 136), (HY1 - 120, HY1 - 56, z + 40, z + 136)]
    ent_ops = front + ([(80, 176, z, z + 120)] if f == 0 else [(96, 160, z + 40, z + 136)])
    wall('y', HX1 - 16, HX1, HY0, HY1, z, zt, M['int_wall'], M['cream'], ent_ops, world=True)
    for o in ent_ops:
        if o[2] > z:
            window('y', HX1 - 16, HX1, o[0], o[1], o[2], o[3], 1)
    back = [(y, y + 64, z + 48, z + 136) for y in (HY0 + 56, HY0 + 200, HY1 - 264, HY1 - 120)]
    wall('y', HX0, HX0 + 16, HY0, HY1, z, zt, M['cream'], M['int_wall'], back, world=True)
    for o in back:
        window('y', HX0, HX0 + 16, o[0], o[1], o[2], o[3], -1)
    for c0, c1, lo, hi, out in ((HY0, HY0 + 16, M['cream'], M['int_wall'], -1), (HY1 - 16, HY1, M['int_wall'], M['cream'], 1)):
        ops = [(x, x + 64, z + 48, z + 136) for x in (HX0 + 88, HX0 + 256, HX0 + 424)]
        wall('x', c0, c1, HX0 + 16, HX1 - 16, z, zt, lo, hi, ops, world=True)
        for o in ops:
            window('x', c0, c1, o[0], o[1], o[2], o[3], out)
    D(HX0 - 6, HY0 - 6, zt - 10, HX1 + 6, HY0, zt, M['column'])
    D(HX0 - 6, HY1, zt - 10, HX1 + 6, HY1 + 6, zt, M['column'])
    D(HX0 - 6, HY0, zt - 10, HX0, HY1, zt, M['column'])
    D(HX1, HY0, zt - 10, HX1 + 6, HY1, zt, M['column'])
# перекрытие с проёмом под лестницу (вдоль северной стены)
mz = HZ + HF
flo = {'top': M['int_floor2'], 'bottom': M['ceil'], '*': M['int_wall']}
W(HX0 + 16, HY0 + 16, mz - 16, HX1 - 16, 304, mz, flo)
W(HX0 + 16, 304, mz - 16, HX0 + 144, HY1 - 16, mz, flo)
W(HX0 + 432, 304, mz - 16, HX1 - 16, HY1 - 16, mz, flo)
stairs_x(HX0 + 168, HX0 + 432, 320, HY1 - 16, HZ, mz, M['stair'])
rail('x', HX0 + 168, HX0 + 432, 304, mz, 40, 66)
rail('y', 304, HY1 - 16, HX0 + 140, mz, 40, 64)
target('mayor_lobby', HX1 - 120, 128, HZ + 8)
target('mayor_office', HX0 + 200, 0, mz + 8)
# кабинет мэра: стена с дверью
wall('y', HX0 + 320, HX0 + 328, HY0 + 16, 296, mz, mz + HF - 16, M['int_wall'], M['int_wall2'],
     [(40, 88, mz, mz + 110)])
wall('x', 296, 304, HX0 + 16, HX0 + 144, mz, mz + HF - 16, M['int_wall'], M['int_wall2'])
door('mayor_office', 'y', HX0 + 320, HX0 + 328, 40, mz, kind='government')
# мебель (умеренно)
prop('props_combine/breendesk', HX0 + 120, 40, mz, 0)
prop('props/cs_office/chair_office', HX0 + 72, 40, mz, 0)
prop('props/cs_office/file_cabinet1_group', HX0 + 36, -130, mz, 0)
prop('props_combine/breendesk', HX1 - 280, 64, HZ, 180)
prop('props/cs_office/chair_office', HX1 - 340, 64, HZ, 0)
prop('props/de_inferno/bench_wood', HX1 - 120, HY0 + 46, HZ, 90)
prop('props/cs_office/file_cabinet1', HX0 + 36, -150, HZ, 0)
for y in (-20, 100):
    prop('props/cs_office/chair_office', HX0 + 196, y, mz, 180)
prop('props/cs_office/file_cabinet1_group', HX1 - 40, 230, mz, 180)
prop('props/de_inferno/bench_wood', HX1 - 260, HY0 + 46, HZ, 90)
for z in (mz - 16, mz + HF - 16):
    for lx, ly in ((HX0 + 160, -40), (HX1 - 160, -40), (HX1 - 160, 240), (HX0 + 160, 200)):
        ceiling_lamp(lx, ly, z, 110)
door('mayor_main1', 'y', HX1 - 16, HX1, 80, HZ, True, kind='public')
door('mayor_main2', 'y', HX1 - 16, HX1, 128, HZ, False, kind='public')
D(HX1 - 16, 80, HZ + 110, HX1, 176, HZ + 120, M['frame_dark'])
# портик: 4 колонны, антаблемент, фронтон
top = HZ + HF * 2
for y in (HY0 + 112, HY0 + 224, HY1 - 224, HY1 - 112):
    D(HX1 + 60, y - 16, HZ, HX1 + 92, y + 16, HZ + 8, M['curb'])
    D(HX1 + 64, y - 12, HZ + 8, HX1 + 88, y + 12, top - 40, M['column'])
    D(HX1 + 58, y - 18, top - 40, HX1 + 94, y + 18, top - 24, M['curb'])
D(HX1, HY0 + 88, top - 24, HX1 + 104, HY1 - 88, top, M['column'])
sign('meria', 'МЭРИЯ', '+x', HX1 + 104, 128, top - 12, 192, 24, (110, 30, 30), thick=2)
v.d(hexa([(HX1, HY0 + 88, top), (HX1, HY1 - 88, top), (HX1, 128, top + 112)],
         [(HX1 + 104, HY0 + 88, top), (HX1 + 104, HY1 - 88, top), (HX1 + 104, 128, top + 112)], M['cream']))
for s, ye in ((-1, HY0 + 72), (1, HY1 - 72)):
    lo = [(HX1, ye, top), (HX1 + 116, ye, top), (HX1 + 116, 128, top + 120), (HX1, 128, top + 120)]
    v.d(hexa(lo, [(p[0], p[1], p[2] + 10) for p in lo], M['column'], top_mat=M['roof_grey']))
# вальмовая крыша
W(HX0 + 16, HY0 + 16, top - 16, HX1 - 16, HY1 - 16, top, {'bottom': M['ceil'], '*': M['roof_flat']})
v.d(hexa([(HX0 - 16, HY0 - 16, top), (HX1 + 16, HY0 - 16, top), (HX1 + 16, HY1 + 16, top), (HX0 - 16, HY1 + 16, top)],
         [(HX0 + 250, HY0 + 250, top + 144), (HX1 - 250, HY0 + 250, top + 144),
          (HX1 - 250, HY1 - 250, top + 144), (HX0 + 250, HY1 - 250, top + 144)],
         M['roof_grey'], bottom_mat=NODRAW))


# ================================================================ ПОЛИЦИЯ
PX0, PX1, PY0, PY1 = -3264, -2624, -1600, -1088
PZ, PF = 8, 160
W(PX0, PY0, 0, PX1, PY1, PZ, {'top': M['tile'], '*': M['base']})
D(PX1, -1400, 0, PX1 + 40, -1288, 4, M['stair'])
for f in range(2):
    z = PZ + PF * f
    zt = z + PF
    wm = M['police']
    fr = [(PY0 + 48, PY0 + 128, z + 48, z + 112), (PY1 - 128, PY1 - 48, z + 48, z + 112)]
    fr += [(-1392, -1296, z, z + 112)] if f == 0 else [(-1384, -1304, z + 48, z + 112)]
    wall('y', PX1 - 16, PX1, PY0, PY1, z, zt, M['int_wall2'], wm, fr, world=True)
    for o in fr:
        if o[2] > z:
            window('y', PX1 - 16, PX1, o[0], o[1], o[2], o[3], 1, M['frame_dark'])
    bk = [(y, y + 64, z + 64, z + 120) for y in (PY0 + 80, PY1 - 144)]
    wall('y', PX0, PX0 + 16, PY0, PY1, z, zt, wm, M['int_wall2'], bk, world=True)
    for o in bk:
        window('y', PX0, PX0 + 16, o[0], o[1], o[2], o[3], -1, M['frame_dark'])
    for c0, c1, lo, hi, out in ((PY0, PY0 + 16, wm, M['int_wall2'], -1), (PY1 - 16, PY1, M['int_wall2'], wm, 1)):
        ops = [(x, x + 80, z + 48, z + 112) for x in (PX0 + 80, PX0 + 272, PX0 + 464)]
        wall('x', c0, c1, PX0 + 16, PX1 - 16, z, zt, lo, hi, ops, world=True)
        for o in ops:
            window('x', c0, c1, o[0], o[1], o[2], o[3], out, M['frame_dark'])
    for b in ((PX0 - 3, PY0 - 3, PX1 + 3, PY0), (PX0 - 3, PY1, PX1 + 3, PY1 + 3), (PX0 - 3, PY0, PX0, PY1), (PX1, PY0, PX1 + 3, PY1)):
        D(b[0], b[1], zt - 14, b[2], b[3], zt - 2, M['blue'])
pm = PZ + PF
flo = {'top': M['int_floor2'], 'bottom': M['ceil'], '*': M['int_wall2']}
W(PX0 + 16, PY0 + 16, pm - 16, PX1 - 16, -1200, pm, flo)
W(PX0 + 16, -1200, pm - 16, PX0 + 200, PY1 - 16, pm, flo)
W(PX0 + 440, -1200, pm - 16, PX1 - 16, PY1 - 16, pm, flo)
stairs_x(PX0 + 200, PX0 + 440, -1200, PY1 - 16, PZ, pm, M['stair'])
rail('x', PX0 + 200, PX0 + 440, -1200, pm, 40, 60)
rail('y', -1200, PY1 - 16, PX0 + 196, pm, 40, 52)
# камеры на первом этаже (запад)
for y0, y1 in ((PY0 + 16, -1436), (-1436, -1272)):
    cx = PX0 + 192
    door_y = (y0 + y1) // 2 - 28
    for y in range(int(y0) + 8, int(y1) - 4, 12):
        if not (door_y - 2 <= y <= door_y + 58):
            D(cx - 2, y - 2, PZ, cx + 2, y + 2, pm - 16, M['frame_dark'])
    D(cx - 3, y0, PZ + 112, cx + 3, y1, PZ + 118, M['frame_dark'])
    D(PX0 + 16, y1 - 4, PZ, cx + 3, y1 + 4, pm - 16, M['conc'])
    e = v.ent('func_door_rotating', (cx, door_y, PZ + 56), targetname='police_cell', angles='0 0 0',
              distance=90, speed=90, spawnflags=256, wait=-1, dmg=0, rendermode=0)
    for y in range(door_y, door_y + 57, 11):
        e.brushes.append(box(cx - 2, y, PZ, cx + 2, y + 3, PZ + 110, M['frame_dark']))
    for zz in (PZ + 4, PZ + 56, PZ + 106):
        e.brushes.append(box(cx - 2, door_y + 3, zz, cx + 2, door_y + 55, zz + 4, M['frame_dark']))
    ceiling_lamp(PX0 + 100, (y0 + y1) // 2, pm - 16, 60)
    target('cell_%d' % abs(y0), PX0 + 100, (y0 + y1) // 2, PZ + 8)
# стойка дежурного и мебель
D(PX1 - 200, -1520, PZ, PX1 - 168, -1416, PZ + 40, {'top': M['int_floor2'], '*': 'rp_zarechye/siding_brown'})
prop('props/cs_office/chair_office', PX1 - 232, -1468, PZ, 0)
prop('props/de_inferno/bench_wood', PX1 - 60, -1520, PZ, 0)
prop('props/cs_office/file_cabinet1_group', PX1 - 248, PY0 + 36, PZ, 90)
prop('props_combine/breendesk', PX0 + 120, -1420, pm, 0)
prop('props/cs_office/chair_office', PX0 + 70, -1420, pm, 0)
prop('props_combine/breendesk', PX1 - 160, -1470, pm, 180)
prop('props/cs_office/chair_office', PX1 - 215, -1470, pm, 0)
prop('props/cs_office/file_cabinet1_group', PX0 + 36, PY0 + 90, pm, 0)
for z in (pm - 16, pm + PF - 16):
    for lx, ly in ((PX1 - 140, -1470), (PX0 + 320, -1400), (PX1 - 140, -1180)):
        ceiling_lamp(lx, ly, z, 100)
target('police_lobby', PX1 - 90, -1344, PZ + 8)
target('police_upper', PX0 + 320, -1400, pm + 8)
door('police_main1', 'y', PX1 - 16, PX1, -1392, PZ, True, kind='government')
door('police_main2', 'y', PX1 - 16, PX1, -1344, PZ, False, kind='government')
D(PX1 - 16, -1392, PZ + 110, PX1, -1296, PZ + 112, M['frame_dark'])
W(PX0 + 16, PY0 + 16, pm + PF - 16, PX1 - 16, PY1 - 16, pm + PF, {'bottom': M['ceil'], '*': M['roof_flat']})
ptop = pm + PF
for b in ((PX0, PY0, PX1, PY0 + 16), (PX0, PY1 - 16, PX1, PY1), (PX0, PY0 + 16, PX0 + 16, PY1 - 16), (PX1 - 16, PY0 + 16, PX1, PY1 - 16)):
    D(b[0], b[1], ptop, b[2], b[3], ptop + 24, {'top': M['curb'], '*': M['police']})
D(PX0 + 100, -1500, ptop, PX0 + 196, -1404, ptop + 40, M['conc'])
D(PX1, -1420, PZ + 122, PX1 + 56, -1268, PZ + 132, M['metal'])
sign('police', 'ПОЛИЦИЯ', '+x', PX1, -1344, PZ + 146, 192, 28)


# ---------------------------------------------------------------- заборы
def fence(axis, a0, a1, c, mat, h=56, z=0, post=96):
    n = max(1, int(math.ceil((a1 - a0) / post)))
    for i in range(n + 1):
        a = round(a0 + (a1 - a0) * i / n)
        abox(axis, a - 4, c - 4, z - 8, a + 4, c + 4, z + h + 6, mat)
    for zz in (10, h * 0.5, h - 14):
        abox(axis, a0, c - 2, z + zz, a1, c + 2, z + zz + 10, mat)


# двор полиции (вместо стоянки служебных машин - тренировочный двор)
def metal_fence(axis, a0, a1, c):
    n = int((a1 - a0) // 14)
    for i in range(n + 1):
        a = round(a0 + (a1 - a0) * i / max(n, 1))
        abox(axis, a - 1.5, c - 1.5, 0, a + 1.5, c + 1.5, 96, M['frame_dark'])
    for zz in (8, 84):
        abox(axis, a0, c - 3, zz, a1, c + 3, zz + 5, M['frame_dark'])


metal_fence('x', -3296, -2608, -2072)
metal_fence('y', -2072, -1680, -3296)
metal_fence('y', -2072, -1680, -2608)
metal_fence('x', -3296, -3008, -1680)
metal_fence('x', -2896, -2608, -1680)
for x in (-3150, -2760):
    prop('props/de_inferno/bench_wood', x, -2030, 0, 90)
lamp(-3240, -1720)
lamp(-2660, -2020)

# ================================================================ МАГАЗИНЫ / КАФЕ / АПТЕКА / ПОЧТА
SHOPS = [('shop', 'МАГАЗИН', -2240, M['brick'], 'roof_flat', (30, 100, 60)),
         ('cafe', 'КАФЕ', -1888, M['yellow'], 'roof_red', (140, 60, 30)),
         ('pharmacy', 'АПТЕКА', -1536, M['white'], 'roof_flat', (20, 120, 70)),
         ('post', 'ПОЧТА', -1184, M['brick_red'], 'roof_grey', (30, 50, 130))]
for key, title, x0, wm, rm, col in SHOPS:
    x1, y0, y1 = x0 + 304, -1184, -864
    z, h = 8, 152
    W(x0, y0, 0, x1, y1, z, {'top': M['tile'], '*': M['base']})
    D(x0 + 16, y1, 0, x1 - 16, y1 + 32, 4, M['stair'])
    front = [(x0 + 40, x0 + 88, z, z + 110), (x0 + 112, x0 + 264, z + 32, z + 112)]
    wall('x', y1 - 12, y1, x0, x1, z, z + h, M['int_wall'], wm, front, world=True)
    window('x', y1 - 12, y1, x0 + 112, x0 + 188, z + 32, z + 112, 1, M['frame_dark'])
    window('x', y1 - 12, y1, x0 + 188, x0 + 264, z + 32, z + 112, 1, M['frame_dark'])
    door(key, 'x', y1 - 12, y1, x0 + 40, z, True, label=title.title(), kind='commercial')
    back = [(x0 + 120, x0 + 184, z + 48, z + 112)]
    wall('x', y0, y0 + 12, x0, x1, z, z + h, wm, M['int_wall'], back, world=True)
    window('x', y0, y0 + 12, back[0][0], back[0][1], back[0][2], back[0][3], -1)
    for c0, c1, lo, hi in ((x0, x0 + 12, wm, M['int_wall']), (x1 - 12, x1, M['int_wall'], wm)):
        wall('y', c0, c1, y0 + 12, y1 - 12, z, z + h, lo, hi, world=True)
    # подсобка
    wall('x', y0 + 108, y0 + 116, x0 + 12, x1 - 12, z, z + h - 12, M['int_wall2'], M['int_wall2'],
         [(x1 - 112, x1 - 48, z, z + 112)])
    W(x0 + 12, y0 + 12, z + h - 12, x1 - 12, y1 - 12, z + h, {'bottom': M['ceil'], '*': M['roof_flat']})
    if rm == 'roof_flat':
        for b in ((x0 - 4, y0 - 4, x1 + 4, y0 + 8), (x0 - 4, y1 - 8, x1 + 4, y1 + 4), (x0 - 4, y0 + 8, x0 + 8, y1 - 8),
                  (x1 - 8, y0 + 8, x1 + 4, y1 - 8)):
            D(b[0], b[1], z + h, b[2], b[3], z + h + 20, {'top': M['curb'], '*': wm})
        D(x0 + 60, y0 + 60, z + h, x0 + 124, y0 + 124, z + h + 32, M['metal'])
    else:
        roof_gable(x0, y0, x1, y1, z + h, 88, rm, wm, 'x', 16)
    for i in range(8):      # полосатый козырёк
        D(x0 + 24 + 32 * i, y1, z + 118, x0 + 56 + 32 * i, y1 + 40, z + 124,
          M['white'] if i % 2 else (M['orange'] if key in ('cafe', 'post') else M['blue']))
    sign(key, title, '+y', x0 + 152, y1, z + 138, 200, 26, col)
    ceiling_lamp(x0 + 152, -1000, z + h - 12, 120)
    ceiling_lamp(x0 + 152, y0 + 62, z + h - 12, 60)
    light(x0 + 64, y1 + 30, z + 104, 30)
    target(key, x0 + 160, -960, z + 8)
    target(key + '_back', x0 + 160, y0 + 60, z + 8)
prop('props/cs_office/vending_machine', -842, -888, 0, 180)
prop('props_junk/trashbin01a', -868, -1280, 0, 0)
prop('props_junk/trashbin01a', -1920, -822, 0, 0)

# ================================================================ БЛАГОУСТРОЙСТВО ГОРОДА


def planter(x, y, tree='props/de_inferno/tree_small', s=56):
    D(x - s, y - s, 0, x + s, y - s + 10, 14, M['curb'])
    D(x - s, y + s - 10, 0, x + s, y + s, 14, M['curb'])
    D(x - s, y - s + 10, 0, x - s + 10, y + s - 10, 14, M['curb'])
    D(x + s - 10, y - s + 10, 0, x + s, y + s - 10, 14, M['curb'])
    D(x - s + 10, y - s + 10, 0, x + s - 10, y + s - 10, 10, M['soil'])
    prop(tree, x, y, 8, rng.randrange(360))
    for dx, dy in ((-30, -30), (30, 26)):
        prop('props_foliage/shrub_small', x + dx, y + dy, 8, rng.randrange(360), solid=False, fade=2200)


def bench(x, y, yaw):
    prop('props/de_inferno/bench_wood', x, y, 0, yaw)


def hedge(x0, y0, x1, y1):
    D(x0, y0, 0, x1, y1, 30, M['hedge'])


# площадь с фонтаном
prop('props_c17/fountain_01', -1536, 32, 0, 0)
for i in range(16):
    a0, a1 = math.radians(i * 22.5), math.radians((i + 1) * 22.5)
    pt = lambda r, a, zz: (round(-1536 + r * math.cos(a)), round(32 + r * math.sin(a)), zz)
    v.d(hexa([pt(128, a0, 0), pt(156, a0, 0), pt(156, a1, 0), pt(128, a1, 0)],
             [pt(128, a0, 20), pt(156, a0, 20), pt(156, a1, 20), pt(128, a1, 20)], M['curb']))
for x in (-2080, -1792, -1280, -992):
    for y in (-416, 480):
        planter(x, y)
for x in (-1936, -1136):
    bench(x, -424, 90)
    bench(x, 488, 90)
for y in (-160, 224):
    bench(-1792, y, 0)
    bench(-1280, y, 180)
for x in (-2240, -1888, -1184, -864):
    for y in (-576, 640):
        lamp(x, y, 0, 90)
lamp(-2496, -40)
lamp(-2496, 296)
for x, y in ((-2150, 130), (-920, -200), (-920, 260)):
    prop('props_junk/trashbin01a', x, y, 0)
# доска объявлений и флагштоки
D(-2288, 560, 0, -2280, 568, 72, M['metal'])
D(-2168, 560, 0, -2160, 568, 72, M['metal'])
sign('board', 'ГОРОД ЗАРЕЧЬЕ\nплощадь Мира', '-y', -2224, 560, 70, 128, 48, (40, 70, 50))
for y in (-32, 288):
    D(-2560, y - 3, 0, -2554, y + 3, 280, M['metal'])
    D(-2554, y - 1, 216, -2490, y + 1, 276, M['white'] if y < 0 else M['blue'])
# сквер перед домом (вместо парковки из референса)
for x in (-3072, -2464, -1696, -1088):
    planter(x, 912, 'props_foliage/tree_springers_01a', 48)
for x in (-2848, -2288, -1872, -1392):
    bench(x, 868, 90)
for x in (-3168, -2560, -2176, -1920, -1520, -960):
    lamp(x, 964, 0, 90)
hedge(-3264, 1120, -2752, 1152)
hedge(-2592, 1120, -2144, 1152)
hedge(-1952, 1120, -1408, 1152)
for x in range(-2760, -2200, 112):
    prop('props_foliage/shrub_01a', x, 1216, 0, rng.randrange(360), solid=False, fade=2600)
for x in range(-1900, -1300, 112):
    prop('props_foliage/shrub_01a', x, 1216, 0, rng.randrange(360), solid=False, fade=2600)
for x in (-2200, -1896):
    prop('props_junk/trashbin01a', x, 1200, 0)
bench(-2320, 1192, 90)
bench(-1776, 1192, 90)
# набережная
for y in range(-1920, 2000, 384):
    if abs(y) > 160:
        lamp(-664, y, 0, 180)
for y in range(-1728, 1800, 384):
    if abs(y) > 200:
        bench(-520, y, 0)
for y in range(-2000, 2100, 224):
    if abs(y) > 240 and abs(abs(y) - 700) > 150:
        prop('props_foliage/shrub_01a' if y % 448 else 'props_foliage/bush2', -446, y + rng.randrange(-30, 30), 0,
             rng.randrange(360), solid=False, fade=3000)
# деревья на газонах
placed = []


def free_lawn(x, y, r=96):
    for dx in (-r, 0, r):
        for dy in (-r, 0, r):
            i, j = (x + dx - gx0) // CELL, (y + dy - gy0) // CELL
            if not (0 <= i < NX and 0 <= j < NY) or grid[j][i] != 'lawn':
                return False
    return all((x - a) ** 2 + (y - b) ** 2 > 260 ** 2 for a, b in placed)


BUILT = [(AX0, AY0, AX1, AY1), (HX0, HY0, HX1 + 140, HY1), (PX0, PY0, PX1, PY1),
         (-2240, -1184, -880, -864), (-3296, -2072, -2608, -1680)]
for _ in range(1400):
    x, y = rng.randrange(gx0 + 96, gx1 - 96), rng.randrange(gy0 + 96, gy1 - 96)
    if len(placed) > 90:
        break
    if not free_lawn(x, y) or any(a - 140 < x < c + 140 and b - 140 < y < d + 140 for a, b, c, d in BUILT):
        continue
    placed.append((x, y))
    edge = x < -3480 or abs(y) > 1900
    tree = rng.choice(['props_foliage/tree_pine_01', 'props_foliage/tree_pine_02'] if edge else
                      ['props_foliage/tree_springers_01a', 'props/de_inferno/tree_small',
                       'props/de_inferno/tree_small', 'props_foliage/tree_pine_02'])
    prop(tree, x, y, 0, rng.randrange(360))
    prop('props_foliage/shrub_small', x + 48, y + 30, 0, rng.randrange(360), solid=False, fade=2400)
# ограда по западной границе
fence('y', YMIN + 16, YMAX - 16, XMIN + 40, M['conc'], 80, 0, 192)

# ================================================================ ПОСЁЛОК
HOUSE_W, HOUSE_D = 576, 576
village_paths = []       # (x0,y0,x1,y1,полуширина)


def lane_y(x):
    return 28 * math.sin((x - 512) / 420.0)


for x in range(448, 3200, 64):
    village_paths.append((x, lane_y(x), x + 64, lane_y(x + 64), 76))


def house(idx, cx, s, wdt, dep, wallmat, roof):
    """s=+1: дом севернее улицы (фасад на юг), s=-1: южнее (фасад на север)."""
    def Y(a):
        return s * a

    def yr(a, b):
        return min(Y(a), Y(b)), max(Y(a), Y(b))

    z, h = 16, 144
    x0, x1 = cx - wdt // 2, cx + wdt // 2
    setback = (320, 288, 344, 304)[idx % 4]
    v0, v1 = setback, setback + dep
    y0, y1 = yr(v0, v1)
    fy = (y0, y0 + 12) if s > 0 else (y1 - 12, y1)    # фасад
    by = (y1 - 12, y1) if s > 0 else (y0, y0 + 12)
    W(x0, y0, 0, x1, y1, z, {'top': M['int_floor'], '*': M['base']})
    # крыльцо
    dx = cx - 24
    py0, py1 = yr(v0 - 72, v0)
    D(dx - 56, py0, 0, dx + 104, py1, 12, M['wood'])
    qy0, qy1 = yr(v0 - 88, v0 - 72)
    D(dx - 24, qy0, 0, dx + 72, qy1, 6, M['wood'])
    for px in (dx - 52, dx + 96):
        a, b = yr(v0 - 68, v0 - 60)
        D(px, a, 12, px + 8, b, z + 124, M['trim'])
    lo = [(dx - 72, Y(v0 - 88), z + 120), (dx + 120, Y(v0 - 88), z + 120), (dx + 120, Y(v0), z + 146),
          (dx - 72, Y(v0), z + 146)]
    v.d(hexa(lo, [(p[0], p[1], p[2] + 6) for p in lo], M['trim'], top_mat=M[roof]))
    front = [(dx, dx + 48, z, z + 110), (x0 + 48, x0 + 120, z + 40, z + 104), (x1 - 120, x1 - 48, z + 40, z + 104)]
    back = [(x0 + 56, x0 + 128, z + 40, z + 104), (x1 - 128, x1 - 56, z + 40, z + 104)]
    fm = (wallmat, M['int_wall']) if s > 0 else (M['int_wall'], wallmat)
    bm = (M['int_wall'], wallmat) if s > 0 else (wallmat, M['int_wall'])
    wall('x', fy[0], fy[1], x0, x1, z, z + h, fm[0], fm[1], front, reveal=M['trim'])
    wall('x', by[0], by[1], x0, x1, z, z + h, bm[0], bm[1], back, reveal=M['trim'])
    for o in front[1:]:
        window('x', fy[0], fy[1], o[0], o[1], o[2], o[3], -s)
        for sx in (o[0] - 18, o[1] + 4):       # ставни
            a, b = (fy[0] - 3, fy[0]) if s > 0 else (fy[1], fy[1] + 3)
            D(sx, a, o[2], sx + 14, b, o[3], M['trim'])
    for o in back:
        window('x', by[0], by[1], o[0], o[1], o[2], o[3], s)
    side = (y0 + dep // 2 - 32, y0 + dep // 2 + 32, z + 40, z + 104)
    for c0, c1, lo_, hi_, out in ((x0, x0 + 12, wallmat, M['int_wall'], -1), (x1 - 12, x1, M['int_wall'], wallmat, 1)):
        wall('y', c0, c1, y0 + 12, y1 - 12, z, z + h, lo_, hi_, [side], reveal=M['trim'])
        window('y', c0, c1, side[0], side[1], side[2], side[3], out)
    for xx in (x0 - 3, x1 - 7):
        for yy in (y0 - 3, y1 - 7):
            D(xx, yy, z, xx + 10, yy + 10, z + h, M['trim'])
    # внутренняя перегородка с проёмом (две комнаты)
    px = cx + wdt // 6
    ym = (y0 + y1) // 2
    wall('y', px - 4, px + 4, y0 + 12, y1 - 12, z, z + h - 8, M['int_wall2'], M['int_wall2'], [(ym - 32, ym + 32, z, z + 112)])
    W(x0 + 12, y0 + 12, z + h - 8, x1 - 12, y1 - 12, z + h, {'bottom': M['ceil'], '*': M['wood']})
    roof_gable(x0, y0, x1, y1, z + h, 96 + (idx % 3) * 8, roof, wallmat, 'x', 28)
    chx = x0 + 56 if idx % 2 else x1 - 96
    D(chx, ym + 24, z + h, chx + 40, ym + 64, z + h + 132, M['chimney'])
    D(chx - 5, ym + 19, z + h + 132, chx + 45, ym + 69, z + h + 140, M['curb'])
    name = 'house_%d' % idx
    door(name, 'x', fy[0], fy[1], dx, z, True, label='Дом %d' % idx, kind='house')
    sign('house%d' % idx, str(idx), '-y' if s > 0 else '+y', dx + 68, fy[0] if s > 0 else fy[1], z + 88, 20, 20, (30, 50, 110), thick=2)
    ceiling_lamp((x0 + px) // 2, ym, z + h - 8, 90)
    ceiling_lamp((px + x1) // 2, ym, z + h - 8, 70)
    light(dx + 24, Y(v0 - 24), z + 112, 40)
    target(name + '_a', (x0 + px) // 2, ym, z + 8)
    target(name + '_b', (px + x1) // 2, ym, z + 8)
    # участок
    fx0, fx1 = cx - 264, cx + 264
    gate = dx + 24
    fm_ = M['fence_white'] if idx in (3, 6) else M['fence']
    fence('x', fx0, gate - 48, Y(176), fm_, 48)
    fence('x', gate + 48, fx1, Y(176), fm_, 48)
    fence('x', fx0, fx1, Y(800), M['fence'], 64)
    a, b = yr(176, 800)
    fence('y', a, b, fx0, M['fence'], 56)
    fence('y', a, b, fx1, M['fence'], 56)
    village_paths.append((gate, lane_y(gate), gate, Y(232), 36))
    prop('props/cs_militia/mailbox01', gate + 72, Y(160), 0, -90 * s, solid=True)
    for i, (ux, uv) in enumerate(((fx0 + 48, 224), (fx1 - 48, 232), (fx0 + 40, 740), (x0 - 40, v0 + 40), (x1 + 40, v0 + 120))):
        prop(['props_foliage/shrub_01a', 'props_foliage/bush2', 'props_foliage/shrub_small'][(i + idx) % 3],
             ux, Y(uv), 0, rng.randrange(360), solid=False, fade=2600)
    prop('props_foliage/shrub_01a', fx1 - 90 if idx % 2 else fx0 + 90, Y(690), 0, rng.randrange(360))


house_no = 0
for s in (1, -1):
    for col, cx in enumerate((1056, 1632, 2208, 2784)):
        i = house_no
        house_no += 1
        big = (i % 3 == 1)
        house(house_no, cx, s, 416 if big else 352, 320 if big else 272, HOUSE_WALLS[i], HOUSE_ROOFS[i])

# общий колодец в конце улицы и указатель
prop('props/de_inferno/de_inferno_well', 3200, 0, 0, 0)
prop('props/de_inferno/bench_wood', 3200, 170, 0, 90)
prop('props/de_inferno/bench_wood', 3200, -170, 0, 90)
D(596, 124, 0, 604, 132, 64, M['wood'])
sign('village', 'пос. Сосновый', '-x', 596, 128, 64, 112, 28, (30, 80, 40))
for i, x in enumerate(range(768, 3200, 480)):
    s = 1 if i % 2 else -1
    y = s * 128
    prop('props_c17/utilitypole01a', x, y, 0, 90)
    D(x - 3, y - s * 30, 300, x + 3, y - s * 4, 308, M['metal'])
    light(x, y - s * 40, 280, 110, (255, 206, 140), 190, 800)
for x, y in ((720, -130), (1345, 130), (1920, -135), (2500, 135), (3090, -130), (3330, 90)):
    prop('props_foliage/shrub_01a', x, y, 0, rng.randrange(360), solid=False, fade=3000)


# рельеф и тропинки
def seg_dist(px, py, seg):
    x0, y0, x1, y1, _ = seg
    dx, dy = x1 - x0, y1 - y0
    t = max(0, min(1, ((px - x0) * dx + (py - y0) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(px - x0 - t * dx, py - y0 - t * dy)


def alpha(x, y):
    a = 0
    for seg in village_paths:
        d = seg_dist(x, y, seg) - seg[4]
        a = max(a, 255 if d <= 0 else max(0, 255 - d * 5))
    if math.hypot(x - 3200, y) < 200:
        a = max(a, 220)
    return a


def height(x, y):
    # ровно в пределах посёлка и у моста; мягкие холмы в лесу
    dx = max(720 - x, 0, x - 3400)
    dy = max(abs(y) - 832, 0)
    d = math.hypot(dx if x > 720 else 0, dy)
    if x > 3400:
        d = math.hypot(x - 3400, dy)
    k = min(1.0, d / 384.0)
    if x <= 600:
        k *= max(0, (x - 512) / 88.0)
    h = 30 + 22 * math.sin(x / 290.0 + 1.3) * math.cos(y / 340.0) + 8 * math.sin((x + y) / 130.0)
    return max(0.0, h) * k


xe = [512, 1024, 1536, 2048, 2560, 3072, 3584, 3712]
ye = list(range(YMIN, YMAX + 1, 512))
for a, b in zip(xe, xe[1:]):
    for c, d in zip(ye, ye[1:]):
        v.disp(Disp(a, c, b, d, 3, height, alpha), M['terrain'])
W(VIL_W, YMIN, -288, XMAX, YMAX, -16, NODRAW)


# лес
def forest(x0, y0, x1, y1, step):
    yy = y0
    row = 0
    while yy <= y1:
        xx = x0 + (step // 2 if row % 2 else 0)
        while xx <= x1:
            x = xx + rng.randrange(-60, 61)
            y = yy + rng.randrange(-60, 61)
            xx += step
            x = min(max(x, 600), XMAX - 100)
            y = min(max(y, YMIN + 100), YMAX - 100)
            if 720 < x < 3400 and abs(y) < 920 or (x < 900 and abs(y) < 280) or (x >= 3400 and abs(y) < 160):
                continue
            tree = rng.choice(['props_foliage/tree_pine04', 'props_foliage/tree_pine06', 'props_foliage/tree_pine_01',
                               'props_foliage/tree_pine_02', 'props_foliage/tree_pine_large'])
            prop(tree, x, y, height(x, y) - 6, rng.randrange(360))
            r = rng.random()
            if r < 0.35:
                sx, sy = x + rng.randrange(-90, 90), y + rng.randrange(-90, 90)
                if 540 < sx < 3680 and abs(sy) < 2250:
                    prop(rng.choice(['props_foliage/shrub_01a', 'props_foliage/bush2', 'props_foliage/ferns02',
                                     'props_foliage/shrub_small']), sx, sy, height(sx, sy) - 2,
                         rng.randrange(360), solid=False, fade=2400)
        yy += step
        row += 1


forest(640, -2180, 3640, 2180, 252)
for x, y in ((760, 1020), (1900, -1180), (2900, 1340), (3460, -520), (1300, 1750)):
    prop('props_foliage/forestrock_cluster01', x, y, height(x, y) - 8, rng.randrange(360))
for y in range(-2100, 2200, 300):
    if abs(y) > 260:
        x = rng.randrange(460, 500)
        prop('props_canal/rock_riverbed02a', x, y + rng.randrange(-60, 60), -26, rng.randrange(360), solid=False, fade=3500)
        prop('props_foliage/ferns02', 540, y + 130, 0, rng.randrange(360), solid=False, fade=2400)
# ограда на дальнем краю, чтобы граница карты читалась
fence('y', YMIN + 16, YMAX - 16, XMAX - 24, M['fence'], 80, 0, 192)
target('bridge_mid', 0, 0, 8)
target('village_gate', 700, 0, 8)
target('village_end', 3090, 0, 8)
target('forest_north', 2000, 1500, 90)
target('quay_north', -700, 1900, 8)
target('yard_police', -2950, -1850, 8)

# ================================================================ АДМИН-ЗОНА (изолирована)
AMAT = 'concrete/concretewall001a'
admin_points = []


def sealed_room(cx, cy, z, w, d, h, floor, walls, title, key, color):
    x0, x1, y0, y1 = cx - w // 2, cx + w // 2, cy - d // 2, cy + d // 2
    t = 16
    W(x0 - t, y0 - t, z - t, x1 + t, y1 + t, z, {'top': floor, '*': NODRAW})
    W(x0 - t, y0 - t, z + h, x1 + t, y1 + t, z + h + t, {'bottom': M['ceil'], '*': NODRAW})
    W(x0 - t, y0, z, x0, y1, z + h, {'+x': walls, '*': NODRAW})
    W(x1, y0, z, x1 + t, y1, z + h, {'-x': walls, '*': NODRAW})
    W(x0 - t, y0 - t, z, x1 + t, y0, z + h, {'+y': walls, '*': NODRAW})
    W(x0 - t, y1, z, x1 + t, y1 + t, z + h, {'-y': walls, '*': NODRAW})
    for lx in (cx - w // 4, cx + w // 4):
        for ly in (cy - d // 4, cy + d // 4):
            D(lx - 16, ly - 16, z + h - 4, lx + 16, ly + 16, z + h, 'lights/white002')
            light(lx, ly, z + h - 28, 25 if d < 500 else 110, (255, 244, 230), 140, 600)
    sign(key, title, '-y', cx, y1, z + h - 48, min(256, w - 64), 40, color, thick=2)
    v.ent('info_teleport_destination', (cx, cy, z + 8), targetname=key, angles='0 90 0')
    admin_points.append(dict(name=key, pos=[cx, cy, z + 8], mins=[x0, y0, z], maxs=[x1, y1, z + h]))


sealed_room(-2000, 3400, 256, 768, 768, 208, M['conc_dark'], AMAT, 'BAN ROOM', 'ban_room', (150, 20, 20))
for i in range(10):
    sealed_room(-900 + (i % 5) * 480, 3100 + (i // 5) * 480, 256, 384, 384, 160, M['int_floor2'], M['int_wall2'],
                'ADMIN ROOM %d' % (i + 1), 'admin_room_%d' % (i + 1), (30, 60, 120))

# ================================================================ спавны, свет, атмосфера
spawns = [(x, y, 8) for x in (-2080, -1984, -1888, -1192, -1096) for y in (-64, 32, 128)]
for p in spawns:
    v.ent('info_player_start', p, angles='0 0 0', spawnflags=0)
v.ent('light_environment', (0, 0, 1500), angles='0 232 0', pitch=-46, _light='255 241 216 320',
      _lightHDR='-1 -1 -1 1', _lightscaleHDR=1, _ambient='168 190 220 105', _ambientHDR='-1 -1 -1 1',
      _AmbientScaleHDR=1, SunSpreadAngle=3)
v.ent('env_sun', (0, 0, 1500), angles='0 232 0', pitch=-46, size=16, overlaysize=-1, rendercolor='255 230 190',
      overlaycolor='255 230 190', HDRColorScale=1.0, material='sprites/light_glow02_add_noz',
      overlaymaterial='sprites/light_glow02_add_noz', use_angles=1)
v.ent('env_fog_controller', (0, 0, 1400), fogenable=1, fogstart=1800, fogend=11000, fogmaxdensity=0.55,
      fogcolor='176 192 204', fogcolor2='255 255 255', fogblend=0, farz=-1)
v.ent('shadow_control', (0, 0, 1400), angles='46 52 0', color='110 110 120', distance=80)
v.ent('water_lod_control', (0, 0, 64), cheapwaterstartdistance=2000, cheapwaterenddistance=3000)
for p in ((0, 0, 96), (0, 1200, 64), (0, -1200, 64), (-1536, 32, 300), (1700, 0, 96), (-2048, 1100, 64),
          (-2900, 128, 100), (-1500, -760, 64)):
    v.ent('env_cubemap', p, cubemapsize=0)
v.sky = 'sky_day01_01'


def main(outdir):
    os.makedirs(outdir, exist_ok=True)
    bake_signs(outdir)
    textures.bake(outdir, CUSTOM)
    ids = v.write(os.path.join(outdir, MAPNAME + '.vmf'))
    used = sorted({f.mat.lower() for b in v.world + v.disps + [b for e in [v.detail] + v.ents for b in e.brushes]
                   for f in b.faces})
    json.dump(dict(map=MAPNAME, targets=targets, doors=doors, admin=admin_points, spawns=spawns,
                   materials=used, models=sorted(set(props) | {'models/props_c17/door01_left.mdl'})),
              open(os.path.join(outdir, 'mapdata.json'), 'w'), ensure_ascii=False, indent=1)
    known = {l.split('|')[0].lower() for l in open(os.path.join(CI, 'materials.txt'), encoding='utf-8')}
    unknown = [m for m in used if not m.startswith((CUSTOM, 'tools/', 'lights/')) and m not in known]
    print('solids', ids[0] - 1, 'detail', len(v.detail.brushes), 'world', len(v.world), 'disp', len(v.disps),
          'entities', len(v.ents), 'props', len(props), 'doors', len(doors), 'signs', len(_signs),
          'targets', len(targets))
    if unknown:
        raise SystemExit('неизвестные материалы: %s' % unknown)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'out'))
