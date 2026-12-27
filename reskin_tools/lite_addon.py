"""Массовое упрощение материалов чужого аддона (скины, транспорт, оружие, пропы).

    python -m reskin_tools.lite_addon ../garrysmod/addons/mymod -o out/mymod_lite

Что делает с каждым файлом:
  *.vmt  -> выкидывает дорогие проходы ($bumpmap, $phong*, $envmap*, $detail*,
            $parallax*, Proxies), оставляет surfaceprop/альфу/шейдер;
  *.vtf  -> уменьшает до --max-texture, пересобирает в DXT1 (DXT5, если есть
            альфа), заново строит mip-цепочку и thumbnail.

Чужие модели (.mdl/.phy) не трогаем — это уже не «рескин», а замена контента,
что правилами сервера согласуется отдельно.
"""

from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

import numpy as np

from . import dxtc, vmt, vtf

NORMAL_RE = re.compile(r"(_n|_normal|_nm|norm|bump|spec|gloss|ambient|detail)(\.vtf)?$", re.I)

try:                                        # опционально: эталонный читатель VTFLib
    import pyvtflib                         # type: ignore
except Exception:                           # pragma: no cover
    pyvtflib = None


def load_rgba(path: Path) -> np.ndarray | None:
    """Читает .vtf -> (H,W,4). Сначала свой парсер (v7.3), потом VTFLib если он есть."""
    try:
        meta = vtf.read_vtf(path)
        if meta["version"] >= (7, 3) and meta["format"] in ("DXT1", "DXT5", "RGBA8888"):
            return vtf.decode_vtf_mip0(path, meta)
    except Exception:
        pass
    if pyvtflib is None:
        return None
    try:
        lib = pyvtflib.VTFLib()
        lib.load_image_file(str(path))
        w, h = lib.image_width(), lib.image_height()
        data = np.frombuffer(lib.image_as_rgba8888(), np.uint8).reshape(h, w, 4)
        return data.copy()
    except Exception:
        return None


def shrink(img: np.ndarray, max_size: int) -> np.ndarray:
    h, w = img.shape[:2]
    if max(w, h) <= max_size:
        return img
    scale = max_size / max(w, h)
    nw, nh = max(4, int(w * scale) & ~3), max(4, int(h * scale) & ~3)
    return vtf.downscale(img, nw, nh)


def lite_vtf(src: Path, dst: Path, *, max_size: int, quality: str) -> dict:
    img = load_rgba(src)
    if img is None:
        return {"file": str(src), "status": "skip", "reason": "не удалось прочитать (нужен pyvtflib)"}
    before = src.stat().st_size
    has_alpha = bool(img[..., 3].min() < 250)
    fmt = "DXT5" if (has_alpha or quality == "alpha") else "DXT1"
    small = shrink(img, max_size)
    if small.shape[0] % 4 or small.shape[1] % 4:
        pad_h = max(4, (small.shape[0] + 3) // 4 * 4)
        pad_w = max(4, (small.shape[1] + 3) // 4 * 4)
        canvas = np.zeros((pad_h, pad_w, 4), np.uint8)
        canvas[:small.shape[0], :small.shape[1]] = small
        small = canvas
    vtf.write_vtf(dst, small, fmt)
    after = dst.stat().st_size
    return {"file": str(src), "status": "ok", "from": before, "to": after,
            "resolution": f"{small.shape[1]}x{small.shape[0]}", "format": fmt,
            "alpha": has_alpha}


def lite_vmt(src: Path, dst: Path, *, keep_children: bool, drop_normals: bool = True) -> dict:
    node = vmt.read_vmt(src)
    shader = node.name
    node, changes = vmt.lite(node, strip_children=not keep_children)
    if drop_normals:
        # lite() уже вынес $bumpmap/$normalmap; дописываем хвостовые ссылки на нормали
        for key in list(node.attrs):
            if key.lower() in ("$bumpframe", "$bumptransform", "$basealphaenum1"):
                node.pop(key)
    if not node.name:
        node.name = shader or "VertexLitGeneric"
    vmt.write_vmt(dst, node)
    return {"file": str(src), "status": "ok", "changes": changes,
            "to": dst.stat().st_size, "from": src.stat().st_size}


def run(src: Path, out: Path, *, max_size: int = 512, dry: bool = False,
        only: str = "both", keep_children: bool = False, drop_normals: bool = True) -> dict:
    mat_root = src / "materials" if (src / "materials").is_dir() else src
    if not mat_root.is_dir():
        raise SystemExit(f"{src}: нет папки materials/ — это не аддон с текстурами?")

    report = {"vtf": [], "vmt": [], "copied": 0, "dropped_normal_vtf": 0}
    for path in sorted(mat_root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(src)
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        ext = path.suffix.lower()
        if drop_normals and ext == ".vtf" and NORMAL_RE.search(path.stem):
            # $bumpmap вырезан ниже по всем .vmt → нормаль-текстура становится мёртвым весом
            report["dropped_normal_vtf"] += 1
            print(f"  · {str(rel):52s} нормаль не нужна ($bumpmap вырезан) — удаляем")
        elif ext == ".vtf" and only in ("both", "vtf"):
            if dry:
                print(f"[dry] vtf {rel}")
                continue
            r = lite_vtf(path, dst, max_size=max_size, quality="auto")
            report["vtf"].append(r)
            mark = "✔" if r["status"] == "ok" else "·"
            if r["status"] == "ok":
                print(f"  {mark} {str(rel):52s} {r['from']/1024:8.1f} → {r['to']/1024:7.1f} KiB "
                      f"({r['resolution']} {r['format']})")
            else:
                print(f"  {mark} {str(rel):52s} пропуск: {r.get('reason')}")
                shutil.copy2(path, dst)
        elif ext == ".vmt" and only in ("both", "vmt"):
            if dry:
                print(f"[dry] vmt {rel}")
                continue
            r = lite_vmt(path, dst, keep_children=keep_children, drop_normals=drop_normals)
            report["vmt"].append(r)
            if r["changes"]:
                print(f"  ✔ {str(rel):52s} убрано: {', '.join(c.split('=')[0] for c in r['changes'][:6])}")
        elif drop_normals and ext == ".vtf" and NORMAL_RE.search(path.stem):
            report["dropped_normal_vtf"] += 1
            print(f"  · {str(rel):52s} нормаль-текстура не нужна ($bumpmap вырезан) — удаляем")
        else:
            if not dry:
                shutil.copy2(path, dst)
            report["copied"] += 1

    saved = sum(x["from"] - x["to"] for x in report["vtf"] if x["status"] == "ok")
    total_before = sum(x["from"] for x in report["vtf"] if x["status"] == "ok")
    total_after = sum(x["to"] for x in report["vtf"] if x["status"] == "ok")
    report["summary"] = {
        "vtf_converted": sum(1 for x in report["vtf"] if x["status"] == "ok"),
        "vtf_skipped": sum(1 for x in report["vtf"] if x["status"] != "ok"),
        "vmt_processed": len(report["vmt"]),
        "bytes_before": total_before,
        "bytes_after": total_after,
        "bytes_saved": saved,
        "saved_pct": round(100 * saved / total_before, 1) if total_before else 0.0,
    }
    print(f"\nТекстур пересобрано: {report['summary']['vtf_converted']}"
          f"  (пропущено: {report['summary']['vtf_skipped']}),  материалов: {report['summary']['vmt_processed']}")
    print(f"Размер текстур: {total_before/1024/1024:.2f} MiB → {total_after/1024/1024:.2f} MiB "
          f"(-{report['summary']['saved_pct']}%)")
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="FPS-обработка существующего аддона (рескины скинов/машин/оружия)")
    ap.add_argument("src", help="папка аддона (…/addons/mymod) или папка materials")
    ap.add_argument("-o", "--out", required=True, help="куда писать облегчённую копию")
    ap.add_argument("--max-texture", type=int, default=512, help="макс. сторона текстуры (default 512)")
    ap.add_argument("--only", choices=["both", "vtf", "vmt"], default="both")
    ap.add_argument("--keep-children", action="store_true", help="не вырезать Proxies/локалитеты")
    ap.add_argument("--keep-normals", action="store_true",
                    help="не удалять *_normal/_bump .vtf (по умолчанию удаляются: $bumpmap всё равно вырезан)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    if pyvtflib is None:
        print("подсказка: `pip install pyvtflib` позволит читать чужие .vtf старых версий "
              "(7.0-7.2) и экзотические форматы", file=sys.stderr)
    rep = run(Path(args.src), Path(args.out), max_size=args.max_texture, dry=args.dry_run,
              only=args.only, keep_children=args.keep_children, drop_normals=not args.keep_normals)
    if rep.get("dropped_normal_vtf"):
        print(f"удалено нормаль-текстур: {rep['dropped_normal_vtf']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
