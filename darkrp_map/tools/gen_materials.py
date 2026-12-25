#!/usr/bin/env python3
"""Генерация всех кастомных текстур карты FALLS RP (процедурно, Pillow+numpy).

Выход:
  output/textures_preview/*.png  — предпросмотр
  output/materials/fallsrp/*.vtf — текстуры Source (VTF 7.5)
  output/materials/fallsrp/*.vmt — материалы Source (VMT)
"""
from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREVIEW_DIR = os.path.join(ROOT, "output", "textures_preview")
MAT_DIR = os.path.join(ROOT, "output", "materials", "fallsrp")

SIZE = 256
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


# ---------------------------------------------------------------- noise utils
def _smooth(t: np.ndarray) -> np.ndarray:
    return t * t * (3.0 - 2.0 * t)


def value_noise(size: int, freq: int, seed: int, octaves: int = 4,
                persistence: float = 0.5) -> np.ndarray:
    """Периодический (бесшовный) value noise [0..1]."""
    rng = np.random.default_rng(seed)
    total = np.zeros((size, size), dtype=np.float32)
    amp, norm, f = 1.0, 0.0, max(2, int(freq))
    ys = np.linspace(0, f, size, endpoint=False)
    xs = np.linspace(0, f, size, endpoint=False)
    fy = _smooth(ys - np.floor(ys))
    fx = _smooth(xs - np.floor(xs))
    for _ in range(octaves):
        g = rng.random((f, f)).astype(np.float32)
        y0 = np.floor(ys).astype(int) % f
        y1 = (y0 + 1) % f
        x0 = np.floor(xs).astype(int) % f
        x1 = (x0 + 1) % f
        gy0 = g[y0][:, x0] * (1 - fx)[None, :] + g[y0][:, x1] * fx[None, :]
        gy1 = g[y1][:, x0] * (1 - fx)[None, :] + g[y1][:, x1] * fx[None, :]
        col = gy0 * (1 - fy)[:, None] + gy1 * fy[:, None]
        total += amp * col
        norm += amp
        amp *= persistence
        f *= 2
        if f >= size:
            # дальше — просто шум на пиксельном уровне (сохраняем периодичность)
            g = rng.random((size, size)).astype(np.float32)
            total += amp * g
            norm += amp
            break
    return total / norm


def _mix(a, b, t):
    """t: HxW float [0..1]; a,b: цвета (3,) или массивы HxWx3."""
    a = np.asarray(a, dtype=np.float32)
    b = np.asarray(b, dtype=np.float32)
    t3 = t[..., None]
    return a * (1 - t3) + b * t3


def _to_img(arr: np.ndarray) -> Image.Image:
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def _noise_rgb(size, freq, seed, c0, c1, octaves=4, persistence=0.5):
    n = value_noise(size, freq, seed, octaves, persistence)
    return _mix(np.asarray(c0, np.float32), np.asarray(c1, np.float32), n)


class _OffsetDraw:
    """ImageDraw-обёртка со сдвигом координат (для бесшовой отрисовки)."""

    def __init__(self, d, dx, dy):
        self._d, self._dx, self._dy = d, dx, dy

    @staticmethod
    def _box(xy):
        if isinstance(xy[0], (tuple, list)):
            (x0, y0), (x1, y1) = xy[0], xy[1]
        else:
            x0, y0, x1, y1 = xy[:4]
        return [x0, y0, x1, y1]

    @staticmethod
    def _pts(xy):
        if isinstance(xy[0], (tuple, list)):
            return list(xy)
        flat = list(xy)
        return list(zip(flat[0::2], flat[1::2]))

    def line(self, xy, **kw):
        self._d.line([(x + self._dx, y + self._dy)
                      for x, y in self._pts(xy)], **kw)

    def rectangle(self, xy, **kw):
        x0, y0, x1, y1 = self._box(xy)
        self._d.rectangle([x0 + self._dx, y0 + self._dy,
                           x1 + self._dx, y1 + self._dy], **kw)

    def rounded_rectangle(self, xy, **kw):
        x0, y0, x1, y1 = self._box(xy)
        self._d.rounded_rectangle([x0 + self._dx, y0 + self._dy,
                                   x1 + self._dx, y1 + self._dy], **kw)

    def ellipse(self, xy, **kw):
        x0, y0, x1, y1 = self._box(xy)
        self._d.ellipse([x0 + self._dx, y0 + self._dy,
                         x1 + self._dx, y1 + self._dy], **kw)

    def polygon(self, xy, **kw):
        self._d.polygon([(x + self._dx, y + self._dy)
                         for x, y in self._pts(xy)], **kw)


def _draw_wrapped(size, fn):
    """Рисуем на холсте 3x3 (со сдвигом в центр) и берём центр — бесшовие."""
    big = Image.new("RGBA", (size * 3, size * 3), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    fn(_OffsetDraw(d, size, size), size)
    return big.crop((size, size, size * 2, size * 2))


# ------------------------------------------------------------------- текстуры
def tex_asphalt(size=SIZE):
    base = _noise_rgb(size, 6, 101, (58, 58, 62), (86, 86, 90), 5, 0.55)
    img = _to_img(np.dstack([base, np.full((size, size), 255, np.float32)]))
    # трещины
    rng = np.random.default_rng(7)

    def fn(d, s):
        for _ in range(6):
            x, y = rng.integers(0, s, 2)
            pts = [(int(x), int(y))]
            for _ in range(7):
                x = (x + rng.integers(-28, 29)) % s
                y = (y + rng.integers(-28, 29)) % s
                pts.append((int(x), int(y)))
            d.line(pts + [pts[0]], fill=(38, 38, 42, 255), width=2)
    drawn = _draw_wrapped(size, fn)
    img.alpha_composite(drawn)
    # лёгкая пятнистость
    a = np.asarray(img).astype(np.float32)
    n = (value_noise(size, 10, 102, 3) - 0.5) * 18
    a[..., :3] += n[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def _grid_texture(size, seed, c0, c1, cell, line_col, line_w=3, jitter=10,
                  octaves=4):
    base = _noise_rgb(size, 8, seed, c0, c1, octaves)

    def fn(d, s):
        for x in range(0, s + 1, cell):
            d.line([(x, 0), (x, s)], fill=line_col, width=line_w)
        for y in range(0, s + 1, cell):
            d.line([(0, y), (s, y)], fill=line_col, width=line_w)
    img = _to_img(np.dstack([base, np.full((size, size), 255, np.float32)]))
    img.alpha_composite(_draw_wrapped(size, fn))
    a = np.asarray(img).astype(np.float32)
    a[..., :3] += (value_noise(size, 12, seed + 1, 3)[..., None] - 0.5) * jitter
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def tex_concrete_slab(size=SIZE):
    # тротуарная плитка 64px
    return _grid_texture(size, 201, (146, 146, 142), (176, 176, 170), 64,
                         (108, 108, 104, 255), 3, 16)


def tex_concrete_floor(size=SIZE):
    base = _noise_rgb(size, 9, 211, (150, 150, 148), (178, 178, 174), 5, 0.5)
    a = np.dstack([base, np.full((size, size), 255, np.float32)])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def tex_concrete_wall(size=SIZE):
    base = _noise_rgb(size, 7, 221, (128, 128, 126), (158, 158, 154), 5, 0.55)

    def fn(d, s):
        for y in (0, 128):
            d.line([(0, y), (s, y)], fill=(96, 96, 94, 255), width=3)
        for x in (85, 170):
            d.line([(x, 0), (x, s)], fill=(110, 110, 108, 200), width=2)
    img = _to_img(np.dstack([base, np.full((size, size), 255, np.float32)]))
    img.alpha_composite(_draw_wrapped(size, fn))
    a = np.asarray(img).astype(np.float32)
    # подтёки
    n = value_noise(size, 4, 222, 4)
    a[..., :3] -= ((n > 0.62) * (n - 0.62) * 120)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def _brick_texture(size, seed, c_brick, c_brick2, c_mortar, bw=64, bh=32, mw=4):
    img = Image.new("RGBA", (size, size), c_mortar)

    def fn(d, s):
        rng = np.random.default_rng(seed)
        rows = s // bh
        for r in range(rows):
            off = (bw // 2) if (r % 2) else 0
            for c in range(-1, s // bw + 2):
                x0 = c * bw + off
                y0 = r * bh
                col = tuple(int(v) for v in rng.integers(-8, 9, 3))
                col = tuple(np.clip(np.array(c_brick) + col, 0, 255)) + (255,)
                d.rectangle([x0 + mw // 2, y0 + mw // 2,
                             x0 + bw - mw // 2 - 1, y0 + bh - mw // 2 - 1],
                            fill=col)
    fn(ImageDraw.Draw(img), size)
    a = np.asarray(img).astype(np.float32)
    n = value_noise(size, 14, seed + 5, 3)[..., None]
    a[..., :3] = np.clip(a[..., :3] * (0.9 + 0.2 * n), 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def tex_brick_red(size=SIZE):
    return _brick_texture(size, 301, (150, 74, 58), None, (168, 160, 148))


def tex_brick_dark(size=SIZE):
    return _brick_texture(size, 311, (104, 62, 50), None, (132, 126, 116))


def tex_plaster(size, seed, c0, c1):
    base = _noise_rgb(size, 5, seed, c0, c1, 5, 0.55)
    n = value_noise(size, 3, seed + 1, 3)
    base -= ((n > 0.66) * (n - 0.66) * 90)[..., None]  # лёгкие пятна
    a = np.dstack([base, np.full((size, size), 255, np.float32)])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def tex_plaster_cream(size=SIZE):
    return tex_plaster(size, 401, (206, 196, 168), (232, 224, 198))


def tex_plaster_white(size=SIZE):
    return tex_plaster(size, 411, (228, 228, 224), (246, 246, 242))


def tex_roof_slate(size=SIZE):
    base = _noise_rgb(size, 9, 501, (54, 58, 66), (78, 84, 94), 4, 0.5)

    def fn(d, s):
        bh, bw = 24, 48
        for r in range(0, s + 1, bh):
            off = (bw // 2) if ((r // bh) % 2) else 0
            d.line([(0, r), (s, r)], fill=(34, 36, 42, 255), width=3)
            for c in range(-1, s // bw + 2):
                x = c * bw + off
                d.line([(x, r), (x, r + bh)], fill=(40, 42, 48, 220), width=2)
    img = _to_img(np.dstack([base, np.full((size, size), 255, np.float32)]))
    img.alpha_composite(_draw_wrapped(size, fn))
    return img


def tex_roof_metal(size=SIZE):
    xs = np.arange(size)
    wave = (np.sin(xs / size * np.pi * 2 * 8) * 0.5 + 0.5)
    base = _noise_rgb(size, 8, 511, (122, 126, 130), (156, 160, 164), 4, 0.5)
    base *= (0.82 + 0.18 * wave)[None, :, None]
    a = np.dstack([base, np.full((size, size), 255, np.float32)])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def tex_roof_wood(size=SIZE):
    base = _noise_rgb(size, 7, 521, (74, 56, 40), (104, 80, 58), 5, 0.55)

    def fn(d, s):
        for y in range(0, s + 1, 32):
            d.line([(0, y), (s, y)], fill=(46, 34, 24, 255), width=4)
            for x in range((y // 32 % 2) * 64, s + 1, 128):
                d.line([(x, y), (x, y + 32)], fill=(52, 40, 28, 255), width=3)
    img = _to_img(np.dstack([base, np.full((size, size), 255, np.float32)]))
    img.alpha_composite(_draw_wrapped(size, fn))
    return img


def tex_wood_log(size=SIZE):
    """Горизонтальные брёвна (сруб)."""
    base = _noise_rgb(size, 10, 601, (128, 96, 62), (158, 122, 80), 4, 0.5)
    bh = 64

    def fn(d, s):
        for r in range(0, s + 1, bh):
            d.line([(0, r), (s, r)], fill=(70, 50, 32, 255), width=6)
            # верх/низ бревна — тень
            d.line([(0, r + 5), (s, r + 5)], fill=(96, 70, 44, 160), width=3)
            d.line([(0, r + bh - 5), (s, r + bh - 5)],
                   fill=(78, 56, 36, 200), width=4)
    img = _to_img(np.dstack([base, np.full((size, size), 255, np.float32)]))
    img.alpha_composite(_draw_wrapped(size, fn))
    a = np.asarray(img).astype(np.float32)
    # продольная «древесина»
    n = value_noise(size, 16, 602, 3)
    a[..., :3] *= (0.92 + 0.16 * n)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def _plank_texture(size, seed, c0, c1, vertical=True, pw=32, gap=4):
    base = _noise_rgb(size, 8, seed, c0, c1, 5, 0.55)

    def fn(d, s):
        g = gap
        rng = np.random.default_rng(seed + 3)
        for i in range(0, s + 1, pw):
            if vertical:
                d.line([(i, 0), (i, s)], fill=(48, 38, 26, 255), width=g)
                d.line([(i + g, 0), (i + g, s)], fill=(38, 30, 20, 255), width=2)
            else:
                d.line([(0, i), (s, i)], fill=(48, 38, 26, 255), width=g)
                d.line([(0, i + g), (s, i + g)], fill=(38, 30, 20, 255), width=2)
            # случайные сучки/линии
            for _ in range(2):
                t = int(rng.integers(0, s))
                if vertical:
                    y0 = int(rng.integers(0, s - 40))
                    d.line([(i + 6, y0), (i + 6, y0 + 40)],
                           fill=(96, 74, 50, 120), width=2)
                else:
                    x0 = int(rng.integers(0, s - 40))
                    d.line([(x0, i + 6), (x0 + 40, i + 6)],
                           fill=(96, 74, 50, 120), width=2)
    img = _to_img(np.dstack([base, np.full((size, size), 255, np.float32)]))
    img.alpha_composite(_draw_wrapped(size, fn))
    return img


def tex_wood_plank(size=SIZE):
    return _plank_texture(size, 611, (168, 132, 88), (196, 160, 112), True)


def tex_wood_plank_dark(size=SIZE):
    return _plank_texture(size, 621, (92, 70, 48), (120, 94, 64), True)


def tex_wood_floor(size=SIZE):
    return _plank_texture(size, 631, (140, 104, 66), (170, 132, 88), False,
                          pw=48, gap=3)


def _metal_texture(size, seed, c0, c1, ribs=0):
    base = _noise_rgb(size, 8, seed, c0, c1, 4, 0.5)
    if ribs:
        xs = np.arange(size)
        wave = (np.sin(xs / size * np.pi * 2 * ribs) * 0.5 + 0.5)
        base *= (0.8 + 0.2 * wave)[None, :, None]

    def fn(d, s):
        rng = np.random.default_rng(seed + 9)
        for _ in range(14):  # царапины
            x0, y0 = rng.integers(0, s, 2)
            d.line([(int(x0), int(y0)),
                    (int(x0) + int(rng.integers(-40, 41)),
                     int(y0) + int(rng.integers(-40, 41)))],
                   fill=(255, 255, 255, 26), width=2)
    img = _to_img(np.dstack([base, np.full((size, size), 255, np.float32)]))
    img.alpha_composite(_draw_wrapped(size, fn))
    a = np.asarray(img).astype(np.float32)
    # заклёпки по краям
    for yy in (16, size - 16):
        for xx in range(16, size, 48):
            cy, cx = np.ogrid[:size, :size]
            m = ((cx - xx) ** 2 + (cy - yy) ** 2) <= 9
            a[m, :3] = np.clip(a[m, :3] + 30, 0, 255)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def tex_metal_grey(size=SIZE):
    return _metal_texture(size, 701, (138, 142, 148), (168, 172, 178), ribs=0)


def tex_metal_blue(size=SIZE):
    return _metal_texture(size, 711, (36, 74, 128), (58, 104, 164), ribs=6)


def tex_metal_rust(size=SIZE):
    base = _metal_texture(size, 721, (122, 92, 66), (150, 118, 88), ribs=8)
    a = np.asarray(base).astype(np.float32)
    n = value_noise(size, 5, 722, 4)
    rust = np.clip((n - 0.55) * 2.2, 0, 1)[..., None]
    a[..., :3] = a[..., :3] * (1 - rust) + np.array([120, 62, 30]) * rust
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def tex_stone_wall(size=SIZE):
    """Крупный бутовый камень (набережная, парапеты)."""
    img = Image.new("RGBA", (size, size), (74, 72, 66, 255))
    rng = np.random.default_rng(801)
    # ширины камней в ряду в сумме дают size — шов совпадает на стыке
    row_sets = [(64, 96, 96), (96, 64, 96), (96, 96, 64),
                (64, 64, 64, 64), (128, 64, 64), (64, 128, 64)]

    def fn(d, s):
        rows, bh = 4, s // 4
        for r in range(rows):
            widths = row_sets[r % len(row_sets)]
            # сдвигаем ряд (как кирпич), сохраняя периодичность
            shift = (widths[0] // 2) if (r % 2) else 0
            seq = list(widths) + list(widths)  # запас
            x = -shift
            i = 0
            y0 = r * bh
            while x < s:
                w = seq[i % len(seq)]
                i += 1
                if x + w <= 0:
                    x += w
                    continue
                shade = int(rng.integers(-14, 15))
                col = (np.clip(np.array([132, 128, 118]) + shade, 0, 255)
                       .astype(int))
                d.rounded_rectangle([x + 3, y0 + 3, x + w - 3, y0 + bh - 3],
                                    radius=10,
                                    fill=tuple(col) + (255,),
                                    outline=(88, 86, 80, 255), width=3)
                x += w
        # вертикальные швы рядов — линии по границам рядов уже есть (gap фона)
        for y in range(0, s + 1, bh):
            d.line([(0, y), (s, y)], fill=(74, 72, 66, 255), width=4)
    fn(ImageDraw.Draw(img), size)
    a = np.asarray(img).astype(np.float32)
    n = value_noise(size, 10, 802, 4)[..., None]
    a[..., :3] = np.clip(a[..., :3] * (0.88 + 0.24 * n), 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def tex_stone_tile(size=SIZE):
    return _grid_texture(size, 811, (158, 154, 144), (186, 182, 170), 64,
                         (122, 118, 110, 255), 4, 14)


def tex_grass(size=SIZE):
    base = _noise_rgb(size, 7, 901, (58, 96, 44), (96, 138, 66), 5, 0.55)

    def fn(d, s):
        rng = np.random.default_rng(902)
        for _ in range(900):
            x, y = rng.integers(0, s, 2)
            ln = int(rng.integers(4, 9))
            g = int(rng.integers(-24, 25))
            col = (np.clip(np.array([80, 122, 56]) + g, 0, 255)
                   .astype(int))
            d.line([(int(x), int(y)), (int(x) + int(rng.integers(-2, 3)),
                                       int(y) - ln)],
                   fill=tuple(col) + (255,), width=1)
    img = _to_img(np.dstack([base, np.full((size, size), 255, np.float32)]))
    img.alpha_composite(_draw_wrapped(size, fn))
    return img


def tex_dirt(size=SIZE):
    base = _noise_rgb(size, 8, 911, (96, 74, 52), (132, 106, 76), 5, 0.55)

    def fn(d, s):
        rng = np.random.default_rng(912)
        for _ in range(50):  # камешки
            x, y = rng.integers(0, s, 2)
            r = int(rng.integers(2, 5))
            g = int(rng.integers(-18, 30))
            col = np.clip(np.array([140, 132, 118]) + g, 0, 255).astype(int)
            d.ellipse([int(x) - r, int(y) - r, int(x) + r, int(y) + r],
                      fill=tuple(col) + (255,))
    img = _to_img(np.dstack([base, np.full((size, size), 255, np.float32)]))
    img.alpha_composite(_draw_wrapped(size, fn))
    return img


def tex_gravel(size=SIZE):
    base = _noise_rgb(size, 12, 921, (96, 94, 88), (134, 132, 124), 5, 0.5)

    def fn(d, s):
        rng = np.random.default_rng(922)
        for _ in range(320):
            x, y = rng.integers(0, s, 2)
            r = int(rng.integers(3, 8))
            g = int(rng.integers(-30, 34))
            col = np.clip(np.array([150, 146, 138]) + g, 0, 255).astype(int)
            d.ellipse([int(x) - r, int(y) - r, int(x) + r, int(y) + r],
                      fill=tuple(col) + (255,),
                      outline=(74, 72, 68, 255))
    img = _to_img(np.dstack([base, np.full((size, size), 255, np.float32)]))
    img.alpha_composite(_draw_wrapped(size, fn))
    return img


def _foliage(size, seed, color, needle=False):
    """Alpha-текстура листвы/хвои для крестовых плоскостей."""
    dark = tuple(max(0, int(c * 0.55)) for c in color)

    def fn(d, s):
        rng = np.random.default_rng(seed)
        # общий «каркас» кроны — пятна
        blobs = 420 if needle else 300
        for _ in range(blobs):
            x, y = int(rng.integers(0, s)), int(rng.integers(0, s))
            r = int(rng.integers(6, 15 if needle else 18))
            g = int(rng.integers(-26, 27))
            col = np.clip(np.asarray(color) + g - 14, 0, 255).astype(int)
            d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(col) + (235,))
        # иголки/листья поверх
        n = 2600 if needle else 1400
        for _ in range(n):
            x, y = int(rng.integers(0, s)), int(rng.integers(0, s))
            g = int(rng.integers(-34, 41))
            col = np.clip(np.asarray(color) + g, 0, 255).astype(int)
            if needle:
                ln = int(rng.integers(7, 17))
                ang = rng.random() * np.pi * 2
                x2 = int(x + np.cos(ang) * ln)
                y2 = int(y + np.sin(ang) * ln)
                d.line([(x, y), (x2, y2)], fill=tuple(col) + (255,),
                       width=1)
            else:
                r = int(rng.integers(4, 11))
                d.ellipse([x - r, y - r, x + r, y + r],
                          fill=tuple(col) + (255,))
        # редкие просветы
        for _ in range(10 if needle else 14):
            x, y = int(rng.integers(0, s)), int(rng.integers(0, s))
            r = int(rng.integers(6, 13))
            d.ellipse([x - r, y - r, x + r, y + r], fill=(0, 0, 0, 0))
        _ = dark
    img = _draw_wrapped(size, fn)
    # лёгкая «рваность» краёв
    a = np.asarray(img).astype(np.int16)
    n = value_noise(size, 7, seed + 1, 3)
    mask = (n < 0.16)
    a[..., 3] = np.where(mask, 0, a[..., 3])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def tex_foliage_pine(size=SIZE):
    return _foliage(size, 1001, (34, 78, 44), needle=True)


def tex_foliage_leaf(size=SIZE):
    return _foliage(size, 1011, (66, 118, 48), needle=False)


def tex_fence_chain(size=SIZE):
    """Сетка-рабица (альфа)."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    def fn(d, s):
        step = 32
        for k in range(-s, 2 * s, step):
            d.line([(k, 0), (k + s, s)], fill=(168, 172, 178, 255), width=3)
            d.line([(k, s), (k + s, 0)], fill=(168, 172, 178, 255), width=3)
    img = _draw_wrapped(size, fn)
    return img


def tex_fence_wood(size=SIZE):
    """Деревянный забор: доски с зазорами (альфа)."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    def fn(d, s):
        rng = np.random.default_rng(1101)
        for x in range(0, s, 24):
            g = int(rng.integers(-16, 17))
            col = np.clip(np.array([134, 104, 70]) + g, 0, 255).astype(int)
            d.rectangle([x + 2, 0, x + 20, s], fill=tuple(col) + (255,),
                        outline=(84, 64, 44, 255), width=2)
            # сучок
            y = int(rng.integers(10, s - 10))
            d.ellipse([x + 8, y - 3, x + 15, y + 3], fill=(96, 74, 50, 255))
    img = _draw_wrapped(size, fn)
    return img


def tex_glass(size=SIZE):
    base = _noise_rgb(size, 4, 1201, (176, 208, 222), (206, 232, 244), 3, 0.5)

    def fn(d, s):
        for i in range(-s, 2 * s, 40):
            d.line([(i, 0), (i + s, s)], fill=(255, 255, 255, 40), width=8)
    img = _to_img(np.dstack([base, np.full((size, size), 255, np.float32)]))
    img.alpha_composite(_draw_wrapped(size, fn))
    return img


def tex_awning(size=SIZE):
    """Маркиза: красно-белые полосы."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))

    def fn(d, s):
        for x in range(0, s, 64):
            d.rectangle([x, 0, x + 31, s], fill=(188, 46, 40, 255))
            d.rectangle([x + 32, 0, x + 63, s], fill=(238, 236, 228, 255))
        # тень снизу
        d.rectangle([0, s - 24, s, s], fill=(0, 0, 0, 40))
    img = _draw_wrapped(size, fn)
    return img


def _sign(size_w, size_h, text, bg, fg, sub=None):
    img = Image.new("RGBA", (size_w, size_h), bg + (255,))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT_PATH, int(size_h * 0.52))
    bbox = d.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((size_w - tw) / 2 - bbox[0], (size_h - th) / 2 - bbox[1] - 4),
           text, font=font, fill=fg + (255,))
    # рамка
    d.rectangle([3, 3, size_w - 4, size_h - 4], outline=fg + (255,), width=4)
    if sub:
        font2 = ImageFont.truetype(FONT_PATH, int(size_h * 0.2))
        d.text((10, size_h - size_h * 0.3), sub, font=font2,
               fill=fg + (255,))
    a = np.asarray(img).astype(np.float32)
    n = np.tile(value_noise(size_h, 4, 1301, 3), (1, max(1, size_w // size_h)))
    a[..., :3] = np.clip(a[..., :3] * (0.94 + 0.12 * n[..., None]), 0, 255)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def tex_sign_supermarket(size=SIZE):
    return _sign(512, 128, "СУПЕРМАРКЕТ", (176, 34, 30), (245, 244, 238))


def tex_sign_police(size=SIZE):
    return _sign(512, 128, "ПОЛИЦИЯ", (28, 62, 132), (245, 246, 250))


def tex_water_base(size=SIZE):
    base = _noise_rgb(size, 5, 1401, (24, 68, 86), (44, 104, 120), 4, 0.55)
    a = np.dstack([base, np.full((size, size), 255, np.float32)])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def tex_water_normal(size=SIZE):
    h = np.zeros((size, size), np.float32)
    for k, (fx, fy, amp) in enumerate([(2, 1, 1.0), (1, 3, 0.7), (4, 4, 0.45),
                                       (7, 2, 0.3)]):
        xs = np.arange(size)[None, :] / size
        ys = np.arange(size)[:, None] / size
        h += amp * np.sin(2 * np.pi * (fx * xs + fy * ys) + k * 1.7)
    h += 0.35 * value_noise(size, 8, 1411, 3)
    gy, gx = np.gradient(h)
    nx, ny = -gx * 2.4, -gy * 2.4
    nz = np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.dstack([(nx / ln * 0.5 + 0.5) * 255,
                     (ny / ln * 0.5 + 0.5) * 255,
                     (nz / ln * 0.5 + 0.5) * 255])
    a = np.dstack([rgb, np.full((size, size), 255, np.float32)])
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


def tex_log_end(size=SIZE):
    """С торца бревна — для штабелей леса."""
    base = _noise_rgb(size, 10, 1501, (150, 118, 76), (178, 146, 100), 4, 0.5)

    def fn(d, s):
        rng = np.random.default_rng(1502)
        for cy in range(32, s + 1, 64):
            for cx in range(32, s + 1, 64):
                r = int(rng.integers(24, 30))
                d.ellipse([cx - r, cy - r, cx + r, cy + r],
                          fill=(168, 134, 90, 255),
                          outline=(96, 72, 46, 255), width=3)
                for rr in range(r - 8, 4, -7):
                    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                              outline=(132, 102, 64, 255), width=2)
    img = _to_img(np.dstack([base, np.full((size, size), 255, np.float32)]))
    img.alpha_composite(_draw_wrapped(size, fn))
    return img


def tex_mark_white(size=SIZE):
    """Разметка (сплошная белая)."""
    a = np.zeros((size, size, 4), np.float32)
    a[..., 0] = 232
    a[..., 1] = 232
    a[..., 2] = 228
    a[..., 3] = 255
    n = value_noise(size, 12, 1601, 3)
    a[..., :3] *= (0.86 + 0.18 * n)[..., None]
    # потёртости
    rng = np.random.default_rng(1602)
    for _ in range(40):
        x, y = rng.integers(0, size, 2)
        a[int(y):int(y) + 6, int(x):int(x) + 10, :3] *= 0.72
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")


# ------------------------------------------------- таблица материалов (VMT)
VMT_TABLE: dict[str, tuple[str, dict[str, str]]] = {
    "asphalt": ("LightmappedGeneric", {"$surfaceprop": "concrete"}),
    "concrete_slab": ("LightmappedGeneric", {"$surfaceprop": "concrete"}),
    "concrete_wall": ("LightmappedGeneric", {"$surfaceprop": "concrete"}),
    "concrete_floor": ("LightmappedGeneric", {"$surfaceprop": "concrete"}),
    "brick_red": ("LightmappedGeneric", {"$surfaceprop": "concrete"}),
    "brick_dark": ("LightmappedGeneric", {"$surfaceprop": "concrete"}),
    "plaster_cream": ("LightmappedGeneric", {"$surfaceprop": "concrete"}),
    "plaster_white": ("LightmappedGeneric", {"$surfaceprop": "concrete"}),
    "roof_slate": ("LightmappedGeneric", {"$surfaceprop": "wood"}),
    "roof_metal": ("LightmappedGeneric", {"$surfaceprop": "solidmetal"}),
    "roof_wood": ("LightmappedGeneric", {"$surfaceprop": "wood"}),
    "wood_log": ("LightmappedGeneric", {"$surfaceprop": "wood"}),
    "wood_plank": ("LightmappedGeneric", {"$surfaceprop": "wood"}),
    "wood_plank_dark": ("LightmappedGeneric", {"$surfaceprop": "wood"}),
    "wood_floor": ("LightmappedGeneric", {"$surfaceprop": "wood"}),
    "metal_grey": ("LightmappedGeneric", {"$surfaceprop": "solidmetal"}),
    "metal_blue": ("LightmappedGeneric", {"$surfaceprop": "solidmetal"}),
    "metal_rust": ("LightmappedGeneric", {"$surfaceprop": "solidmetal"}),
    "stone_wall": ("LightmappedGeneric", {"$surfaceprop": "concrete"}),
    "stone_tile": ("LightmappedGeneric", {"$surfaceprop": "concrete"}),
    "grass": ("LightmappedGeneric", {"$surfaceprop": "grass"}),
    "dirt": ("LightmappedGeneric", {"$surfaceprop": "dirt"}),
    "gravel": ("LightmappedGeneric", {"$surfaceprop": "gravel"}),
    "foliage_pine": ("LightmappedGeneric",
                     {"$surfaceprop": "default", "$alphatest": "1"}),
    "foliage_leaf": ("LightmappedGeneric",
                     {"$surfaceprop": "default", "$alphatest": "1"}),
    "fence_chain": ("LightmappedGeneric",
                    {"$surfaceprop": "solidmetal", "$alphatest": "1"}),
    "fence_wood": ("LightmappedGeneric",
                   {"$surfaceprop": "wood", "$alphatest": "1"}),
    "glass": ("LightmappedGeneric",
              {"$surfaceprop": "glass", "$translucent": "1", "$alpha": "0.35"}),
    "awning_stripe": ("LightmappedGeneric", {"$surfaceprop": "default"}),
    "sign_supermarket": ("LightmappedGeneric", {"$surfaceprop": "solidmetal"}),
    "sign_police": ("LightmappedGeneric", {"$surfaceprop": "solidmetal"}),
    "log_end": ("LightmappedGeneric", {"$surfaceprop": "wood"}),
    "mark_white": ("LightmappedGeneric", {"$surfaceprop": "concrete"}),
    # Вода: «дорогой» шейдер Water (как water_expensive из ТЗ)
    "water_expensive": ("Water", {
        "$basetexture": "fallsrp/water_base",
        "$normalmap": "fallsrp/water_normal",
        "$surfaceprop": "water",
        "$reflectivity": "[0.35 0.45 0.55]",
        "$fogenable": "1",
        "$fogcolor": "[0.25 0.35 0.38]",
    }),
}

TEXTURES: dict[str, object] = {
    "asphalt": tex_asphalt,
    "concrete_slab": tex_concrete_slab,
    "concrete_wall": tex_concrete_wall,
    "concrete_floor": tex_concrete_floor,
    "brick_red": tex_brick_red,
    "brick_dark": tex_brick_dark,
    "plaster_cream": tex_plaster_cream,
    "plaster_white": tex_plaster_white,
    "roof_slate": tex_roof_slate,
    "roof_metal": tex_roof_metal,
    "roof_wood": tex_roof_wood,
    "wood_log": tex_wood_log,
    "wood_plank": tex_wood_plank,
    "wood_plank_dark": tex_wood_plank_dark,
    "wood_floor": tex_wood_floor,
    "metal_grey": tex_metal_grey,
    "metal_blue": tex_metal_blue,
    "metal_rust": tex_metal_rust,
    "stone_wall": tex_stone_wall,
    "stone_tile": tex_stone_tile,
    "grass": tex_grass,
    "dirt": tex_dirt,
    "gravel": tex_gravel,
    "foliage_pine": tex_foliage_pine,
    "foliage_leaf": tex_foliage_leaf,
    "fence_chain": tex_fence_chain,
    "fence_wood": tex_fence_wood,
    "glass": tex_glass,
    "awning_stripe": tex_awning,
    "sign_supermarket": tex_sign_supermarket,
    "sign_police": tex_sign_police,
    "water_base": tex_water_base,
    "water_normal": tex_water_normal,
    "log_end": tex_log_end,
    "mark_white": tex_mark_white,
}


def main() -> int:
    from srctools.vtf import VTF, ImageFormats

    os.makedirs(PREVIEW_DIR, exist_ok=True)
    os.makedirs(MAT_DIR, exist_ok=True)

    for name, fn in TEXTURES.items():
        img = fn()
        img.save(os.path.join(PREVIEW_DIR, name + ".png"))
        vtf = VTF(img.width, img.height, version=(7, 5),
                  fmt=ImageFormats.RGBA8888)
        vtf.get().copy_from(img.convert("RGBA").tobytes())
        vtf.compute_mipmaps()
        with open(os.path.join(MAT_DIR, name + ".vtf"), "wb") as f:
            vtf.save(f)
        print(f"  vtf: {name} {img.width}x{img.height}")

    # VMT
    for mat_name, (shader, extra) in VMT_TABLE.items():
        keys = dict(extra)
        if "$basetexture" not in keys:
            keys["$basetexture"] = f"fallsrp/{mat_name}"
        lines = ['"{}"'.format(shader), "{"]
        for k, v in keys.items():
            lines.append(f'\t"{k}" "{v}"')
        lines.append("}")
        with open(os.path.join(MAT_DIR, mat_name + ".vmt"), "w",
                  encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print(f"  vmt: {mat_name} ({shader})")

    print(f"Готово: {len(TEXTURES)} текстур, {len(VMT_TABLE)} материалов.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
