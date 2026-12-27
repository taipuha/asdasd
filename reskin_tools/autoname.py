"""bsp_report.json -> манифест рескина, собранный ровно под твою карту.

    python -m reskin_tools.scan_bsp gm_falls_city.bsp --json bsp_report.json
    python -m reskin_tools.autoname bsp_report.json -o reskin_tools/manifest_map.json
    python -m reskin_tools.build_pack reskin_tools/manifest_map.json -o falls_fps_pack/materials

Правила отбора:
  * имя материала сопоставляется генератору по ключевым словам (scan_bsp.CLASSIFY);
  * вывески/декори/спрайты/служебные текстуры (tools, nodraw, clip, sky, overlay,
    sign, screen, logo) НЕ перекрываются: во-первых они не дают FPS, во-вторых
    менять читаемость вывесок и опознавательных знаков — это уже вопрос правил RP.
"""

from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

from .scan_bsp import CLASSIFY, classify

SKIP_RE = re.compile(
    r"(^|/)(tools|nodraw|clip|sky|skybox|overlay|overlays|sign|signs|decal|light|glow|"
    r"sprite|spr|hud|ui|vgui|screen|tv|monitor|logo|numbers|text|letter|detail|blend_mask)",
    re.I,
)

# размер по типу: то, что занимает экран часто (дороги/стены) — 256, мелочь — 128
SIZE_BY_GEN = {
    "asphalt": 256, "concrete_floor": 256, "concrete_wall": 256, "plaster": 256,
    "painted_wall": 128, "brick": 256, "tiles": 256, "wood_planks": 256,
    "metal_plate": 256, "glass_facade": 256, "roof_shingles": 256, "gravel": 256,
    "sand_dirt": 256, "grass_ground": 256, "rock": 256, "chainlink": 128, "tarps": 128,
}

# материалы с альфа-каналом выгоднее держать в DXT5 — сетки, заборы, тенты
ALPHA_GENS = {"chainlink", "tarps"}

SURFACE_BY_GEN = {
    "asphalt": "asphalt", "concrete_floor": "concrete", "concrete_wall": "concrete",
    "plaster": "plaster", "painted_wall": "plaster", "brick": "brick", "tiles": "tile",
    "wood_planks": "wood", "metal_plate": "metal", "glass_facade": "glass",
    "roof_shingles": "wood", "gravel": "gravel", "sand_dirt": "sand",
    "grass_ground": "grass", "rock": "stone", "chainlink": "chain", "tarps": "wood",
}


def should_skip(name: str, include_blend: bool) -> bool:
    low = name.lower()
    if SKIP_RE.search(low):
        return True
    if not include_blend and "blend" in low:
        return True
    return False


def build_manifest(report: dict, *, max_per_group: int = 24, include_blend: bool = False,
                   seed: int = 1337, size_override: int | None = None) -> dict:
    groups: dict[str, list[str]] = defaultdict(list)
    skipped = []
    for name in report["textures"]:
        if should_skip(name, include_blend):
            skipped.append(name)
            continue
        groups[classify(name)].append(name)

    textures = []
    for gen, names in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        names = sorted(names)[:max_per_group]
        size = size_override or SIZE_BY_GEN.get(gen, 256)
        fmt = "DXT5" if gen in ALPHA_GENS else "DXT1"
        short = gen
        textures.append({
            "name": f"falls/{short}",
            "gen": gen,
            "size": size,
            "format": fmt,
            "seed": seed + len(textures),
            "params": {},
            "overrides": [
                {"material": n,
                 "kind": "model" if n.lower().startswith(("models/", "props/")) else "world",
                 "surfaceprop": SURFACE_BY_GEN.get(gen, "default")}
                for n in names
            ],
        })

    return {
        "pack": f"FALLS RP — FPS-рескин ({report.get('map', 'map')})",
        "version": "1.0.0",
        "note": f"Сгенерировано autoname.py из {report.get('map')}: текстур в карте "
                f"{report.get('texture_count')}, пропущено служебных/вывесок: {len(skipped)}.",
        "reskin_dir": "falls",
        "defaults": {"size": 256, "format": "DXT1"},
        "textures": textures,
        "_skipped": skipped,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="bsp_report.json -> манифест рескина")
    ap.add_argument("report", help="JSON из scan_bsp.py")
    ap.add_argument("-o", "--out", default="reskin_tools/manifest_map.json")
    ap.add_argument("--max-per-group", type=int, default=24)
    ap.add_argument("--size", type=int, default=None, help="принудительный размер всех текстур")
    ap.add_argument("--include-blend", action="store_true",
                    help="перекрывать и blend-материалы (сильнее FPS, слабее переходы)")
    args = ap.parse_args(argv)

    report = json.loads(Path(args.report).read_text(encoding="utf-8"))
    manifest = build_manifest(report, max_per_group=args.max_per_group,
                              include_blend=args.include_blend, size_override=args.size)
    Path(args.out).write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Генераторов: {len(manifest['textures'])},  перекрываемых материалов: "
          f"{sum(len(t['overrides']) for t in manifest['textures'])},  пропущено имён: "
          f"{len(manifest['_skipped'])}")
    for t in manifest["textures"]:
        print(f"  {t['gen']:16s} {t['size']}px {t['format']:5s} → {len(t['overrides'])} материалов")
    print(f"\nманифест → {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
