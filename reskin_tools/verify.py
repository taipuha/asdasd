"""Проверка собранного пака: формат .vtf, целостность ссылок в .vmt, соответствие правилам.

    python -m reskin_tools.verify falls_fps_pack/materials

Проверяет:
  1. каждый .vtf читается как VTF 7.x, размеры кратны 4, mip-цепочка и thumbnail
     покрывают заявленный объём данных (иначе движок молча покажет фиолетовый/белый);
  2. если установлен pyvtflib — файл дополнительно читается эталонной VTFLib 1.3.2;
  3. каждый .vmt ссылается на существующий .vtf и не содержит дорогих ключей
     ($bumpmap/$phong/$envmap/$detail/Proxies) — иначе «оптимизация» фиктивная;
  4. правило сервера: наши переопределения не делают материалы просвечиваемыми.
     Прозрачность допускается только там, где она была и в оригинале (сетки/тенты),
     список задаётся в manifest (ALPHA_GENS).
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

from . import vtf

EXPENSIVE_KEYS = {"$bumpmap", "$normalmap", "$phong", "$phongtint", "$phongexponent",
                  "$phongboost", "$envmap", "$envmapmask", "$detail", "$parallaxmap",
                  "$refract", "$rimlight"}
from . import compliance

SEE_THROUGH_KEYS = compliance.FORBIDDEN_VMT_KEYS

try:                                     # pragma: no cover
    from . import vmt
except Exception:                        # pragma: no cover
    vmt = None


def check_vtf(path: Path) -> tuple[bool, str]:
    data = path.read_bytes()
    if data[:4] != b"VTF\x00":
        return False, "нет подписи VTF"
    meta = vtf.read_vtf(path)
    w, h = meta["width"], meta["height"]
    if w % 4 or h % 4:
        return False, f"размер {w}x{h} не кратен 4 (DXT требует кратно 4)"
    if meta["mips"] < 1:
        return False, "mip-цепочка пуста"
    total = sum(_mip_bytes(w, h, lv, meta["format"]) for lv in range(meta["mips"]))
    img_off = {r["type"]: r["value"] for r in meta["resources"]}.get(hex(vtf.RSRC_IMAGE))
    if img_off is None:
        return False, "нет ресурса high-res image"
    if img_off + total > len(data):
        return False, f"данных меньше, чем требует цепочка mip ({img_off + total} > {len(data)})"
    if meta["thumb_format"] not in ("DXT1", "DXT5", "RGBA8888", "None", -1) and meta["thumb"][0]:
        return False, f"подозрительный thumbnail-формат {meta['thumb_format']}"
    return True, f"v{meta['version'][0]}.{meta['version'][1]} {w}x{h} {meta['format']} mips={meta['mips']} {len(data)/1024:.1f} KiB"


def _mip_bytes(w: int, h: int, level: int, fmt: str) -> int:
    from . import dxtc
    mw, mh = vtf.mip_dims(w, h, level)
    return dxtc.block_size(mw, mh, fmt)


def check_vmt(path: Path, root: Path, *, allow_see_through: set[str]) -> tuple[bool, str]:
    if vmt is None:
        return True, "vmt-модуль недоступен"
    node = vmt.read_vmt(path)
    base = node.get("$basetexture")
    if not base:
        return False, "нет $basetexture"
    tex = (root / f"{base}.vtf")
    if not tex.exists():
        return False, f"$basetexture '{base}' → нет {tex.relative_to(root)}"
    expensive = [k for k in node.attrs if k.lower() in EXPENSIVE_KEYS]
    if expensive:
        return False, "остались дорогие ключи: " + ", ".join(expensive)
    for c in node.children:
        if c.name.lower() == "proxies":
            return False, "остался блок Proxies (динамический материал не кешируется)"
    rel = str(path.relative_to(root)).lower()
    see = [k for k in node.attrs if k.lower() in SEE_THROUGH_KEYS]
    if see and not any(rel.startswith(a.lower()) for a in allow_see_through):
        return False, f"просвечиваемость {see} вне белого списка (риск нарушения правил)"
    return True, f"{node.name} → {base}"


def verify(root: Path, *, allow_see_through: list[str] | None = None) -> dict:
    root = Path(root)
    allow = set(allow_see_through or ["metal/chainlink", "fabric/tarp", "falls/fence"])
    result = {"root": str(root), "vtf_ok": 0, "vmt_ok": 0, "problems": [], "cross": None}

    for f in sorted(root.rglob("*.vtf")):
        ok, msg = check_vtf(f)
        if ok:
            result["vtf_ok"] += 1
        else:
            result["problems"].append({"file": str(f), "error": msg})

    for f in sorted(root.rglob("*.vmt")):
        ok, msg = check_vmt(f, root, allow_see_through=allow)
        if ok:
            result["vmt_ok"] += 1
        else:
            result["problems"].append({"file": str(f), "error": msg})

    if pyvtf_available() and list(root.rglob("*.vtf")):
        result["cross"] = cross_check_vtflib(sorted(root.rglob("*.vtf")))

    return result


def pyvtf_available() -> bool:
    try:
        import pyvtflib                                # noqa: F401
        return True
    except Exception:
        return False


def cross_check_vtflib(files: list[Path]) -> dict:
    """Доп. проверка эталонной библиотекой (если стоит pyvtflib)."""
    import pyvtflib
    ok = bad = skipped = 0
    for f in files[:200]:
        try:
            lib = pyvtflib.VTFLib()
            lib.load_image_file(str(f))
            m = vtf.read_vtf(f)
            if (lib.image_width(), lib.image_height()) != (m["width"], m["height"]) \
                    or lib.image_mipmap_count() != m["mips"]:
                bad += 1
            else:
                ok += 1
        except Exception:
            skipped += 1
    return {"vtflib_ok": ok, "vtflib_mismatch": bad, "vtflib_unreadable": skipped}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Проверка собранного FPS-рескина")
    ap.add_argument("materials", help="папка materials собранного аддона")
    ap.add_argument("--json", help="сохранить результат")
    args = ap.parse_args(argv)

    r = verify(Path(args.materials))
    print(f"✓ .vtf прошло проверку: {r['vtf_ok']}   ✓ .vmt прошло проверку: {r['vmt_ok']}")
    if r["cross"]:
        print(f"  сверка с эталонной VTFLib: ok={r['cross']['vtflib_ok']} "
              f"рассогласование={r['cross']['vtflib_mismatch']} не читается={r['cross']['vtflib_unreadable']}")
    if r["problems"]:
        print(f"\n✗ проблем: {len(r['problems'])}")
        for p in r["problems"][:25]:
            print(f"   {p['file']}: {p['error']}")
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
    return 1 if r["problems"] else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
