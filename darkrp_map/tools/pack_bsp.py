#!/usr/bin/env python3
"""Append a ZIP pakfile (BSP lump 40) to a compiled BSP.

Reads darkrp_map/bspzip_list.txt pairs:  "internal/path" "source/path"
(source paths are relative to darkrp_map/), builds an in-memory ZIP and
appends it to the BSP, pointing lump 40 (LUMP_PAKFILE) at it.
Entries MUST be stored (ZIP_STORED): the engine rejects compressed
pakfile entries ("Incompatible pack file detected! File is compressed").

Usage: python3 pack_bsp.py <map.bsp> [bspzip_list.txt] [base_dir]
"""
import io
import re
import struct
import sys
import zipfile

BSP_LUMP_PAKFILE = 40
MAX_LUMPS = 64


def parse_list(path):
    pairs = []
    rx = re.compile(r'"([^"]+)"\s+"([^"]+)"')
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("//"):
            continue
        m = rx.match(line)
        if m:
            pairs.append((m.group(1), m.group(2)))
    return pairs


def build_zip(pairs, base_dir):
    import os
    buf = io.BytesIO()
    missing = []
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as zf:
        for internal, source in pairs:
            full = os.path.join(base_dir, source)
            if not os.path.isfile(full):
                missing.append(full)
                continue
            zf.write(full, internal)
    if missing:
        print("WARNING missing sources:", missing, file=sys.stderr)
    return buf.getvalue()


def pack_bsp(bsp_path, zip_data):
    with open(bsp_path, "r+b") as f:
        header = f.read(8)
        ident, version = struct.unpack("<4si", header)
        if ident != b"VBSP":
            raise SystemExit(f"{bsp_path}: bad ident {ident!r}")
        print(f"BSP version {version}")
        # lump_t is {int fileofs, int filelen, int version, int fourCC} = 16 bytes
        # for BSP versions 19-21 (incl. the v21 written by our vbsp).
        f.seek(0, 2)
        new_ofs = f.tell()
        lump_entry = 8 + BSP_LUMP_PAKFILE * 16
        entry = struct.pack("<IIII", new_ofs, len(zip_data), 0, 0)
        f.write(zip_data)
        f.seek(lump_entry)
        f.write(entry)
    print(f"pakfile lump 40 -> ofs {new_ofs}, len {len(zip_data)}")


def main():
    bsp = sys.argv[1] if len(sys.argv) > 1 else "fallsrp_diorama.bsp"
    lst = sys.argv[2] if len(sys.argv) > 2 else "bspzip_list.txt"
    base = sys.argv[3] if len(sys.argv) > 3 else "."
    pairs = parse_list(lst)
    print(f"{len(pairs)} entries from {lst}")
    zdata = build_zip(pairs, base)
    print(f"zip size {len(zdata)} bytes")
    pack_bsp(bsp, zdata)


if __name__ == "__main__":
    main()
