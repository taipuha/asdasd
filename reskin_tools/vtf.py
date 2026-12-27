"""Запись и чтение VTF (Valve Texture Format) v7.3 — для рескинов GMod/DarkRP.

Формат воспроизведён по эталонной библиотеке VTFLib 1.3.2 (той же, на которой
работает VTFEdit) и сверен побайтово: словарь ресурсов вместо image directory
используется в v7.3, данные mip-уровней лежат ОТ МЕНЬШЕГО К БОЛЬШЕМУ (mip0 —
последним), а блок low-res thumbnail идёт перед данными изображения.

Разметка заголовка (little-endian):
    0  char[4] "VTF\\0"        4  int32 major=7, 8 int32 minor=3
   12 int32 headerSize=96     16 uint16 width, 18 uint16 height
   20 uint32 flags            24 uint16 frames, 26 uint16 startFrame
   28 pad[4]                  32 float3[3] reflectivity, 44 pad[4]
   48 float bumpScale         52 int32 imageFormat, 56 uint8 mipCount
   57 int32 lowResFormat      61 uint8 lowResW, 62 uint8 lowResH
   63 uint16 depth, 65 pad[3] 68 uint32 numResources, 72 pad[8]
   80 ResourceEntry[numResources] = {uint32 type, uint32 offset}
        type 0x01 = low-res image, 0x30 = high-res image (порядок — по возрастанию type!)
"""

from __future__ import annotations

import struct
from pathlib import Path

import numpy as np

try:                                    # пакет лежит рядом (reskin_tools/)
    from . import dxtc
except ImportError:                     # запуск скриптом напрямую
    import dxtc

VTF_MAGIC = b"VTF\x00"
HEADER_SIZE = 96
RSRC_LOW_RES = 0x01
RSRC_IMAGE = 0x30

FORMATS = {
    "RGBA8888": 0, "ABGR8888": 1, "RGB888": 2, "BGR888": 3, "RGB565": 4,
    "I8": 5, "IA88": 6, "A8": 8, "ARGB8888": 11, "BGRA8888": 12,
    "DXT1": 13, "DXT3": 14, "DXT5": 15, "DXT1_ONEBITALPHA": 20,
}
FORMAT_NAMES = {v: k for k, v in FORMATS.items()}

FLAGS = {
    "POINTSAMPLE": 0x1, "TRILINEAR": 0x2, "CLAMPS": 0x4, "CLAMPT": 0x8,
    "ANISOTROPIC": 0x10, "HINT_DXT5": 0x20, "SRGB": 0x40, "NORMAL": 0x80,
    "NOMIP": 0x100, "NOLOD": 0x200, "ALLMIPS": 0x400, "PROCEDURAL": 0x800,
    "ONEBITALPHA": 0x1000, "EIGHTBITALPHA": 0x2000, "ENVMAP": 0x4000,
    "NODEBUGOVERRIDE": 0x20000, "SINGLECOPY": 0x40000, "NODEPTHBUFFER": 0x800000,
    "CLAMPU": 0x1000000, "VERTEXTEXTURE": 0x2000000, "SSBUMP": 0x4000000,
}


# --------------------------------------------------------------------- mips

def mip_dims(width: int, height: int, level: int) -> tuple[int, int]:
    return max(1, width >> level), max(1, height >> level)


def mip_count(width: int, height: int) -> int:
    import math
    return int(math.floor(math.log2(max(width, height)))) + 1


def downscale(img: np.ndarray, w: int, h: int) -> np.ndarray:
    """BOX-усреднение: точное среднее по ячейке, а не «пиксель через один»."""
    img = np.asarray(img, np.uint8)
    H, W = img.shape[:2]
    if (H, W) == (h, w):
        return img.copy()
    ch = img.shape[2] if img.ndim == 3 else 1
    img = img.reshape(H, W, ch)
    if H % h == 0 and W % w == 0:                      # степень двойки — быстрый точный путь
        fy, fx = H // h, W // w
        mean = img.reshape(h, fy, w, fx, ch).mean(axis=(1, 3))
        return np.rint(mean).clip(0, 255).astype(np.uint8)
    from PIL import Image                              # произвольный размер — через Pillow
    mode = {1: "L", 3: "RGB", 4: "RGBA"}[ch]
    out = Image.fromarray(img[:, :, 0] if ch == 1 else img, mode).resize((w, h), Image.BOX)
    arr = np.asarray(out, np.uint8)
    return arr if arr.ndim == 3 else arr[:, :, None]


def build_mips(img: np.ndarray, levels: int) -> list[np.ndarray]:
    """Цепочка mip0..mipN-1 (от большого к маленькому)."""
    h, w = img.shape[:2]
    return [img if (lv == 0) else downscale(img, *mip_dims(w, h, lv))
            for lv in range(levels)]


def encode_mip(img: np.ndarray, fmt: str) -> bytes:
    h, w = img.shape[:2]
    if fmt == "DXT1":
        return dxtc.encode_dxt1(img)
    if fmt == "DXT5":
        return dxtc.encode_dxt5(img)
    if fmt == "RGBA8888":
        rgba = dxtc._ensure_rgba(img)
        return rgba.tobytes()
    raise ValueError(f"не поддерживаемый формат записи: {fmt}")


def decode_mip(data: bytes, size: tuple[int, int], fmt: str) -> np.ndarray:
    w, h = size
    if fmt == "DXT1":
        rgb = dxtc.decode_dxt1(data, (w, h))
        return np.concatenate([rgb, np.full(rgb.shape[:2] + (1,), 255, np.uint8)], -1)
    if fmt == "DXT5":
        return dxtc.decode_dxt5(data, (w, h))
    if fmt == "RGBA8888":
        return np.frombuffer(data, np.uint8).reshape(h, w, 4).copy()
    raise ValueError(f"не поддерживаемый формат чтения: {fmt}")


# --------------------------------------------------------------------- writer

def write_vtf(path: str | Path, img: np.ndarray, fmt: str = "DXT1",
              *, mips: bool = True, thumbnail: bool = True,
              flags: int | None = None, reflectivity: tuple[float, float, float] | None = None,
              bump_scale: float = 1.0) -> Path:
    """Собирает .vtf v7.3 из RGBA-изображения (H,W,3|4)."""
    path = Path(path)
    img = np.asarray(img, np.uint8)
    if img.ndim != 3 or img.shape[2] not in (3, 4):
        raise ValueError(f"ожидался массив (H,W,3|4): {img.shape}")
    rgba = dxtc._ensure_rgba(img)
    h, w = rgba.shape[:2]
    if w % 4 or h % 4:
        raise ValueError(f"для DXT стороны должны быть кратны 4, получено {w}x{h}")

    levels = mip_count(w, h) if mips else 1
    chain = build_mips(rgba, levels)

    if flags is None:
        flags = 0
        if fmt == "DXT5":
            flags |= FLAGS["HINT_DXT5"]
        if rgba[..., 3].min() < 255 and fmt == "DXT5":
            flags |= FLAGS["EIGHTBITALPHA"]
    if not mips:
        flags |= FLAGS["NOMIP"]

    # --- данные -------------------------------------------------------------
    # mipmap'ы пишем от меньшего к большему: движок так и ожидает (VTF, в отличие от DDS)
    hi_parts = [encode_mip(m, fmt) for m in reversed(chain)]
    hi_data = b"".join(hi_parts)

    thumb_data = b""
    tw = th = 0
    thumb_fmt = -1
    if thumbnail:
        thumb_img = downscale(rgba, 16, 16)
        thumb_fmt = FORMATS["DXT5"] if (fmt == "DXT5") else FORMATS["DXT1"]
        thumb_data = encode_mip(thumb_img, FORMAT_NAMES[thumb_fmt])
        tw, th = 16, 16

    if reflectivity is None:
        # Source-подобная оценка: среднее по текстуре * 0.75 (VRAD-reflectivity)
        avg = rgba[..., :3].mean(axis=(0, 1)) / 255.0 * 0.75
        reflectivity = (float(avg[0]), float(avg[1]), float(avg[2]))

    hdr_end = HEADER_SIZE
    low_off = hdr_end if thumbnail else 0
    img_off = hdr_end + len(thumb_data)

    entries = []
    if thumbnail:
        entries.append((RSRC_LOW_RES, low_off))
    entries.append((RSRC_IMAGE, img_off))
    entries.sort(key=lambda e: e[0])          # по возрастанию type — иначе файл может не прочитаться
    n_res = len(entries)
    if 80 + n_res * 8 > HEADER_SIZE:
        raise ValueError("слишком много ресурсов для заголовка 96 байт")

    hdr = bytearray(HEADER_SIZE)
    hdr[0:4] = VTF_MAGIC
    struct.pack_into("<2i", hdr, 4, 7, 3)
    struct.pack_into("<i", hdr, 12, HEADER_SIZE)
    struct.pack_into("<2H", hdr, 16, w, h)
    struct.pack_into("<I", hdr, 20, int(flags))
    struct.pack_into("<2H", hdr, 24, 1, 0)                     # frames, startFrame
    struct.pack_into("<3f", hdr, 32, *reflectivity)
    struct.pack_into("<f", hdr, 48, float(bump_scale))
    struct.pack_into("<i", hdr, 52, FORMATS[fmt])
    hdr[56] = levels
    struct.pack_into("<i", hdr, 57, thumb_fmt)
    hdr[61], hdr[62] = tw, th
    struct.pack_into("<H", hdr, 63, 1)                         # depth
    struct.pack_into("<I", hdr, 68, n_res)
    for i, (t, off) in enumerate(entries):
        struct.pack_into("<2I", hdr, 80 + i * 8, t, off)

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(hdr) + thumb_data + hi_data)
    return path


# --------------------------------------------------------------------- reader

def read_vtf(path: str | Path) -> dict:
    data = Path(path).read_bytes()
    if data[:4] != VTF_MAGIC:
        raise ValueError(f"{path}: это не VTF")
    major, minor = struct.unpack_from("<2i", data, 4)
    hdr_size = struct.unpack_from("<i", data, 12)[0]
    w, h = struct.unpack_from("<2H", data, 16)
    flags, = struct.unpack_from("<I", data, 20)
    frames, start_frame = struct.unpack_from("<2H", data, 24)
    reflect = struct.unpack_from("<3f", data, 32)
    bump, = struct.unpack_from("<f", data, 48)
    fmt = struct.unpack_from("<i", data, 52)[0]
    mips = data[56]
    thumb_fmt = struct.unpack_from("<i", data, 57)[0]
    tw, th = data[61], data[62]
    depth, = struct.unpack_from("<H", data, 63)
    n_res, = struct.unpack_from("<I", data, 68)
    out = {"version": (major, minor), "header_size": hdr_size, "width": w, "height": h,
           "flags": flags, "frames": frames, "start_frame": start_frame,
           "reflectivity": reflect, "bump_scale": bump,
           "format": FORMAT_NAMES.get(fmt, fmt), "mips": mips,
           "thumb_format": FORMAT_NAMES.get(thumb_fmt, thumb_fmt), "thumb": (tw, th),
           "depth": depth, "resources": [], "size": len(data)}
    if minor >= 3:
        base = 80
        for i in range(n_res):
            t, v = struct.unpack_from("<2I", data, base + i * 8)
            out["resources"].append({"type": hex(t), "value": v})
    return out


def decode_vtf_mip0(path: str | Path, meta: dict | None = None) -> np.ndarray:
    """Возвращает (H,W,4) из mip0 — для самопроверки собранного пака."""
    meta = meta or read_vtf(path)
    data = Path(path).read_bytes()
    img_off = None
    for r in meta["resources"]:
        if r["type"] == hex(RSRC_IMAGE):
            img_off = r["value"]
    if img_off is None:
        raise ValueError("в файле нет ресурса high-res image")
    w, h, fmt, mips = meta["width"], meta["height"], meta["format"], meta["mips"]
    # mip0 лежит последним в блоке high-res
    total = sum(dxtc.block_size(*mip_dims(w, h, lv), fmt) for lv in range(mips))
    mip0_size = dxtc.block_size(w, h, fmt)
    chunk = data[img_off + total - mip0_size: img_off + total]
    return decode_mip(chunk, (w, h), fmt)


def _cli(argv: list[str] | None = None) -> int:
    """python -m reskin_tools.vtf файл.vtf [ещё...] — быстрый осмотр заголовка."""
    import argparse
    ap = argparse.ArgumentParser(description="Дамп заголовка VTF")
    ap.add_argument("files", nargs="+")
    ap.add_argument("--decode", action="store_true", help="декодировать mip0 и сохранить .png рядом")
    args = ap.parse_args(argv)
    for f in args.files:
        try:
            m = read_vtf(f)
        except Exception as exc:
            print(f"{f}: ошибка {exc}")
            continue
        print(f"{f}\n  v{m['version'][0]}.{m['version'][1]}  {m['width']}x{m['height']}  "
              f"{m['format']}  mips={m['mips']}  thumb={m['thumb'][0]}x{m['thumb'][1]} {m['thumb_format']}  "
              f"flags={m['flags']:#x}  resources={[(r['type'], r['value']) for r in m['resources']]}  "
              f"{m['size']/1024:.1f} KiB")
        if args.decode:
            from PIL import Image
            img = decode_vtf_mip0(f, m)
            out = str(f).rsplit(".", 1)[0] + ".png"
            Image.fromarray(img, "RGBA").save(out)
            print(f"  → {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
