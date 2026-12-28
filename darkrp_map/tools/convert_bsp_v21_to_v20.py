#!/usr/bin/env python3
"""Convert a BSP written by nillerusr tools (CS:GO format, version 21)
to the format Garry's Mod (Source 2013, version 20) expects.

Only one lump differs in layout between the two headers:
LUMP_WORLDLIGHTS (15) / LUMP_WORLDLIGHTS_HDR (54). The CS:GO
dworldlight_t carries an extra Vector shadow_cast_offset (100 bytes
per entry); the Source 2013 dworldlight_t is 88 bytes. A GMod engine
reading the 100-byte entries with its 88-byte struct misaligns every
entry after the first (garbage cluster/texinfo/owner) and crashes.

This tool rewrites those lumps in place (dropping the extra vector),
zeroes the freed tail (all other lump offsets stay put), and sets the
header version to 20. Everything else is copied verbatim.

Usage: python3 convert_bsp_v21_to_v20.py map.bsp
"""
import hashlib
import struct
import sys

HEADER_LUMPS = 64
LUMP_WORLDLIGHTS = 15
LUMP_WORLDLIGHTS_HDR = 54
SIZE_CSGO = 100   # dworldlight_t with shadow_cast_offset
SIZE_SDK = 88     # dworldlight_t without it
# CS:GO:  origin, intensity, normal, shadow_cast_offset (4xVector),
#          cluster, type, style, 7 floats, flags, texinfo, owner
# SDK  :  origin, intensity, normal (3xVector), rest identical
FMT_CSGO = "<12f3i7f3i"
FMT_SDK = "<9f3i7f3i"
assert struct.calcsize(FMT_CSGO) == SIZE_CSGO
assert struct.calcsize(FMT_SDK) == SIZE_SDK
DROP = slice(9, 12)  # shadow_cast_offset within the float block


def lump_entry(data, idx):
    return struct.unpack_from("<IIII", data, 8 + idx * 16)


def convert_entry(raw):
    v = struct.unpack_from(FMT_CSGO, raw)
    sdk = v[:9] + v[12:]  # drop shadow_cast_offset floats
    return struct.pack(FMT_SDK, *sdk), v


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    path = sys.argv[1]
    data = bytearray(open(path, "rb").read())
    ident, version = struct.unpack_from("<4si", data, 0)
    if ident != b"VBSP":
        raise SystemExit(f"{path}: bad ident {ident!r}")
    print(f"BSP version {version}, size {len(data)}")

    changed = False
    for idx in (LUMP_WORLDLIGHTS, LUMP_WORLDLIGHTS_HDR):
        ofs, ln, ver, four = lump_entry(data, idx)
        if ln == 0:
            continue
        if ln % SIZE_CSGO == 0 and ln % SIZE_SDK != 0:
            n = ln // SIZE_CSGO
            out = bytearray()
            for k in range(n):
                conv, v = convert_entry(bytes(data[ofs + k * SIZE_CSGO:
                                                   ofs + (k + 1) * SIZE_CSGO]))
                cluster, texinfo, owner = conv and struct.unpack_from(
                    FMT_SDK, conv)[12], struct.unpack_from(FMT_SDK, conv)[-2], \
                    struct.unpack_from(FMT_SDK, conv)[-1]
                assert -1 <= cluster <= 65535, (idx, k, cluster)
                assert -1 <= texinfo < 32768, (idx, k, texinfo)
                assert -1 <= owner < 100000, (idx, k, owner)
                out += conv
            new_len = len(out)
            data[ofs:ofs + new_len] = out
            data[ofs + new_len:ofs + ln] = b"\x00" * (ln - new_len)
            # lump directory: same offset, new length, version 0 (= SDK layout)
            struct.pack_into("<IIII", data, 8 + idx * 16, ofs, new_len, 0, 0)
            print(f"lump {idx}: {n} entries {SIZE_CSGO}B -> {SIZE_SDK}B "
                  f"(len {ln} -> {new_len}, tail zeroed)")
            changed = True
        elif ln % SIZE_SDK == 0:
            print(f"lump {idx}: already SDK layout ({ln // SIZE_SDK} entries)")
        else:
            raise SystemExit(f"lump {idx}: length {ln} fits neither "
                             f"{SIZE_CSGO}B nor {SIZE_SDK}B entries")

    if version == 21:
        struct.pack_into("<i", data, 4, 20)
        print("header version 21 -> 20")
        changed = True
    elif version != 20:
        raise SystemExit(f"unexpected BSP version {version}")

    if not changed:
        print("already v20-compatible, untouched")
        return
    with open(path, "wb") as f:
        f.write(data)
    print(f"wrote {path} (sha256 {hashlib.sha256(data).hexdigest()[:16]}…)")


if __name__ == "__main__":
    main()
