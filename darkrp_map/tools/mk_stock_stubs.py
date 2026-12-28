#!/usr/bin/env python3
"""Stub VMT/VTF files for stock HL2 materials in the Linux compile runtime.

The delivered BSP references stock GMod/HL2 materials (see STOCK_MATS in
geo.py), which don't exist in the minimal /tmp/maprun runtime. vbsp/vrad
only need the VMT parameters (surfaceprop, %compilewater, translucency)
and a texture size, so we generate plain LightmappedGeneric stubs plus a
dummy VTF copy. These stubs are build-time only — the game itself loads
the real HL2 materials.

Usage: python3 mk_stock_stubs.py <maprun_dir> <dummy.vtf>
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from geo import STOCK_MATS  # noqa: E402


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    root = Path(sys.argv[1]) / "materials"
    dummy = Path(sys.argv[2])
    assert dummy.is_file(), dummy
    made = 0
    for mat in sorted(set(STOCK_MATS.values())):
        vmt = root / (mat + ".vmt")
        vtf = root / (mat + ".vtf")
        vmt.parent.mkdir(parents=True, exist_ok=True)
        if mat == "nature/water_coast01":
            # Shader params (%compilewater) are written by mkmaprun.sh.
            assert vmt.is_file(), "run mkmaprun.sh first (writes water VMT)"
        elif not vmt.exists():
            extra = '\n\t"$translucent" "1"' if mat.startswith("glass/") else ""
            vmt.write_text(
                '"LightmappedGeneric"\n{\n'
                f'\t"$basetexture" "{mat}"\n'
                f'\t"$surfaceprop" "default"{extra}\n'
                '}\n', encoding="utf-8")
            made += 1
        if not vtf.exists():
            shutil.copyfile(dummy, vtf)
            made += 1
    print(f"stock stubs ready under {root} ({made} files written)")


if __name__ == "__main__":
    main()
