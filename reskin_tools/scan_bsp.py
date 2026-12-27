"""Инвентаризация карты (.bsp) перед рескином.

    python -m reskin_tools.scan_bsp gm_falls_city.bsp --json bsp_report.json

Отдаёт:
  * список текстурных имён, реально используемых картой (строгое чтение lump texdata
    + эвристический поиск по строкам, если strict-разбор не сошёлся);
  * статистику entities- lump: сколько пропов/света/дислокейментов/вод, какие модели
    и материалы ссылаются из сущностей, какой скайбокс;
  * размеры lump'ов — по ним видно, что «весит» карту (обычно VBO/vertices + disp).

Это вход для autoname.py: он собирает манифест ровно под те имена, что есть в карте.
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import zlib
from collections import Counter
from pathlib import Path

LUMP_NAMES = [
    "entities", "planes", "texdata", "vertices", "faces", "lighting", "clipnodes",
    "leaves", "leaffaces", "leafbrushes", "brushes", "brushsides", "areaportals",
    "portals", "dispinfos", "dispother", "worldcpp", "leafwaterdata", "propinfo",
    "solids", "sparsesolidlistbits", "occlusion", "leaftocubemap", "unk24",
    "vvis", "cubefaces", "textureinfo_used", "vertexfogindex",
]

NAME_RE = re.compile(rb"[ -~]{4,64}")
# похоже на путь материала: только буквы/цифры/слэш/подчёркивание, без пробелов
MATERIAL_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./+\-]*$")

# имя материала -> наш генератор (порядок правил важен: первое совещение выигрывает)
CLASSIFY = [
    ("asphalt", ["asphalt", "road", "street", "tarmac", "asfalt", "highway", "parking"]),
    ("concrete_floor", ["pavement", "sidewalk", "curb", "floor", "concrete_floor", "slab"]),
    ("concrete_wall", ["concrete", "cement", "foundation", "pillar", "beam"]),
    ("plaster", ["plaster", "stucco", "drywall"]),
    ("painted_wall", ["paint", "painted", "wallpaper_plain", "facade_plain"]),
    ("brick", ["brick", "blockwall", "cinder"]),
    ("tiles", ["tile", "ceramic", "marble", "linoleum"]),
    ("wood_planks", ["wood", "plank", "plywood", "parquet", "crate", "barrel_wood"]),
    ("metal_plate", ["metal", "steel", "grate", "vent", "industrial", "elevator", "door_metal"]),
    ("glass_facade", ["glass", "window", "facade", "curtain_wall", "office"]),
    ("roof_shingles", ["roof", "shingle", "tile_roof", "slate"]),
    ("gravel", ["gravel", "pebble", "cobble", "crushed"]),
    ("sand_dirt", ["sand", "dirt", "soil", "beach", "earth"]),
    ("grass_ground", ["grass", "lawn", "field", "vegetation_ground", "moss"]),
    ("rock", ["rock", "stone", "cliff", "boulder"]),
    ("chainlink", ["chainlink", "chain_link", "fence", "grille", "mesh"]),
    ("tarps", ["tarp", "canvas", "fabric", "tent", "curtain", "bag"]),
]


def read_header(path: Path) -> dict:
    data = path.read_bytes()
    if data[:4] != b"VBSP":
        raise SystemExit(f"{path}: не VBSP (подпись {data[:4]!r}). Для Source-карт (GMod) только .bsp движка Source.")
    version = struct.unpack_from("<i", data, 4)[0]
    lumps = []
    for i in range(64):
        # lumpinfo_t начинается сразу после подписи и версии (смещение 8)
        ofs, ln, ver, ident = struct.unpack_from("<4i", data, 8 + i * 16)
        if ln == 0:
            lumps.append({"index": i, "ofs": ofs, "len": ln, "version": ver, "ident": ident})
            continue
        lumps.append({"index": i, "ofs": ofs, "len": ln, "version": ver, "ident": ident})
    return {"path": str(path), "bsp_version": version, "size": len(data),
            "lumps": lumps, "data": data}


def _read_name(data: bytes, start: int, maxlen: int = 64) -> str | None:
    if start < 0 or start >= len(data):
        return None
    end = data.find(b"\x00", start, start + maxlen)
    if end == -1:
        end = min(start + maxlen, len(data))
    raw = data[start:end]
    if not (3 <= len(raw) <= maxlen):
        return None
    try:
        name = raw.decode("ascii")
    except UnicodeDecodeError:
        return None
    return name if MATERIAL_RE.match(name) else None


def try_texdata_lump(data: bytes, lump_ofs: int, lump_len: int) -> list[str]:
    """Строгое чтение lump TEXDATA.

    Заголовок lump'а: <i offsetToNameArray, i offsetToStrData, i numTextures, i offsetToStrArray>
    (смещения — от начала lump'а). В разных ветках Source имена лежат либо инлайном
    в структуре texturedata_t (имя 64B + flags + usedByLightmap), либо в string-таблице
    через массив указателей. Пробуем оба варианта; если хоть одно имя не проходит
    валидацию — считаем расчёт неверным и возвращаем [] (тогда сработает эвристика).
    """
    if lump_len < 20:
        return []
    try:
        to_names, to_strings, count, to_array = struct.unpack_from("<4i", data, lump_ofs)
    except struct.error:
        return []
    if not (1 <= count <= 20000):
        return []
    base = lump_ofs

    # вариант A: массив структур texturedata_t с инлайн-именем (stride 68/72/64)
    if 16 <= to_names < lump_len:
        for stride in (72, 68, 64):
            if to_names + count * stride > lump_len:
                continue
            names = []
            for i in range(count):
                n = _read_name(data, base + to_names + i * stride)
                if n is None:
                    break
                names.append(n)
            if len(names) == count:
                return names

    # вариант B: таблица указателей + строковый блок (указатели в to_names или to_array)
    for tbl in {to_array, to_names}:
        if not (16 <= tbl < lump_len and 16 <= to_strings < lump_len):
            continue
        if tbl + count * 4 <= lump_len:
            names = []
            for i in range(count):
                so = struct.unpack_from("<I", data, base + tbl + i * 4)[0]
                n = _read_name(data, base + to_strings + so)
                if n is None:
                    break
                names.append(n)
            if len(names) == count:
                return names
    return []


def heuristic_names(data: bytes) -> list[str]:
    """Эвристика: printable-строки, похожие на пути материалов (шум отсекается списком мусора)."""
    bad_prefix = ("world", "knot", "tools", "skybox/", "lights/", "overlays/",
                  "models/effects", "particle", "dev/", "debug")
    found = set()
    for m in NAME_RE.finditer(data):
        s = m.group().decode("ascii", "ignore")
        if "/" not in s or len(s) < 5 or len(s) > 64:
            continue
        if not MATERIAL_RE.match(s):
            continue
        low = s.lower()
        if any(low.startswith(b) for b in bad_prefix):
            continue
        if low.endswith((".vmt", ".vtf", ".mdl", ".spr", ".txt", ".rad")):
            continue
        found.add(s)
    return sorted(found)


def entity_stats(data: bytes, ofs: int, ln: int) -> dict:
    raw = data[ofs:ofs + ln]
    if raw[:2] == b"\x1e\x00" or ln > 0 and raw[0] not in (0x7B, 0x20, 0x0D, 0x0A, 0x09):
        try:
            raw = zlib.decompress(raw)
        except zlib.error:
            pass
    text = raw.decode("latin-1", "ignore")
    # BSP-сущности: имя класса — голое слово перед "{", либо ключ "classname".
    classes = Counter(re.findall(r'"classname"\s+"([^"]+)"', text))
    for m in re.finditer(r"\n([A-Za-z_][A-Za-z0-9_]*)\s*\{", text):
        classes[m.group(1)] += 1
    models = Counter(re.findall(r'"model"\s+"([^"]+)"', text))
    mats = Counter(re.findall(r'"material"\s+"([^"]+)"', text))
    keys = {
        "skyname": re.findall(r'"skyname"\s+"([^"]+)"', text),
        "worldspawn_light": re.findall(r'"light" "(\d+)"', text)[:1],
        "max_props": re.findall(r'"max_props"\s+"([^"]+)"', text),
    }
    prop_classes = {k: v for k, v in classes.items() if k.startswith("prop_")}
    classes.pop("worldspawn", None)
    return {
        "entity_count": len(classes),
        "top_classes": classes.most_common(20),
        "prop_classes": prop_classes,
        "props_total": sum(prop_classes.values()),
        "lights": classes.get("light", 0) + classes.get("light_spot", 0) + classes.get("light_environment", 0),
        "displacements": text.count('"displacementInfo"'),
        "unique_models": len(models),
        "top_models": models.most_common(15),
        "entity_materials": mats.most_common(15),
        "meta": {k: v for k, v in keys.items() if v},
    }


def classify(name: str) -> str:
    low = name.lower()
    for gen, needles in CLASSIFY:
        if any(n in low for n in needles):
            return gen
    return "concrete_wall"


def scan(path: str | Path) -> dict:
    p = Path(path)
    h = read_header(p)
    data = h["data"]
    strict: list[str] = []
    for lump in h["lumps"]:
        if lump["len"] == 0:
            continue
        names = try_texdata_lump(data, lump["ofs"], lump["len"])
        if len(names) >= 4:
            strict.extend(names)
    names = sorted(set(strict)) if strict else sorted(set(heuristic_names(data)))
    ents = {}
    if h["lumps"][0]["len"]:
        try:
            ents = entity_stats(data, h["lumps"][0]["ofs"], h["lumps"][0]["len"])
        except Exception as exc:                                # pragma: no cover
            ents = {"error": str(exc)}
    big = sorted(h["lumps"], key=lambda l: -l["len"])[:8]
    return {
        "map": p.name,
        "bsp_version": h["bsp_version"],
        "map_size_mib": round(h["size"] / 1024 / 1024, 2),
        "texture_count": len(names),
        "textures": names,
        "texture_mode": "strict(texdata lump)" if strict else "heuristic(strings)",
        "entities": ents,
        "heaviest_lumps": [{"name": LUMP_NAMES[i["index"]] if i["index"] < len(LUMP_NAMES) else f"lump{i['index']}",
                            "kiB": round(i["len"] / 1024, 1)} for i in big],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Инвентаризация .bsp для рескина")
    ap.add_argument("bsp")
    ap.add_argument("--json", help="сохранить отчёт в JSON")
    ap.add_argument("--top", type=int, default=25, help="сколько имён показать в консоли")
    args = ap.parse_args(argv)

    r = scan(args.bsp)
    print(f"Карта: {r['map']}   BSP v{r['bsp_version']}   {r['map_size_mib']} MiB")
    print(f"Текстурных имён: {r['texture_count']}  ({r['texture_mode']})")
    e = r["entities"]
    if e:
        print(f"Сущностей: {e.get('entity_count')}  пропов: {e.get('props_total')}  "
              f"света: {e.get('lights')}  смещений: {e.get('displacements')}  уникальных моделей: {e.get('unique_models')}")
        print("Скайбокс:", (e.get("meta") or {}).get("skyname", ["—"]))
        print("Тяжёлые lump'ы:", ", ".join(f"{x['name']} {x['kiB']} KiB" for x in r["heaviest_lumps"]))
        print("Топ классов:", ", ".join(f"{k}×{v}" for k, v in (e.get("top_classes") or [])[:10]))
    print("Примеры текстур:", ", ".join(r["textures"][:args.top]))
    if args.json:
        Path(args.json).write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nотчёт → {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
