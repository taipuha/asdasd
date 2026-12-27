"""Самопроверка конвейера: python -m reskin_tools.selftest

Гоняет все критичные места без внешнего окружения:
  * dxtc — кодирование/декодирование BC1/BC3 (порог ошибки на известных паттернах);
  * vtf  — сборка v7.3, побайтовая сверка цепочки mip, декодирование mip0;
  * vmt  — вырезание дорогих проходов без потери $basetexture/$surfaceprop;
  * scan_bsp — разбор синтетического VBSP (lump texdata + entities);
  * build_pack/verify — сборка демо-пака и его проверка.

Если установлен pyvtflib (pip install pyvtflib), добавляется сверка с
эталонной библиотекой VTFLib 1.3.2 — она же используется в VTFEdit.
"""

from __future__ import annotations

import json
import struct
import sys
import tempfile
from pathlib import Path

import numpy as np

from . import build_pack, dxtc, scan_bsp, texgen, verify, vmt, vtf

FAILS: list[str] = []


def check(name: str, cond: bool, detail: str = "") -> None:
    print(f"  {'✔' if cond else '✗'} {name}{('  ' + detail) if detail else ''}")
    if not cond:
        FAILS.append(f"{name}: {detail}")


def test_dxtc() -> None:
    print("dxtc (BC1/BC3):")
    yy, xx = np.mgrid[0:64, 0:64]
    flat = np.dstack([np.full((64, 64), 200, np.uint8), np.full((64, 64), 90, np.uint8),
                      np.full((64, 64), 40, np.uint8), np.full((64, 64), 255, np.uint8)])
    enc = dxtc.encode_dxt1(flat)
    check("однотонный блок кодируется в 8 байт/блок", len(enc) == dxtc.block_size(64, 64, "DXT1"))
    dec = dxtc.decode_dxt1(enc, (64, 64))
    err = np.abs(dec.astype(int) - flat[..., :3].astype(int)).max()
    check("однотон не теряет цвет", err <= 8, f"max|Δ|={err}")

    grad = np.dstack([((xx * 4) % 256).astype(np.uint8), ((yy * 4) % 256).astype(np.uint8),
                      np.full((64, 64), 128, np.uint8), np.full((64, 64), 255, np.uint8)])
    dec = dxtc.decode_dxt1(dxtc.encode_dxt1(grad), (64, 64))
    mae = np.abs(dec.astype(int) - grad[..., :3].astype(int)).mean()
    check("градиент: средняя ошибка < 4", mae < 4, f"MAE={mae:.2f}")

    rgba = grad.copy()
    rgba[..., 3] = ((xx * 4) % 256).astype(np.uint8)
    dec5 = dxtc.decode_dxt5(dxtc.encode_dxt5(rgba), (64, 64))
    aerr = np.abs(dec5[..., 3].astype(int) - rgba[..., 3].astype(int)).max()
    check("BC3 сохраняет альфа-градиент", aerr <= 8, f"max|Δalpha|={aerr}")
    check("малые mip'ы не ломают разбиение блоков",
          dxtc.block_size(2, 2, "DXT1") == 8 and dxtc.block_size(1, 1, "DXT5") == 16)


def test_vtf() -> None:
    print("vtf (контейнер v7.3):")
    img = texgen.generate("concrete_floor", size=128, seed=1)
    with tempfile.TemporaryDirectory() as td:
        p = vtf.write_vtf(Path(td) / "t.vtf", img, "DXT1")
        meta = vtf.read_vtf(p)
        raw = p.read_bytes()
        total = sum(dxtc.block_size(*vtf.mip_dims(128, 128, lv), "DXT1") for lv in range(meta["mips"]))
        img_off = [r for r in meta["resources"] if r["type"] == hex(vtf.RSRC_IMAGE)][0]["value"]
        check("ресурс image + цепочка mip покрывают файл", img_off + total == len(raw),
              f"{img_off}+{total} == {len(raw)}")
        check("thumbnail 16x16 на месте",
              [r for r in meta["resources"] if r["type"] == hex(vtf.RSRC_LOW_RES)][0]["value"] == 96)
        back = vtf.decode_vtf_mip0(p, meta)
        err = np.abs(back.astype(int) - img.astype(int)).mean()
        check("декод mip0 близок к источнику", err < 6, f"MAE={err:.2f}")
        # RGBA8888 обязан быть побитово точным
        p2 = vtf.write_vtf(Path(td) / "t2.vtf", img, "RGBA8888", mips=False, thumbnail=False)
        back2 = vtf.decode_vtf_mip0(p2)
        check("RGBA8888 без потерь", np.array_equal(back2, img))

        if _pyvtflib() is not None:
            lib = _pyvtflib().VTFLib()
            lib.load_image_file(str(p))
            check("эталонная VTFLib читает наш файл",
                  (lib.image_width(), lib.image_height(), lib.image_mipmap_count())
                  == (meta["width"], meta["height"], meta["mips"]),
                  f"{lib.image_format().name}")


def _pyvtflib():
    try:
        import pyvtflib                                   # type: ignore
        return pyvtflib
    except Exception:
        return None


def test_vmt() -> None:
    print("vmt (оптимизация материала):")
    src = '''"VertexLitGeneric"
{
    "$basetexture" "models/props/foo"
    "$bumpmap" "models/props/foo_normal"
    "$phong" "1"
    "$phongexponent" "5"
    "$envmap" "env_cubemap"
    "$surfaceprop" "metal"
    "Proxies"
    {
        "TextureScroll" { "texturescrollvar" "texturetransform" }
    }
}
'''
    node = vmt.parse_vmt(src)
    node, changes = vmt.lite(node)
    txt = vmt.dumps(node)
    check("$basetexture сохранён", '"$basetexture" "models/props/foo"' in txt)
    check("$surfaceprop сохранён", '"$surfaceprop" "metal"' in txt)
    check("bump/phong/envmap вырезаны", all(k not in txt for k in ("$bumpmap", "$phong", "$envmap")))
    check("Proxies вырезан", "Proxies" not in txt)
    check("отчёт непустой", len(changes) >= 4, f"{len(changes)} правок")


def _synthetic_bsp(path: Path, names: list[str], ents: str, layout: str = "inline") -> None:
    """Минимальный, но честный VBSP: lump0 = entities, lump2 = texdata."""
    hdr_len = 8 + 64 * 16
    ents_bytes = ents.encode("ascii")

    str_data = b"".join(n.encode("ascii") + b"\x00" for n in names)
    if layout == "inline":
        # texturedata_t: char name[64] + int flags + int usedByLightMap
        table = b"".join((n.encode("ascii") + b"\x00" * 64)[:64] + struct.pack("<2i", 0, 0)
                         for n in names)
        texdata = struct.pack("<4i", 16, 16 + len(table), len(names), 0) + table + str_data
    else:
        # массив указателей на строки в string-блоке
        offs = b"".join(struct.pack("<I", sum(len(n.encode("ascii")) + 1 for n in names[:i]))
                        for i in range(len(names)))
        # to_names=16 -> массив смещений, to_strings -> строки сразу за ним, to_array -> 0
        texdata = (struct.pack("<4i", 16, 16 + len(offs), len(names), 0) + offs + str_data)

    body = {0: ents_bytes, 2: texdata}
    ofs, cursor = {}, hdr_len
    for idx in sorted(body):
        ofs[idx] = cursor
        cursor += len(body[idx])

    out = bytearray(b"VBSP" + struct.pack("<i", 20))
    for i in range(64):
        out += struct.pack("<4i", ofs.get(i, 0), len(body.get(i, b"")), 0, -1)
    for idx in sorted(body):
        out += body[idx]
    path.write_bytes(bytes(out))


def test_scan_bsp() -> None:
    print("scan_bsp (инвентаризация карты):")
    names = ["concrete/concrete_floor_wet_001a", "brick/brick_wall_001a",
             "metal/metalfloor001a", "signs/shop_sign_01", "tools/toolsnodraw"]
    ents = '''worldspawn
{
    "skyname" "cityy3"
    "max_props" "0"
    "lightmappingquality" "1"
}
prop_static
{
    "model" "models/props_junk/trashdumpster002a.mdl"
    "origin" "0 0 0"
}
prop_dynamic
{
    "model" "models/props_c17/storewall001a.mdl"
}
light
{
    "origin" "1 2 3"
}
'''
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "test_map.bsp"
        _synthetic_bsp(p, names, ents)
        r = scan_bsp.scan(p)
        p2 = Path(td) / "test_map_ptr.bsp"
        _synthetic_bsp(p2, names, ents, layout="pointers")
        r2 = scan_bsp.scan(p2)
        check("texdata-имена извлечены", r["textures"] == sorted(names), f"{r['textures']}")
        check("режим разбора — строгий (inline-имена)", r["texture_mode"].startswith("strict"), r["texture_mode"])
        check("строгий режим видит и layout с указателями",
              r2["texture_mode"].startswith("strict") and r2["textures"] == sorted(names), r2["texture_mode"])
        check("посчитаны пропы/свет", r["entities"]["props_total"] == 2 and r["entities"]["lights"] == 1,
              f"props={r['entities']['props_total']} lights={r['entities']['lights']}")
        check("скайбокс найден", r["entities"]["meta"].get("skyname") == ["cityy3"],
              str(r["entities"]["meta"]))
        from . import autoname
        man = r
        mf = autoname.build_manifest(man)
        mats = {o["material"] for t in mf["textures"] for o in t["overrides"]}
        check("autoname не трогает вывески/служебные", not any("sign" in m or "tools" in m for m in mats),
              ", ".join(sorted(mats)))
        check("autoname покрыл дороги/кирпич/металл",
              {"concrete/concrete_floor_wet_001a", "brick/brick_wall_001a",
               "metal/metalfloor001a"} <= mats, ", ".join(sorted(mats)))


def test_compliance() -> None:
    print("compliance (что нельзя перекрывать):")
    from . import compliance
    bad = ["glass/glasswindow001a", "metal/chainlink_001a", "grass/grass_lush_001a",
           "tools/toolsnodraw", "skybox/sky_day01_01", "signs/shop_sign_01",
           "models/weapons/w_pistol/police_badge"]
    good = ["concrete/concrete_floor_wet_001a", "roads/road_001a", "brick/brick_wall_001a",
            "metal/metalfloor001a", "wood/woodfloor001a", "tile/tile_floor_001a"]
    block = [m for m in bad if compliance.violation(m) is None]
    allow = [m for m in good if compliance.violation(m)]
    check("прозрачные/служебные/вывески блокируются", not block, ", ".join(block))
    check("обычные материалы покрытия не попадают под блок", not allow, ", ".join(allow))
    check("$translucent/$alphatest в списке запрещённых ключей",
          {"$translucent", "$alphatest"} <= compliance.FORBIDDEN_VMT_KEYS)


def test_pack_and_verify() -> None:
    print("build_pack + verify (сборка и проверка):")
    manifest = {
        "pack": "selftest", "version": "0.0.0", "reskin_dir": "falls",
        "defaults": {"size": 128, "format": "DXT1"},
        "textures": [
            {"name": "falls/road_asphalt", "gen": "asphalt", "size": 128, "format": "DXT1",
             "overrides": [{"material": "roads/road_test", "surfaceprop": "asphalt"}]},
            {"name": "falls/fence_chainlink", "gen": "chainlink", "size": 128, "format": "DXT5",
             "overrides": [{"material": "metal/chain_test", "kind": "model"}]},
        ],
    }
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "materials"
        out.mkdir()
        rep = build_pack.build(manifest, out, quiet=True)
        check("собрano 2 текстуры и 2 материала",
              rep["texture_count"] == 2 and rep["override_count"] == 2, json.dumps(rep["textures"][0])[:80])
        res = verify.verify(out, allow_see_through=["metal/chain_test"])
        check("verify: проблем нет", not res["problems"], json.dumps(res["problems"], ensure_ascii=False)[:220])
        # подломать один vmt — verify обязан поймать
        bad = out / "roads" / "road_test.vmt"
        bad.write_text(bad.read_text(encoding="utf-8").replace("}", '    "$bumpmap" "falls/nope"\n}\n'),
                       encoding="utf-8")
        res2 = verify.verify(out, allow_see_through=["metal/chain_test"])
        check("verify ловит дорогие ключи", any("дорогие" in p["error"] for p in res2["problems"]),
              json.dumps(res2["problems"], ensure_ascii=False)[:200])


def main() -> int:
    print("FALLS RP / reskin_tools — самопроверка\n")
    test_dxtc()
    test_vtf()
    test_vmt()
    test_scan_bsp()
    test_compliance()
    test_pack_and_verify()
    print()
    if FAILS:
        print(f"ПРОВАЛОВ: {len(FAILS)}")
        for f in FAILS:
            print("  -", f)
        return 1
    print("Все проверки зелёные.")
    if _pyvtflib() is None:
        print("PS: `pip install pyvtflib` добавит сверку с эталонной VTFLib 1.3.2.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
