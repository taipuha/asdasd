#!/usr/bin/env python3
"""
make_flat_vtf.py -- генератор плоских (flat) VTF-текстур для ODRP Clean FPS.

Что делает:
  * создаёт набор монохромных Diffuse/Albedo-текстур 64x64 (и 128x128 для "hero"-поверхностей)
  * сжимает в DXT1 (без альфа-канала) / DXT5 (с альфа-каналом)
  * строит полную mipmap-цепочку (устраняет шум/алиасинг на дистанции)
  * пишет сопровождающий .vmt с LightmappedGeneric и всеми тяжёлыми фичами выключенными

Зависимости: Pillow (pip install pillow). Больше ничего -- VTF пишется нашим
модулем vtflib_min.py, без VTFEdit и без стороннего ПО.

Запуск:
    python3 make_flat_vtf.py                 # полный набор 64x64 + hero 128x128
    python3 make_flat_vtf.py --size 64       # только 64x64
    python3 make_flat_vtf.py --size 128      # только 128x128
    python3 make_flat_vtf.py --out DIR       # куда писать
"""

from __future__ import annotations

import argparse
import math
import os
import random
import sys
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vtflib_min as V  # noqa: E402

# --------------------------------------------------------------------------
# Палитра "Matte Tactical & Clean"
# --------------------------------------------------------------------------
# Все значения -- sRGB 0..255. Подобраны так, чтобы:
#   * не было насыщенных/неоновых цветов (никаких $selfillum и ярких заливок);
#   * силуэт цели считывался за счёт контраста с окружением, а не за счёт свечения;
#   * светлые и тёмные зоны карты сохраняли привычный тон (без вымывания карты).
SURFACES: Dict[str, Tuple[int, int, int]] = {
    # Поверхности
    "asphalt":         (58, 60, 63),
    "asphalt_dark":    (44, 46, 49),
    "concrete":        (126, 128, 130),
    "concrete_light":  (156, 156, 153),
    "sidewalk":        (120, 122, 124),
    "brick":           (112, 74, 62),
    "brick_red":       (122, 78, 66),
    "metal":           (96, 100, 106),
    "metal_dark":      (62, 66, 72),
    "roof":            (70, 72, 76),
    "tile":            (140, 142, 144),
    "plaster":         (150, 146, 138),
    "wood":            (104, 82, 60),
    # Земля и листва
    "dirt":            (96, 82, 66),
    "grass":           (74, 96, 58),
    "gravel":          (112, 108, 102),
    "sand":            (150, 136, 104),
    "rock":            (104, 102, 98),
}

# "Hero"-поверхности, которым имеет смысл отдать 128x128 (крупные плоскости пола/стен).
HERO: Tuple[str, ...] = ("asphalt", "concrete", "brick", "metal")

# Фракции (для рескина моделей игроков -- см. vmt_optimize.py и pm_matte.vmt)
FACTIONS: Dict[str, Dict[str, Tuple[int, int, int]]] = {
    "government": {  # Гос. структуры / полиция
        "primary": (46, 58, 72),
        "secondary": (90, 107, 124),
        "accent": (30, 38, 48),
    },
    "criminal": {    # Криминал
        "primary": (42, 42, 46),
        "secondary": (107, 47, 47),
        "accent": (74, 74, 60),
    },
    "civilian": {    # Гражданские
        "primary": (110, 106, 98),
        "secondary": (138, 129, 114),
        "accent": (78, 107, 107),
    },
}

GLASS: Tuple[int, int, int] = (70, 84, 92)
LEAF: Tuple[int, int, int] = (58, 84, 48)


# --------------------------------------------------------------------------
def _levels(width: int, height: int) -> List[Tuple[int, int]]:
    out: List[Tuple[int, int]] = []
    lvl = 0
    while True:
        w = max(width >> lvl, 1)
        h = max(height >> lvl, 1)
        out.append((w, h))
        if w == 1 and h == 1:
            return out
        lvl += 1


def _encode_chain(img: Image.Image, fmt: int) -> List[bytearray]:
    """Кодирует все mip-уровни (от крупного к мелкому)."""
    chain: List[bytearray] = []
    w, h = img.size
    for (lw, lh) in _levels(w, h):
        mip = img if (lw == w and lh == h) else img.resize((lw, lh), Image.BOX)
        raw = bytearray(mip.tobytes())
        if fmt == V.Format.DXT1:
            chain.append(V.encode_dxt1(lw, lh, raw))
        else:
            chain.append(V.encode_dxt5(lw, lh, raw, alpha_threshold=128))
    return chain


def _flat_image(size: int, color: Tuple[int, int, int], noise: int = 0,
                seed: int = 0) -> Image.Image:
    """Плоский цвет с опциональным минимальным шумом (для стекла/листвы)."""
    rng = random.Random(seed)
    img = Image.new("RGBA", (size, size), color + (255,))
    if noise:
        px = img.load()
        for y in range(size):
            for x in range(size):
                d = rng.randint(-noise, noise)
                r, g, b, a = px[x, y]
                px[x, y] = (max(0, min(255, r + d)),
                            max(0, min(255, g + d)),
                            max(0, min(255, b + d)), a)
    return img


def _glass_image(size: int) -> Image.Image:
    """Матовое стекло: почти плоский сине-серый с едва заметными вертикальными
    разводами и лёгким затемнением к нижней кромке. Альфа = 255 (НЕ прозрачное)."""
    img = Image.new("RGBA", (size, size), GLASS + (255,))
    px = img.load()
    for y in range(size):
        for x in range(size):
            streak = int(6.0 * math.sin(x * 0.7))
            edge = -int(10.0 * (y / max(size - 1, 1)))
            d = streak + edge
            r, g, b, a = px[x, y]
            px[x, y] = (max(0, min(255, r + d)),
                        max(0, min(255, g + d)),
                        max(0, min(255, b + d)), a)
    return img


def _leaf_image(size: int) -> Image.Image:
    """Процедурный спрайт листвы с альфа-каналом (для $alphatest, не $translucent)."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    dr = ImageDraw.Draw(img)
    rng = random.Random(7)
    cx = cy = size / 2.0
    for _ in range(26):
        ang = rng.uniform(0, math.pi)
        dist = rng.uniform(0, size * 0.34)
        x = cx + math.cos(ang) * dist
        y = cy + math.sin(ang) * dist * 0.85
        rx = rng.uniform(size * 0.05, size * 0.13)
        ry = rx * rng.uniform(0.45, 0.8)
        shade = rng.randint(-16, 16)
        col = (max(0, min(255, LEAF[0] + shade)),
               max(0, min(255, LEAF[1] + shade)),
               max(0, min(255, LEAF[2] + shade)), 255)
        dr.ellipse([x - rx, y - ry, x + rx, y + ry], fill=col)
    return img


# --------------------------------------------------------------------------
VMT_FLAT = '''"LightmappedGeneric"
{
\t"$basetexture" "odrp_clean/flat/__NAME__"
\t"$surfaceprop" "__SURF__"
\t"$color2" "[1 1 1]"
\t"$translucent" "0"
\t"$alpha" "1"
\t"$alphatest" "0"
\t"$selfillum" "0"
\t"$selfillumtint" "[0 0 0]"
\t"$envmap" ""
\t"$envmaptint" "[0 0 0]"
\t"$bumpmap" ""
\t"$phong" "0"
\t"$rimlight" "0"
}
'''

SURFPROP = {
    "metal": "Metal", "metal_dark": "Metal", "roof": "Metal",
    "asphalt": "Concrete", "asphalt_dark": "Concrete", "concrete": "Concrete",
    "concrete_light": "Concrete", "sidewalk": "Concrete", "gravel": "Concrete",
    "brick": "Brick", "brick_red": "Brick", "plaster": "Concrete",
    "tile": "Ceramic", "wood": "Wood", "dirt": "Dirt", "grass": "Dirt",
    "sand": "Sand", "rock": "Rock",
}


def build(out_dir: str, sizes: List[int]) -> None:
    flat_dir = os.path.join(out_dir, "materials", "odrp_clean", "flat")
    glass_dir = os.path.join(out_dir, "materials", "odrp_clean", "glass")
    fol_dir = os.path.join(out_dir, "materials", "odrp_clean", "foliage")
    for d in (flat_dir, glass_dir, fol_dir):
        os.makedirs(d, exist_ok=True)

    written: List[str] = []
    for size in sizes:
        suffix = "" if size == 64 else "_%d" % size
        for name, color in SURFACES.items():
            if suffix and name not in HERO:
                continue
            vtf = os.path.join(flat_dir, "%s%s.vtf" % (name, suffix))
            img = _flat_image(size, color)
            V.write_vtf(vtf, size, size, V.Format.DXT1, _encode_chain(img, V.Format.DXT1))
            vmt = os.path.join(flat_dir, "%s%s.vmt" % (name, suffix))
            with open(vmt, "w", encoding="ascii") as fh:
                fh.write(VMT_FLAT
                         .replace("__NAME__", "odrp_clean/flat/%s%s" % (name, suffix))
                         .replace("__SURF__", SURFPROP.get(name, "Concrete")))
            written.append(os.path.relpath(vtf, out_dir))
            written.append(os.path.relpath(vmt, out_dir))

    # --- стекло (непрозрачное, без $envmap) ---------------------------------
    for size in sizes:
        suffix = "" if size == 64 else "_%d" % size
        vtf = os.path.join(glass_dir, "glass_clean%s.vtf" % suffix)
        V.write_vtf(vtf, size, size, V.Format.DXT1,
                    _encode_chain(_glass_image(size), V.Format.DXT1))
        vmt = os.path.join(glass_dir, "glass_clean%s.vmt" % suffix)
        with open(vmt, "w", encoding="ascii") as fh:
            fh.write('''"LightmappedGeneric"
{
\t"$basetexture" "odrp_clean/glass/glass_clean%s"
\t"$surfaceprop" "Glass"
\t"$color2" "[1 1 1]"
\t"$translucent" "0"
\t"$alpha" "1"
\t"$alphatest" "0"
\t"$selfillum" "0"
\t"$selfillumtint" "[0 0 0]"
\t"$envmap" ""
\t"$envmaptint" "[0 0 0]"
\t"$bumpmap" ""
\t"$phong" "0"
\t"$rimlight" "0"
}
''' % suffix)
        written.append(os.path.relpath(vtf, out_dir))
        written.append(os.path.relpath(vmt, out_dir))

    # --- листва ($alphatest, без $translucent) ------------------------------
    for size in sizes:
        suffix = "" if size == 64 else "_%d" % size
        vtf = os.path.join(fol_dir, "leaf_clean%s.vtf" % suffix)
        V.write_vtf(vtf, size, size, V.Format.DXT5,
                    _encode_chain(_leaf_image(size), V.Format.DXT5))
        vmt = os.path.join(fol_dir, "leaf_clean%s.vmt" % suffix)
        with open(vmt, "w", encoding="ascii") as fh:
            fh.write('''"VertexLitGeneric"
{
\t"$basetexture" "odrp_clean/foliage/leaf_clean%s"
\t"$surfaceprop" "Wood"
\t"$halflambert" "1"
\t"$nocull" "1"
\t"$alphatest" "1"
\t"$alpha" "1"
\t"$translucent" "0"
\t"$selfillum" "0"
\t"$selfillumtint" "[0 0 0]"
\t"$envmap" ""
\t"$envmaptint" "[0 0 0]"
\t"$bumpmap" ""
\t"$phong" "0"
\t"$rimlight" "0"
}
''' % suffix)
        written.append(os.path.relpath(vtf, out_dir))
        written.append(os.path.relpath(vmt, out_dir))

    total = 0
    for rel in written:
        total += os.path.getsize(os.path.join(out_dir, rel))
    print("Сгенерировано файлов: %d" % len(written))
    print("Суммарный объём: %.1f KB" % (total / 1024.0))
    for rel in written:
        print("  " + rel)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    help="корень аддона (по умолчанию -- папка аддона)")
    ap.add_argument("--size", type=int, action="append", default=None,
                    choices=[64, 128],
                    help="генерировать только указанный размер (можно повторять)")
    args = ap.parse_args()
    build(args.out, args.size or [64, 128])
