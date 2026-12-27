"""Генерация ДЕМО-аддона «как обычно делают» — тяжёлые скины и машины.

Нужен для двух вещей:
  1) показать на цифрах, что делает lite_addon (до/после по байтам и по проходам);
  2) служить тестовой мишенью для reskin_tools.selftest.

    python -m reskin_tools.make_example_addon examples/heavy_mod
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import numpy as np

from . import texgen, vtf

HEAVY_VMT = '''"%shader%"
{
    "$basetexture" "%base%"
    "$bumpmap" "%base%_normal"
    "$normalmap" "1"
    "$phong" "1"
    "$phongboost" "1.4"
    "$phongexponent" "24"
    "$phongfresnelranges" "[[0.4 1 6]]"
    "$phongalbedotint" "1"
    "$envmap" "env_cubemap"
    "$envmaptint" "[0.35 0.35 0.4]"
    "$envmapcontrast" "1"
    "$envmapsaturation" "0.6"
    "$detail" "detail/detail_v1"
    "$detailblendmode" "0"
    "$detailblendscale" "0.08"
    "%extra%"
    "Proxies"
    {
        "TextureTransform"
        {
            "texturescale" "1"
        }
        "ModelSkin"
        {
            "skinvariablename" "$hdrbasetint"
            "count" "5"
            "0" "red [255 0 0 255]"
            "1" "blue [0 0 255 255]"
        }
    }
}
'''

LIST = [
    ("models/falls_cop/uniform", "uniform_cloth", 1024, "VertexLitGeneric", '"$rimlight" "1"'),
    ("models/falls_cop/vest", "tarps", 1024, "VertexLitGeneric", '"$selfillum" "0"'),
    ("models/falls_cop/leather", "leather", 512, "VertexLitGeneric", ""),
    ("models/falls_camo/pants", "camo", 1024, "VertexLitGeneric", ""),
    ("models/falls_camo/jacket", "denim", 512, "VertexLitGeneric", ""),
    ("vehicles/police_body", "car_paint", 2048, "VertexLitGeneric", '"$refract" "{ ... }"'),
    ("vehicles/police_disc", "brushed_metal", 1024, "VertexLitGeneric", ""),
    ("vehicles/police_tire", "tire_tread", 512, "VertexLitGeneric", ""),
    ("vehicles/police_interior", "upholstery", 1024, "VertexLitGeneric", ""),
    ("vehicles/taxi_carbon", "carbon_fibre", 512, "VertexLitGeneric", ""),
]


def build(out: Path, *, with_normals: bool = True) -> dict:
    if out.exists():
        shutil.rmtree(out)
    mat = out / "materials"
    total = 0
    for path, gen, size, shader, extra in LIST:
        img = texgen.generate(gen, size=size, seed=hash(path) % 9973 & 0xffff)
        # «тяжёлый» вариант: RGBA8888 без mip'ов и безThumbnail — как экспортируют из Photoshop
        p = mat / f"{path}.vtf"
        vtf.write_vtf(p, img, "RGBA8888")
        total += p.stat().st_size
        vmt_text = HEAVY_VMT.replace("%shader%", shader).replace("%base%", path).replace("%extra%", extra)
        (mat / f"{path}.vmt").parent.mkdir(parents=True, exist_ok=True)
        (mat / f"{path}.vmt").write_text(vmt_text, encoding="utf-8")
        if with_normals:   # вторая (нормальная) текстура — как в реальных скин-аддонах
            vtf.write_vtf(mat / f"{path}_normal.vtf", img, "RGBA8888")
            total += (mat / f"{path}_normal.vtf").stat().st_size
    (out / "addon.json").write_text(
        '{\n\t"title": "DEMO: тяжёлые скины/машины (для замера)",\n\t"type": "other",\n'
        '\t"tags": ["Roleplay", "Build"]\n}\n', encoding="utf-8")
    print(f"демо-аддон: {out}  ({total / 1024 / 1024:.2f} MiB текстур)")
    return {"bytes": total, "materials": len(LIST)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default="examples/heavy_mod")
    ap.add_argument("--no-normals", action="store_true", help="не плодить *_normal.vtf")
    args = ap.parse_args(argv)
    build(Path(args.out), with_normals=not args.no_normals)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
