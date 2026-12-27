"""Сборка FPS-рескина карты из манифеста.

    python -m reskin_tools.build_pack reskin_tools/manifest.json -o falls_fps_pack/materials

Манифест описывает, какие процедурные текстуры генерировать (генератор, размер,
формат сжатия) и какие материалы карты ими перекрывать. Результат — готовая
папка `materials/` для аддона GMod: наши .vtf + .vmt-переопределения по
оригинальным путям карты.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from . import compliance, texgen, vmt, vtf

SHADER_BY_KIND = {
    "world": "LightmappedGeneric",     # браши карты
    "model": "VertexLitGeneric",       # пропы, скины, транспорт, оружие
    "ui": "UnlitGeneric",
    "sky": "UnlitGeneric",
}


def build(manifest: dict, out_dir: Path, *, dry_run: bool = False, quiet: bool = False) -> dict:
    defaults = manifest.get("defaults", {})
    entries_report: list[dict] = []
    dropped_all: list[dict] = []
    t0 = time.time()
    total_bytes = 0

    for entry in manifest["textures"]:
        gen = entry["gen"]
        size = int(entry.get("size", defaults.get("size", 256)))
        fmt = entry.get("format", defaults.get("format", "DXT1"))
        seed = int(entry.get("seed", 1337))
        params = dict(entry.get("params", {}))
        name = entry["name"]

        if dry_run:
            print(f"[dry] {name}  <- {gen}({size}, seed={seed}) -> {fmt}, "
                  f"overrides: {len(entry.get('overrides', []))}")
            continue

        img = texgen.generate(gen, size=size, seed=seed, **params)
        vtf_path = out_dir / f"{name}.vtf"
        vtf.write_vtf(vtf_path, img, fmt)
        vtf_bytes = vtf_path.stat().st_size
        total_bytes += vtf_bytes

        kept, dropped = compliance.filter_overrides(entry.get("overrides", []),
                                                     allow_identity=bool(entry.get("allow_identity")))
        for mat, why in dropped:
            print(f"    ⚠ пропущено переопределение {mat}: {why}")
            dropped_all.append({"material": mat, "reason": why, "texture": name})
        overrides = []
        for ov in kept:
            material = ov["material"]
            kind = ov.get("kind", "world")
            shader = ov.get("shader") or SHADER_BY_KIND.get(kind, "LightmappedGeneric")
            node = vmt.Node(shader)
            node.set("$basetexture", name)
            if ov.get("surfaceprop"):
                node.set("$surfaceprop", ov["surfaceprop"])
            if kind == "model":
                node.set("$model", "1")
            for key, val in (ov.get("keys") or {}).items():
                node.set(key, val)
            path = vmt.write_vmt(out_dir / f"{material}.vmt", node)
            total_bytes += path.stat().st_size
            overrides.append({"material": material, "kind": kind,
                              "vmt": str(path.relative_to(out_dir))})

        if not quiet:
            print(f"  ✔ {name:32s} {size}px {fmt:5s} {vtf_bytes / 1024:7.1f} KiB   "
                  f"материалов перекрыто: {len(overrides)}")

        entries_report.append({
            "texture": name, "generator": gen, "format": fmt, "resolution": size,
            "seed": seed, "vtf_bytes": vtf_bytes, "overrides": overrides,
            "has_alpha": fmt == "DXT5",
        })

    return {
        "pack": manifest.get("pack", "falls-reskin"),
        "version": manifest.get("version", "1.0.0"),
        "generated": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()),
        "materials_total_bytes": total_bytes,
        "texture_count": len(entries_report),
        "override_count": sum(len(e["overrides"]) for e in entries_report),
        "textures": entries_report,
        "compliance_dropped": dropped_all,
        "compliance_dropped_count": len(dropped_all),
        "build_seconds": round(time.time() - t0, 2),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Сборка FPS-рескина карты из манифеста")
    ap.add_argument("manifest", help="путь к manifest.json")
    ap.add_argument("-o", "--out", default="falls_fps_pack/materials",
                    help="куда класть materials/ (по умолчанию falls_fps_pack/materials)")
    ap.add_argument("--report", default=None, help="куда положить отчёт JSON")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("-q", "--quiet", action="store_true")
    args = ap.parse_args(argv)

    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    report = build(manifest, out, dry_run=args.dry_run, quiet=args.quiet)

    if args.report and not args.dry_run:
        Path(args.report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        if not args.quiet:
            print(f"отчёт: {args.report}")
    if not args.dry_run:
        print(f"\nИтого: текстур {report['texture_count']}, материалов перекрыто "
              f"{report['override_count']}, размер {report['materials_total_bytes'] / 1024:.1f} KiB")
        if report["compliance_dropped_count"]:
            print(f"заблокировано правилами: {report['compliance_dropped_count']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
