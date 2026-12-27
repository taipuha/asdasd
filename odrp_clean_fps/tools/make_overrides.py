#!/usr/bin/env python3
"""
make_overrides.py -- генератор override-материалов ODRP Clean FPS.

Идея: в Source/GMod файл в garrysmod/addons/<addon>/materials/<путь>.vmt заменяет
одноимённый материал из VPK/BSP/Workshop (папки addons монтируются последними и
имеют наивысший приоритет). Поэтому достаточно воспроизвести ОТНОСИТЕЛЬНЫЙ путь
оригинального материала и положить туда свой VMT с подменённым $basetexture.

Откуда взять список материалов и путь:
  1) mat_texture_list 1            -- список видимых за кадр текстур;
      клик по текстуре -> кнопка "Where Is" -> путь VTF/VMT + использующие VMT;
  2) mat_dumpmaterials             -- полный дамп загруженных материалов в консоль;
  3) whereis materials/<path>.vmt -- откуда конкретный файл.

Скрипт читает дамп (по умолчанию из файла) и на каждый материал строит override.

Запуск:
    python3 make_overrides.py --list materials.txt --out DIR
    python3 make_overrides.py --single "weapons/v_models/rifle/wood" --out DIR
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from typing import Dict, Iterable, List, Optional, Tuple

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vtflib_min as V  # noqa: E402
from make_flat_vtf import SURFACES, _flat_image, _encode_chain  # noqa: E402

# Чем заменяем $basetexture: выбираем ближайший плоский цвет по имени материала.
KEYWORD_MAP: List[Tuple[str, str]] = [
    # оружие и его части — всегда тёмный металл
    ("weapons/", "metal_dark"), ("v_models", "metal_dark"),
    ("w_models", "metal_dark"), ("ak47", "metal_dark"), ("m4", "metal_dark"),
    ("pistol", "metal_dark"), ("shotgun", "metal_dark"), ("sniper", "metal_dark"),
    ("smg", "metal_dark"), ("deagle", "metal_dark"), ("usp", "metal_dark"),
    ("glock", "metal_dark"), ("mp5", "metal_dark"), ("awp", "metal_dark"),
    ("metal", "metal"), ("gun", "metal_dark"), ("rifle", "metal_dark"),
    ("wood", "wood"), ("crate", "wood"), ("plank", "wood"),
    ("brick", "brick"), ("wall", "concrete"), ("concrete", "concrete"),
    ("floor", "tile"), ("tile", "tile"), ("road", "asphalt"),
    ("asphalt", "asphalt"), ("street", "asphalt"), ("sidewalk", "sidewalk"),
    ("glass", "glass"), ("window", "glass"), ("leaf", "leaf"),
    ("grass", "grass"), ("dirt", "dirt"), ("sand", "sand"), ("rock", "rock"),
    ("roof", "roof"), ("plaster", "plaster"), ("fabric", "plaster"),
]


def pick_surface(name: str) -> str:
    low = name.lower()
    for key, surf in KEYWORD_MAP:
        if key in low:
            return surf
    return "concrete"


# --------------------------------------------------------------------------
# VMT-шаблоны
# --------------------------------------------------------------------------
VMT_MODEL = '''"VertexLitGeneric"
{
\t"$basetexture" "odrp_clean/flat/{surf}"
\t"$model" "1"
\t"$halflambert" "1"
\t"$nocull" "0"
\t"$alphatest" "0"
\t"$translucent" "0"
\t"$selfillum" "0"
\t"$selfillumtint" "[0 0 0]"
\t"$envmap" ""
\t"$envmaptint" "[0 0 0]"
\t"$bumpmap" ""
\t"$phong" "0"
\t"$phongexponent" "0"
\t"$phongfresnelranges" "[0 0 0]"
\t"$rimlight" "0"
\t"$rimmask" "0"
\t"$detail" ""
\t"$detailscale" "0"
\t"$detailblendmode" "0"
\t"$detailblendfactor" "0"
}
'''

VMT_WORLD = '''"LightmappedGeneric"
{
\t"$basetexture" "odrp_clean/flat/{surf}"
\t"$surfaceprop" "{prop}"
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
\t"$detail" ""
\t"$detailscale" "0"
\t"$detailblendmode" "0"
\t"$detailblendfactor" "0"
}
'''

SURFPROP_BY_SURFACE = {
    "metal": "Metal", "metal_dark": "Metal", "roof": "Metal",
    "asphalt": "Concrete", "asphalt_dark": "Concrete", "concrete": "Concrete",
    "concrete_light": "Concrete", "sidewalk": "Concrete", "gravel": "Concrete",
    "brick": "Brick", "brick_red": "Brick", "plaster": "Concrete",
    "tile": "Ceramic", "wood": "Wood", "dirt": "Dirt", "grass": "Dirt",
    "sand": "Sand", "rock": "Rock", "glass": "Glass", "leaf": "Wood",
}


def is_model_material(path: str) -> bool:
    p = path.lower()
    return ("models/" in p) or p.startswith("models/")


def write_override(out_dir: str, rel_path: str, surf: Optional[str] = None,
                   template: Optional[str] = None) -> str:
    """Пишет materials/<rel_path>.vmt с подменённым $basetexture."""
    rel_path = rel_path.replace("\\", "/").strip()
    if rel_path.lower().endswith(".vmt"):
        rel_path = rel_path[:-4]
    surf = surf or pick_surface(rel_path)
    tpl = template or (VMT_MODEL if is_model_material(rel_path) else VMT_WORLD)
    vmt = (tpl.replace("{surf}", surf)
              .replace("{prop}", SURFPROP_BY_SURFACE.get(surf, "Concrete")))
    full = os.path.join(out_dir, "materials", rel_path + ".vmt")
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="ascii") as fh:
        fh.write(vmt)
    return os.path.relpath(full, out_dir)


def parse_dump(path: str) -> List[str]:
    """Вытаскивает пути материалов из дампа mat_dumpmaterials."""
    out: List[str] = []
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            m = re.search(
                r"(?:^|[\s\"'])(?:materials[/\\])?"
                r"([A-Za-z0-9_\-./\\]+\.vmt)\b", line, re.I)
            if m:
                p = m.group(1).replace("\\", "/")
                if p not in out:
                    out.append(p)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="корень аддона")
    ap.add_argument("--list", default=None, help="файл с дампом материалов")
    ap.add_argument("--single", action="append", default=[],
                    help="одиночный путь материала (можно повторять)")
    ap.add_argument("--surface", default=None, help="принудительно выбрать плоский цвет")
    ap.add_argument("--limit", type=int, default=4000,
                    help="максимум материалов (защита от раздувания аддона)")
    args = ap.parse_args()

    paths: List[str] = list(args.single)
    if args.list:
        paths.extend(parse_dump(args.list))
    seen = set()
    paths = [p for p in paths if not (p in seen or seen.add(p))]

    if len(paths) > args.limit:
        print("ВНИМАНИЕ: %d материалов, обрезаю до %d (--limit)" % (len(paths), args.limit))
        paths = paths[:args.limit]

    written = []
    for p in paths:
        written.append(write_override(args.out, p, surf=args.surface))

    total = sum(os.path.getsize(os.path.join(args.out, w)) for w in written)
    print("Override-материалов: %d, объём %.1f KB" % (len(written), total / 1024.0))


if __name__ == "__main__":
    main()
