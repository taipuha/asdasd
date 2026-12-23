"""Собственные бесшовные текстуры карты (генерируются кодом, без чужих исходников)."""
import os

import numpy as np
from PIL import Image

from vmflib import write_vtf

N = 512


def noise(rng, cells, amp):
    """Плавный бесшовный шум."""
    g = rng.random((cells, cells)).astype(np.float32)
    g = np.pad(g, ((0, 1), (0, 1)), 'wrap')
    t = np.linspace(0, cells, N, endpoint=False)
    i = t.astype(int)
    f = t - i
    f = f * f * (3 - 2 * f)
    a = g[i][:, i] * (1 - f) + g[i][:, i + 1] * f
    b = g[i + 1][:, i] * (1 - f) + g[i + 1][:, i + 1] * f
    return (a * (1 - f[:, None]) + b * f[:, None] - 0.5) * 2 * amp


def base(rng, col, fine=4, coarse=3):
    img = np.ones((N, N, 3), np.float32) * np.array(col, np.float32)
    n = noise(rng, 8, coarse) + noise(rng, 64, fine) + (rng.random((N, N)) - 0.5) * fine
    return img + n[..., None]


def paint(rng, col):
    return base(rng, col, 4, 4)


def panel(rng, col):
    """Фасадная панель со швами раз в 128 юнитов по горизонтали и 72 по вертикали."""
    img = base(rng, col, 6, 5)
    img[0:4] *= 0.72
    img[4:7] *= 1.08
    img[:, 0:4] *= 0.78
    img[288:291] *= 0.9
    return img


def siding(rng, col):
    """Горизонтальная обшивка доской (8 юнитов)."""
    img = base(rng, col, 6, 5)
    for k in range(16):
        y = k * 32
        img[y:y + 32] *= 1.0 + (rng.random() - 0.5) * 0.10
        img[y:y + 32] *= np.linspace(1.08, 0.94, 32)[:, None, None]
        img[y + 29:y + 32] *= 0.62
    img += noise(rng, 128, 5)[..., None]
    return img


def parquet(rng, col):
    img = base(rng, col, 5, 3)
    for r in range(8):
        y = r * 64
        off = int(rng.integers(0, N))
        for k in range(2):
            x = (off + k * 256) % N
            cols = np.arange(x, x + 256) % N
            img[np.ix_(range(y, y + 64), cols)] *= 1.0 + (rng.random() - 0.5) * 0.22
            img[y:y + 64, x:x + 2] *= 0.7
        img[y:y + 2] *= 0.7
    grain = np.repeat(noise(rng, 128, 9)[::8, :], 8, axis=0)
    return img + grain[..., None]


def tiles(rng, col, step):
    img = base(rng, col, 6, 5)
    for y in range(0, N, step):
        for x in range(0, N, step):
            img[y:y + step, x:x + step] *= 1.0 + (rng.random() - 0.5) * 0.08
        img[y:y + 3] *= 0.7
        img[:, y:y + 3] *= 0.7
    return img


def glass(rng):
    img = np.ones((64, 64, 3), np.float32) * np.array((120, 150, 170), np.float32)
    img *= np.linspace(1.12, 0.9, 64)[:, None, None]
    return img


TEXTURES = {
    'int_white': (lambda r: paint(r, (214, 212, 204)), 'plaster'),
    'int_warm': (lambda r: paint(r, (206, 196, 170)), 'plaster'),
    'ceiling': (lambda r: paint(r, (222, 222, 218)), 'plaster'),
    'parquet': (lambda r: parquet(r, (150, 108, 68)), 'wood'),
    'parquet_dark': (lambda r: parquet(r, (112, 80, 56)), 'wood'),
    'floor_tile': (lambda r: tiles(r, (168, 164, 154), 128), 'tile'),
    'hall_tile': (lambda r: tiles(r, (182, 170, 146), 256), 'tile'),
    'panel_white': (lambda r: panel(r, (208, 208, 202)), 'concrete'),
    'panel_orange': (lambda r: panel(r, (216, 122, 38)), 'concrete'),
    'siding_red': (lambda r: siding(r, (146, 66, 52)), 'wood'),
    'siding_slate': (lambda r: siding(r, (102, 128, 146)), 'wood'),
    'siding_beige': (lambda r: siding(r, (188, 164, 120)), 'wood'),
    'siding_white': (lambda r: siding(r, (204, 202, 192)), 'wood'),
    'siding_ochre': (lambda r: siding(r, (176, 124, 60)), 'wood'),
    'siding_blue': (lambda r: siding(r, (74, 104, 140)), 'wood'),
    'siding_green': (lambda r: siding(r, (98, 124, 86)), 'wood'),
    'siding_brown': (lambda r: siding(r, (120, 88, 62)), 'wood'),
    'glass': (glass, 'glass'),
}


def bake(outdir, folder):
    d = os.path.join(outdir, 'materials', folder)
    os.makedirs(d, exist_ok=True)
    for i, (name, (fn, surf)) in enumerate(sorted(TEXTURES.items())):
        rng = np.random.default_rng(1000 + i)
        img = np.clip(fn(rng), 0, 255).astype(np.uint8)
        write_vtf(os.path.join(d, name + '.vtf'), img)
        extra = '\t"$translucent" "1"\n\t"$alpha" "0.32"\n\t"$envmap" "env_cubemap"\n\t"$envmaptint" "[0.25 0.28 0.3]"\n' \
            if name == 'glass' else ''
        open(os.path.join(d, name + '.vmt'), 'w').write(
            '"LightmappedGeneric"\n{\n\t"$basetexture" "%s/%s"\n\t"$surfaceprop" "%s"\n%s}\n' % (folder, name, surf, extra))
