"""Процедурные текстуры для рескина карты FALLS RP.

Всё рисуется кодом (без сторонних ассетов): так пак остаётся легальным по правилам
сервера — никаких чужих работ, никакой «игровой» атрибутики, только замена
материалов. Плюс такой подход даёт полный контроль над двумя вещами, которые и
дают FPS:

  * разрешение (256 px вместо 512-1024 у оригинала);
  * низкочастотный шум — DXT1 на мелком зерне деградирует заметно сильнее,
    поэтому зерно делается мягкой гауссовой фильтацией.

Каждый генератор возвращает (size, size, 4) uint8.
"""

from __future__ import annotations

import numpy as np

try:
    from PIL import Image, ImageDraw
except ImportError:                                    # pragma: no cover
    Image = None


# ------------------------------------------------------------------ утилиты

def _rng(seed: int) -> np.random.Generator:
    return np.random.default_rng(seed)


def value_noise(size: int, cells: int, seed: int = 0) -> np.ndarray:
    """Плавный шум: решётка случайных значений + бикубическая интерполяция."""
    g = _rng(seed)
    small = g.random((cells, cells)).astype(np.float32)
    img = Image.fromarray((small * 255).astype(np.uint8), "L").resize(
        (size, size), Image.BICUBIC)
    return np.asarray(img, np.float32) / 255.0


def fbm(size: int, base_cells: int = 8, octaves: int = 4, seed: int = 0,
        gain: float = 0.5) -> np.ndarray:
    """Франтальный шум из нескольких октав value noise."""
    out = np.zeros((size, size), np.float32)
    amp, cells, total = 1.0, base_cells, 0.0
    for o in range(octaves):
        out += amp * value_noise(size, max(2, cells), seed + 101 * o)
        total += amp
        amp *= gain
        cells *= 2
    return out / total


def grain(size: int, amount: float, seed: int = 0, smooth: float = 1.0) -> np.ndarray:
    """Мягкое зерно поверхности. smooth>1 сглаживает, чтобы DXT1 не «сыпался»."""
    n = _rng(seed).random((size, size)).astype(np.float32)
    if smooth > 1:
        img = Image.fromarray((n * 255).astype(np.uint8), "L") \
            .resize((max(2, size // int(smooth)), max(2, size // int(smooth))), Image.BILINEAR) \
            .resize((size, size), Image.BILINEAR)
        n = np.asarray(img, np.float32) / 255.0
    return (n - 0.5) * 2.0 * amount


def tint(img: np.ndarray, color: tuple[float, float, float], strength: float = 0.35) -> np.ndarray:
    """Лёгкая тонировка — держим узнаваемость материала, не убивая читаемость."""
    out = img.astype(np.float32)
    mul = np.array(color, np.float32) / 255.0
    return np.clip(out * (1 - strength) + out * mul[None, None, :] * strength * 2, 0, 255)


def finish(rgb: np.ndarray, alpha: int = 255) -> np.ndarray:
    h, w = rgb.shape[:2]
    a = np.full((h, w, 1), alpha, np.uint8)
    return np.concatenate([np.clip(rgb, 0, 255).astype(np.uint8), a], axis=-1)


def _coords(size: int):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    return x, y


# ------------------------------------------------------------------ генераторы

def asphalt(size: int = 256, seed: int = 0, base: int = 96, cracks: bool = True) -> np.ndarray:
    """Дорожный асфальт: крупное пятно + мелкая крошка + пара трещин."""
    x, y = _coords(size)
    n = fbm(size, 6, 4, seed) * 0.55 + fbm(size, 32, 3, seed + 7) * 0.45
    v = base + (n - 0.5) * 46
    img = np.stack([v * 0.98, v, v * 1.02], axis=-1)
    img += grain(size, 12, seed + 3, smooth=2)[..., None]
    if cracks:
        img = _draw_cracks(img, seed, 1.0)
    return finish(img)


def concrete_floor(size: int = 256, seed: int = 0, base: int = 138, grid: bool = True,
                   cells: int = 2) -> np.ndarray:
    """Бетонный пол/плитка тротуара: ровная база, тонкие швы, лёгкие пятна."""
    n = fbm(size, 4, 4, seed)
    v = base + (n - 0.5) * 22 + grain(size, 8, seed + 5, smooth=3)
    img = np.stack([v * 1.0, v * 0.995, v * 0.97], axis=-1)
    if grid:
        cell = max(8, size // cells)
        yy, xx = np.mgrid[0:size, 0:size]
        row = yy // cell
        # нижняя половина рядов смещена на полплитки — как настоящая брусчатка
        off = (row % 2) * (cell // 2)
        seam = (((xx + off) % cell) < 2) | ((yy % cell) < 2)
        img *= (1 - 0.17 * seam[..., None])
    return finish(img)


def concrete_wall(size: int = 256, seed: int = 0, base: int = 150) -> np.ndarray:
    """Штукатурка/бетонная стена: разводы, потёки, mild-пятна."""
    n = fbm(size, 3, 5, seed)
    v = base + (n - 0.5) * 22
    drips = np.clip(fbm(size, 48, 2, seed + 11) - 0.55, 0, 1) * 16
    img = np.stack([v + drips * 0.4, v + drips * 0.25, v + drips * 0.15], axis=-1)
    img += grain(size, 7, seed + 2, smooth=3)[..., None]
    return finish(img)


def plaster(size: int = 256, seed: int = 0, base: int = 196) -> np.ndarray:
    n = fbm(size, 5, 4, seed)
    v = base + (n - 0.5) * 18 + grain(size, 6, seed + 9, smooth=3)
    img = np.stack([v, v * 0.985, v * 0.95], axis=-1)
    return finish(img)


def brick(size: int = 256, seed: int = 0, rows: int = 8, color=(148, 78, 62)) -> np.ndarray:
    """Кирпичная кладка со швами; ряды со смещением."""
    h, w = size, size
    img = np.zeros((h, w, 3), np.float32)
    img[:] = np.array([168, 164, 158], np.float32)                 # раствор
    rh = h / rows
    bw = w / 4
    rng = _rng(seed)
    for r in range(rows):
        off = (bw / 2) if r % 2 else 0
        y0, y1 = int(r * rh) + 2, int((r + 1) * rh) - 2
        if y1 <= y0:
            continue
        for i in range(-1, 5):
            x0 = int(i * bw + off) + 2
            x1 = int(i * bw + off + bw) - 2
            if x1 <= x0:
                continue
            j = rng.uniform(-0.16, 0.16)
            c = np.array(color, np.float32) * (1 + j)
            img[y0:y1, max(0, x0):min(w, x1)] = c
    n = fbm(size, 8, 4, seed + 4)
    img *= (0.82 + 0.34 * n)[..., None]
    img += grain(size, 8, seed + 6, smooth=2)[..., None]
    return finish(img)


def tiles(size: int = 256, seed: int = 0, count: int = 4, base=(178, 176, 170)) -> np.ndarray:
    """Кафель/напольная плитка: ровные плитки, тонкая затирка, без «дырок»."""
    cell = max(8, size // count)
    yy, xx = np.mgrid[0:size, 0:size]
    rng = _rng(seed)
    tile_id = (yy // cell) * (size // cell + 1) + (xx // cell)
    jitter = rng.uniform(-0.045, 0.045, size * size + size).astype(np.float32)
    img = np.array(base, np.float32)[None, None, :] * (1.0 + jitter[tile_id])[..., None]
    grout = ((xx % cell) < 2) | ((yy % cell) < 2)
    img *= (1 - 0.24 * grout[..., None])
    img *= (0.96 + 0.08 * fbm(size, 8, 3, seed + 2))[..., None]
    return finish(img)


def wood_planks(size: int = 256, seed: int = 0, base=(122, 84, 52), planks: int = 5) -> np.ndarray:
    img = np.zeros((size, size, 3), np.float32)
    img[:] = np.array(base, np.float32)
    n = fbm(size, 64, 3, seed)                       # волокна — длинные по X
    v = 1 + (n - 0.5) * 0.28
    img *= v[..., None]
    pw = size / planks
    yy, _ = np.mgrid[0:size, 0:size]
    seam = (yy % pw < 2).astype(np.float32)
    img *= (1 - 0.3 * seam[..., None])
    img += grain(size, 6, seed + 4, smooth=3)[..., None]
    return finish(img)


def gravel(size: int = 256, seed: int = 0, base: int = 128) -> np.ndarray:
    """Гравий/щебень: среднечастотные «камни», чтобы не рассыпаться в DXT1."""
    a = fbm(size, 24, 3, seed)
    b = fbm(size, 48, 2, seed + 13)
    stone = np.clip((a - 0.45) * 3.2, 0, 1)
    v = base + stone * 34 + (b - 0.5) * 18 + grain(size, 10, seed + 5, smooth=2)
    img = np.stack([v * 1.01, v, v * 0.95], axis=-1)
    return finish(img)


def roof_shingles(size: int = 256, seed: int = 0, base=(96, 92, 90)) -> np.ndarray:
    img = np.zeros((size, size, 3), np.float32)
    rows, cols = 8, 8
    rh, cw = size / rows, size / cols
    rng = _rng(seed)
    for r in range(rows):
        for c in range(cols):
            off = (cw / 2) if r % 2 else 0
            x0 = int(c * cw + off) % size
            y0, y1 = int(r * rh) + 1, int((r + 1) * rh) - 1
            col = np.array(base, np.float32) * float(rng.uniform(0.86, 1.14))
            img[y0:y1, x0:min(size, x0 + int(cw) - 2)] = col
            if x0 + cw > size:
                img[y0:y1, 0:int(x0 + cw - size) - 2] = col
    n = fbm(size, 12, 3, seed + 3)
    img *= (0.86 + 0.28 * n)[..., None]
    return finish(img)


def metal_plate(size: int = 256, seed: int = 0, base: int = 118) -> np.ndarray:
    """Технический пол/обшивка: полосы + заклёпки."""
    x, y = _coords(size)
    v = np.full((size, size), base, np.float32)
    stripe = np.sin((x * 0.35 + y * 0.05)) * 5
    v += stripe + fbm(size, 8, 3, seed) * 14 - 7
    img = np.stack([v * 0.99, v, v * 1.03], axis=-1)
    cell = size // 4
    yy, xx = np.mgrid[0:size, 0:size]
    riv = (((xx - cell // 2) % cell) ** 2 + ((yy - cell // 2) % cell) ** 2) < 12
    img[riv] *= 0.72
    img += grain(size, 6, seed + 6, smooth=3)[..., None]
    return finish(img)


def glass_facade(size: int = 256, seed: int = 0, dark=(26, 34, 44),
                 frame=(120, 122, 126), cols: int = 4, rows: int = 4) -> np.ndarray:
    """Фасад офисного здания: тёмные стекла + рамы. Непрозрачный — важно для
    правил: ничего сквозного/просматриваемого."""
    img = np.zeros((size, size, 3), np.float32)
    img[:] = np.array(frame, np.float32)
    cw, ch = size / cols, size / rows
    rng = _rng(seed)
    for i in range(rows):
        for j in range(cols):
            m = float(rng.uniform(0.8, 1.25))
            col = np.array(dark, np.float32) * m
            y0, x0 = int(i * ch) + 3, int(j * cw) + 3
            y1, x1 = int((i + 1) * ch) - 3, int((j + 1) * cw) - 3
            g = np.linspace(0.7, 1.35, x1 - x0)[None, :] * np.ones((y1 - y0, 1))
            img[y0:y1, x0:x1] = col[None, None, :] * g[..., None]
    return finish(img)


def painted_wall(size: int = 256, seed: int = 0, base=(168, 158, 140)) -> np.ndarray:
    n = fbm(size, 4, 4, seed)
    img = np.array(base, np.float32)[None, None, :] * (0.92 + 0.16 * n)[..., None]
    img += grain(size, 5, seed + 2, smooth=4)[..., None]
    return finish(img)


def grass_ground(size: int = 256, seed: int = 0, base=(78, 104, 54)) -> np.ndarray:
    n = fbm(size, 16, 4, seed)
    img = np.array(base, np.float32)[None, None, :] * (0.8 + 0.45 * n)[..., None]
    img += grain(size, 9, seed + 1, smooth=2)[..., None]
    return finish(img)


def sand_dirt(size: int = 256, seed: int = 0, base=(168, 150, 118)) -> np.ndarray:
    n = fbm(size, 10, 4, seed)
    img = np.array(base, np.float32)[None, None, :] * (0.88 + 0.26 * n)[..., None]
    img += grain(size, 8, seed + 4, smooth=2)[..., None]
    return finish(img)


def rock(size: int = 256, seed: int = 0, base: int = 118) -> np.ndarray:
    a = fbm(size, 6, 5, seed)
    ridge = np.abs(a - 0.5) * 2
    v = base + (a - 0.5) * 44 - ridge * 18 + grain(size, 8, seed + 7, smooth=2)
    img = np.stack([v * 1.0, v * 0.99, v * 0.96], axis=-1)
    return finish(img)


def chainlink(size: int = 256, seed: int = 0) -> np.ndarray:
    """Сетка-рабица. Прозрачность минимальная и аккуратная — DXT5."""
    img = np.full((size, size, 3), 40.0, np.float32)
    alpha = np.zeros((size, size), np.float32)
    cell = size / 8
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    d1 = np.abs(((x + y) % (cell * 2)) - cell) / np.sqrt(2)
    d2 = np.abs(((x - y + size) % (cell * 2)) - cell) / np.sqrt(2)
    wire = (d1 < 2.2) | (d2 < 2.2)
    img[wire] = np.array([128, 130, 134], np.float32)
    alpha[wire] = 255
    out = np.concatenate([img, alpha[..., None]], axis=-1).astype(np.uint8)
    return out


def tarps(size: int = 256, seed: int = 0, base=(92, 108, 84)) -> np.ndarray:
    n = fbm(size, 8, 4, seed)
    img = np.array(base, np.float32)[None, None, :] * (0.85 + 0.3 * n)[..., None]
    yy, _ = np.mgrid[0:size, 0:size]
    seam = (yy % (size // 4) < 2).astype(np.float32)
    img *= (1 - 0.22 * seam[..., None])
    return finish(img)


def _draw_cracks(img: np.ndarray, seed: int, strength: float = 1.0) -> np.ndarray:
    """Несколько «живых» трещин, нарисованных Pillow — читаются как асфальт, а не шум."""
    if Image is None:                                   # pragma: no cover
        return img
    size = img.shape[0]
    pil = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(pil)
    rng = _rng(seed)
    for k in range(3):
        x = float(rng.integers(0, size))
        y = float(rng.integers(0, size))
        ang = rng.uniform(0, np.pi * 2)
        pts = [(x, y)]
        for _ in range(24):
            ang += rng.uniform(-0.5, 0.5)
            x += np.cos(ang) * size * 0.045
            y += np.sin(ang) * size * 0.045
            pts.append((x, y))
        dr.line(pts, fill=(58, 58, 60), width=2)
    out = np.asarray(pil, np.float32)
    return out * strength + img * (1 - strength)




# ------------------------------------------------- скины персонажей и транспорт
#
# Для рескинов «личных» моделей (форма, куртки, салоны, кузова) важна не только
# экономия, но и то, чтобы читаемый силуэт/цвет не изменился: правила сервера
# запрещают давать себе визуальное преимущество текстурой. Поэтому генераторы
# ниже дают низкочастотные паттерны — они ровно так же выглядят издалека, но
# весят в разы меньше оригинала.

def _weave(size: int, pitch: int = 6, seed: int = 0, strength: float = 0.10) -> np.ndarray:
    """Тканое плетение: взаимные теневые полосы основы и утка."""
    yy, xx = np.mgrid[0:size, 0:size]
    over = ((xx // pitch) + (yy // pitch)) % 2
    w = 1.0 + strength * (over * 2 - 1)
    w = w * (1 + 0.5 * strength * np.sin(xx * np.pi / max(2, pitch / 2)))
    w = w * (1 + 0.5 * strength * np.sin(yy * np.pi / max(2, pitch / 2)))
    w += grain(size, strength * 0.35, seed + 3, smooth=2) * 0.6
    return w.astype(np.float32)


def uniform_cloth(size: int = 256, seed: int = 0, base=(58, 74, 96), pitch: int = 8,
                  seam: bool = True) -> np.ndarray:
    """Тёмная служебная ткань (форма ЧОП/полиции/медиков) с подгибом и строчкой."""
    c = np.array(base, np.float32)
    img = c[None, None, :] * _weave(size, pitch, seed)[..., None]
    img *= (0.9 + 0.2 * fbm(size, 3, 3, seed + 7))[..., None]
    if seam:
        yy, xx = np.mgrid[0:size, 0:size]
        line = (np.abs(yy - size * 0.5 - 6 * np.sin(xx / size * np.pi * 2)) < 2)
        img = img * (1 - 0.22 * line[..., None]) + np.array([1, 1, 1], np.float32) * (line[..., None] * 14)
    return finish(img)


def denim(size: int = 256, seed: int = 0, base=(64, 84, 118), pitch: int = 5) -> np.ndarray:
    """Джинса: диагональный саржевый рубчик."""
    yy, xx = np.mgrid[0:size, 0:size]
    twill = 0.5 + 0.5 * np.sin((xx + yy) * np.pi / pitch)
    c = np.array(base, np.float32)[None, None, :]
    img = c * (0.86 + 0.28 * twill[..., None])
    img *= (0.92 + 0.16 * fbm(size, 4, 4, seed + 4))[..., None]
    return finish(img)


def leather(size: int = 256, seed: int = 0, base=(52, 42, 38), cells: int = 46) -> np.ndarray:
    """Кожа: мягкая «галька» вместо микрорельефа (нормал-мапы мы всё равно режем)."""
    n = fbm(size, cells, 3, seed, gain=0.6)
    c = np.array(base, np.float32)[None, None, :]
    img = c * (0.78 + 0.44 * n[..., None])
    img *= _weave(size, 11, seed + 9, 0.05)[..., None]
    return finish(img)


def camo(size: int = 256, seed: int = 0, base=(118, 112, 92),
         blotches=((96, 92, 70), (70, 74, 58), (140, 128, 104))) -> np.ndarray:
    """Пятнистый камуфляж. Пятна крупные — 256 px и DXT1 читаются без «каши»."""
    img = np.array(base, np.float32)[None, None, :] * np.ones((size, size, 1), np.float32)
    for i, col in enumerate(blotches):
        m = fbm(size, 5 + i * 2, 4, seed + 31 * i)
        t = 0.58 + 0.05 * i
        mask = np.clip((m - t) / (1 - t), 0, 1)[..., None] ** 1.4
        img = img * (1 - mask) + np.array(col, np.float32)[None, None, :] * mask
    img *= (0.9 + 0.2 * fbm(size, 12, 2, seed + 5))[..., None]
    return finish(img)


def car_paint(size: int = 256, seed: int = 0, base=(150, 24, 24), flake: bool = True,
              panel: bool = True) -> np.ndarray:
    """Кузовной лак с металмиком; panel adds зазоры кузовных деталей."""
    c = np.array(base, np.float32)
    img = c[None, None, :] * (0.9 + 0.12 * fbm(size, 2, 3, seed))[..., None]
    if flake:
        img *= (1 + 0.035 * grain(size, 1.0, seed + 12, smooth=2))[..., None]
    if panel:
        yy, xx = np.mgrid[0:size, 0:size]
        gap = ((xx % (size // 2)) < 3) | (((yy + size // 3) % (size // 2)) < 3)
        img *= (1 - 0.3 * gap[..., None])
    return finish(img)


def brushed_metal(size: int = 256, seed: int = 0, base=(150, 152, 156)) -> np.ndarray:
    """Шлифованный металл: тяга в одну сторону — идеально для дисков/накладок."""
    yy, xx = np.mgrid[0:size, 0:size]
    streak = 0.5 + 0.5 * np.sin(xx * 0.9 + fbm(size, 6, 3, seed) * 6)
    c = np.array(base, np.float32)[None, None, :]
    img = c * (0.88 + 0.22 * streak[..., None]) * (0.96 + 0.08 * fbm(size, 3, 3, seed + 2))[..., None]
    return finish(img)


def carbon_fibre(size: int = 256, seed: int = 0, pitch: int = 16, base=(38, 38, 42)) -> np.ndarray:
    """Карбон: диагональная «шахматка» — на 256 px остаётся читаемой и в DXT1."""
    yy, xx = np.mgrid[0:size, 0:size]
    cell = size // pitch
    blk = (yy // cell + xx // cell) % 2
    inside = (((xx % cell) * cell + (yy % cell)) % (2 * cell) < cell)
    g = (0.5 + 0.5 * inside) * (0.72 + 0.28 * blk)
    c = np.array(base, np.float32)[None, None, :]
    img = c * (0.55 + 0.9 * g[..., None])
    return finish(img)


def tire_tread(size: int = 256, seed: int = 0, base=(38, 38, 40), blocks: int = 8) -> np.ndarray:
    """Резина протектора — крупные ламели вместо тысяч полигонов."""
    yy, xx = np.mgrid[0:size, 0:size]
    cell = size // blocks
    checker = ((xx // cell) + (yy // cell)) % 2
    groove = ((xx % cell) < 3) | ((yy % cell) < 3)
    v = np.array(base, np.float32)[None, None, :] * (0.85 + 0.3 * checker)[..., None]
    img = v
    img *= (1 - 0.35 * groove[..., None])
    img *= (0.95 + 0.1 * fbm(size, 8, 3, seed + 3))[..., None]
    return finish(img)


def upholstery(size: int = 256, seed: int = 0, base=(66, 60, 58), cells: int = 6) -> np.ndarray:
    """Автомобильное сиденье/салон: стёжка ромбом, мягкая база."""
    yy, xx = np.mgrid[0:size, 0:size]
    cell = size // cells
    d = np.minimum((xx % cell), (yy % cell))
    quilt = 0.5 + 0.5 * np.cos((xx + yy) * np.pi / cell) * 0.5 + \
            0.5 * np.cos((xx - yy) * np.pi / cell) * 0.5
    c = np.array(base, np.float32)[None, None, :]
    img = c * (0.85 + 0.3 * np.clip(quilt, 0, 1)[..., None])
    stitch = (np.abs(((xx + yy) % cell) - cell // 2) < 1) | (np.abs(((xx - yy) % cell)) < 1)
    img *= (1 - 0.18 * stitch[..., None])
    img *= _weave(size, 7, seed + 4, 0.06)[..., None]
    return finish(img)


GENERATORS = {
    "asphalt": asphalt,
    "concrete_floor": concrete_floor,
    "concrete_wall": concrete_wall,
    "plaster": plaster,
    "painted_wall": painted_wall,
    "brick": brick,
    "tiles": tiles,
    "wood_planks": wood_planks,
    "gravel": gravel,
    "roof_shingles": roof_shingles,
    "metal_plate": metal_plate,
    "glass_facade": glass_facade,
    "grass_ground": grass_ground,
    "sand_dirt": sand_dirt,
    "rock": rock,
    "chainlink": chainlink,
    "tarps": tarps,
    "uniform_cloth": uniform_cloth,
    "denim": denim,
    "leather": leather,
    "camo": camo,
    "car_paint": car_paint,
    "brushed_metal": brushed_metal,
    "carbon_fibre": carbon_fibre,
    "tire_tread": tire_tread,
    "upholstery": upholstery,
}


def generate(kind: str, size: int = 256, seed: int = 0, **params) -> np.ndarray:
    try:
        fn = GENERATORS[kind]
    except KeyError:
        raise KeyError(f"неизвестный генератор '{kind}'. Есть: {', '.join(sorted(GENERATORS))}")
    return fn(size=size, seed=seed, **params)
