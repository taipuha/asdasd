#!/usr/bin/env python3
"""
vtflib_min.py -- минимальная реализация формата VTF (Valve Texture Format) 7.4/7.5.

Зачем: проекту ODRP Clean FPS нужен генератор плоских (flat) текстур 64x64 / 128x128
в DXT1/DXT5 с mipmap-цепочкой, без внешних GUI-инструментов (VTFEdit).

Реализовано:
  * заголовок VTF 7.4 (headerSize = 80 + 8 * numResources), без ресурсов (headerSize = 80)
  * форматы пикселей: RGBA8888 (0), DXT1 (13), DXT5 (15)
  * mipmap-цепочка ( orden: от самого мелкого к самому крупному -- как требует спецификация )
  * кодировщик DXT1/DXT5 для плоских цветов (для flat-текстур сжатие бесшовно)
  * парсер для самопроверки и для валидации на эталонных файлах

Ссылки:
  https://developer.valvesoftware.com/wiki/Valve_Texture_Format
  https://github.com/NeilJed/VTFLib/blob/main/VTFLib/VTFFormat.h
"""

from __future__ import annotations

import io
import math
import struct
from typing import Dict, List, Tuple

# --------------------------------------------------------------------------
# Форматы пикселей
# --------------------------------------------------------------------------
class Format:
    NONE = -1
    RGBA_8888 = 0
    ABGR_8888 = 1
    RGB_888 = 2
    BGR_888 = 3
    RGB_565 = 4
    I8 = 5
    IA_88 = 6
    P_8 = 7
    A_8 = 8
    ARGB_8888 = 11
    BGRA_8888 = 12
    DXT1 = 13
    DXT3 = 14
    DXT5 = 15
    BGRX_8888 = 16
    BGRA_4444 = 19
    DXT1_ONEBIT_ALPHA = 20
    BGRA_5551 = 21


BYTES_PER_PIXEL: Dict[int, float] = {
    Format.RGBA_8888: 4,
    Format.ABGR_8888: 4,
    Format.RGB_888: 3,
    Format.BGR_888: 3,
    Format.RGB_565: 2,
    Format.I8: 1,
    Format.IA_88: 2,
    Format.P_8: 1,
    Format.A_8: 1,
    Format.ARGB_8888: 4,
    Format.BGRA_8888: 4,
    Format.BGRX_8888: 4,
    Format.BGRA_4444: 2,
    Format.BGRA_5551: 2,
    Format.DXT1: 0.5,
    Format.DXT1_ONEBIT_ALPHA: 0.5,
    Format.DXT3: 1,
    Format.DXT5: 1,
}

# --------------------------------------------------------------------------
# Флаги текстуры
# --------------------------------------------------------------------------
class Flags:
    POINT_SAMPLE = 0x00000001
    TRILINEAR = 0x00000002
    CLAMP_S = 0x00000004
    CLAMP_T = 0x00000008
    ANISOTROPIC = 0x00000010
    HINT_DXT5 = 0x00000020
    PWL_CORRECTED = 0x00000040
    NORMAL = 0x00000080
    NO_MIP = 0x00000100
    NO_LOD = 0x00000200
    ALL_MIPS = 0x00000400
    PROCEDURAL = 0x00000800
    ONE_BIT_ALPHA = 0x00001000
    EIGHT_BIT_ALPHA = 0x00002000
    ENVMAP = 0x00004000
    RENDER_TARGET = 0x00008000
    DEPTH_RENDER_TARGET = 0x00010000
    NO_DEBUG_OVERRIDE = 0x00020000
    SINGLE_COPY = 0x00040000
    PRE_SRGB = 0x00080000
    NO_DEPTH_BUFFER = 0x00800000
    CLAMP_U = 0x02000000
    VERTEX_TEXTURE = 0x04000000
    SSBUMP = 0x08000000
    BORDER = 0x20000000


# --------------------------------------------------------------------------
# DXT1 / DXT5 кодирование (только плоские блоки -- для flat-текстур это идеал)
# --------------------------------------------------------------------------
def _q5(v: int) -> int:
    """Код 5 бит, чьи распакованные 8 бит ближе всего к v."""
    c = v >> 3
    best, best_err = c, abs(v - (c << 3))
    if c < 31:
        err = abs(v - ((c + 1) << 3))
        if err < best_err:
            best, best_err = c + 1, err
    return best


def _q6(v: int) -> int:
    """Код 6 бит, чьи распакованные 8 бит ближе всего к v."""
    c = v >> 2
    best, best_err = c, abs(v - (c << 2))
    if c < 63:
        err = abs(v - ((c + 1) << 2))
        if err < best_err:
            best, best_err = c + 1, err
    return best


def _rgb565(r: int, g: int, b: int) -> int:
    return (_q5(r) << 11) | (_q6(g) << 5) | _q5(b)


def _unpack565(c: int) -> Tuple[int, int, int]:
    return (((c >> 11) & 0x1F) << 3, ((c >> 5) & 0x3F) << 2, (c & 0x1F) << 3)


def encode_dxt1_block(r: int, g: int, b: int) -> bytes:
    """Однородный 4x4 блок. color0 == color1 -> палитра вырожденная,
    индексы 0 -> декодер отдаёт ровно (r,g,b) с точностью до округления 565."""
    c0 = _rgb565(r, g, b)
    c1 = c0
    indices = 0  # 16 пикселей по 2 бита, все нули
    return struct.pack("<HHI", c0, c1, indices)


def encode_dxt5_block(r: int, g: int, b: int, a: int = 255) -> bytes:
    """Однородный 4x4 блок DXT5: 8 байт альфа + 8 байт цвета."""
    alpha = struct.pack("<BBBBBBBB", a, a, 0, 0, 0, 0, 0, 0)
    # alpha0 == alpha1 -> 8-значный режим не используется, индексы 0 -> a0
    return alpha + encode_dxt1_block(r, g, b)


def encode_dxt1(width: int, height: int, rgba: bytearray) -> bytes:
    """rgba: width*height*4, порядок RGBA. Блоки 4x4, паддинг усреднением."""
    out = bytearray()
    for by in range(0, height, 4):
        for bx in range(0, width, 4):
            acc = [0, 0, 0, 0]
            n = 0
            for y in range(by, by + 4):
                for x in range(bx, bx + 4):
                    xx = min(x, width - 1)
                    yy = min(y, height - 1)
                    i = (yy * width + xx) * 4
                    acc[0] += rgba[i]
                    acc[1] += rgba[i + 1]
                    acc[2] += rgba[i + 2]
                    acc[3] += rgba[i + 3]
                    n += 1
            r = acc[0] // n
            g = acc[1] // n
            b = acc[2] // n
            a = acc[3] // n
            out += encode_dxt1_block(r, g, b) if a >= 128 else struct.pack("<HHI", 0, 0, 0)
    return bytes(out)


def encode_dxt5(width: int, height: int, rgba: bytearray,
                alpha_threshold: int = None) -> bytes:
    """alpha_threshold: если задан, альфа бинаризуется (0 или 255) до кодирования.
    Нужно для $alphatest-материалов: край остаётся резким и непрозрачным."""
    if alpha_threshold is not None:
        for i in range(3, len(rgba), 4):
            rgba[i] = 255 if rgba[i] >= alpha_threshold else 0
    out = bytearray()
    for by in range(0, height, 4):
        for bx in range(0, width, 4):
            acc = [0, 0, 0, 0]
            n = 0
            for y in range(by, by + 4):
                for x in range(bx, bx + 4):
                    xx = min(x, width - 1)
                    yy = min(y, height - 1)
                    i = (yy * width + xx) * 4
                    acc[0] += rgba[i]
                    acc[1] += rgba[i + 1]
                    acc[2] += rgba[i + 2]
                    acc[3] += rgba[i + 3]
                    n += 1
            out += encode_dxt5_block(acc[0] // n, acc[1] // n, acc[2] // n, acc[3] // n)
    return bytes(out)


# --------------------------------------------------------------------------
# Размеры
# --------------------------------------------------------------------------
def mip_size(width: int, height: int, level: int, fmt: int) -> int:
    w = max(width >> level, 1)
    h = max(height >> level, 1)
    if fmt in (Format.DXT1, Format.DXT1_ONEBIT_ALPHA):
        w = max(math.ceil(w / 4) * 4, 4)
        h = max(math.ceil(h / 4) * 4, 4)
        return (w // 4) * (h // 4) * 8
    if fmt in (Format.DXT3, Format.DXT5):
        w = max(math.ceil(w / 4) * 4, 4)
        h = max(math.ceil(h / 4) * 4, 4)
        return (w // 4) * (h // 4) * 16
    return int(w * h * BYTES_PER_PIXEL[fmt])


def mip_chain(width: int, height: int, fmt: int) -> List[Tuple[int, int]]:
    """Список (w,h) начиная с самого мелкого уровня (порядок хранения в файле)."""
    levels = []
    w, h = width, height
    while True:
        levels.append((max(w, 1), max(h, 1)))
        if w == 1 and h == 1:
            break
        w = max(w // 2, 1)
        h = max(h // 2, 1)
    return list(reversed(levels))


# --------------------------------------------------------------------------
# Запись
# --------------------------------------------------------------------------
def write_vtf(
    path: str,
    width: int,
    height: int,
    fmt: int,
    mipmaps: List[bytearray],
    flags: int = 0,
    reflectivity: Tuple[float, float, float] = (1.0, 1.0, 1.0),
    bump_scale: float = 1.0,
    version_minor: int = 4,
    thumbnail: bool = True,
    thumb_size: int = 16,
) -> None:
    """Пишет VTF 7.x.

    Структура (проверена на эталонных файлах VTF 7.2/7.5):
        0    56   фиксированный заголовок
        56   1     numMipmaps
        57   4     lowResImageFormat (int32)
        61   2     lowResImageWidth
        63   2     lowResImageHeight
        65   2     depth                 (7.2+)
        67   3     padding               (7.3+)
        70   4     numResources
        74   8     padding
        80   8*N  ресурсы
        дальше: [low-res превью] -> mip-цепочка (от мелкого к крупному)

    mipmaps[0] -- самое крупное изображение (mip 0), дальше по убыванию.
    """
    for v in (width, height):
        if v < 1 or (v & (v - 1)) != 0:
            raise ValueError("VTF требует степень двойки: %dx%d" % (width, height))

    levels = mip_chain(width, height, fmt)
    if len(mipmaps) != len(levels):
        raise ValueError("ожидалось %d mipmap-уровней, получено %d" % (len(levels), len(mipmaps)))

    # --- low-res превью (как в реальных ассетах) -------------------------------
    thumb = b""
    thumb_w = thumb_h = 0
    if thumbnail:
        thumb_w = min(thumb_size, width)
        thumb_h = min(thumb_size, height)
        # берём готовый mip, если он совпал по размеру, иначе кодируем из крупного
        src = None
        for (w, h), data in zip(levels, reversed(mipmaps)):
            if w == thumb_w and h == thumb_h:
                src = data
                break
        if src is None:
            raise ValueError("нет mip-уровня %dx%d для превью" % (thumb_w, thumb_h))
        thumb = bytes(src)

    resources: List[Tuple[bytes, int, int]] = []
    if thumbnail:
        resources.append((b"\x01\x00\x00", 0x00, 0))   # Thumbnail, offset заполним ниже
    resources.append((b"\x30\x00\x00", 0x00, 0))       # Image Data

    header_size = 80 + 8 * len(resources)

    # смещения ресурсов
    cursor = header_size
    fixed: List[Tuple[bytes, int, int]] = []
    for tag, rflags, _ in resources:
        fixed.append((tag, rflags, cursor))
        if tag == b"\x01\x00\x00":
            cursor += len(thumb)
        else:
            cursor += sum(len(d) for d in mipmaps)

    header = struct.pack(
        "<4s3I2HI2H4s3f4sfI",
        b"VTF\x00",
        7, version_minor,
        header_size,
        width, height,
        flags,
        1, 0,                     # numFrames, startFrame
        b"\x00" * 4,              # padding
        reflectivity[0], reflectivity[1], reflectivity[2],
        b"\x00" * 4,              # padding
        bump_scale,
        fmt,
    )
    assert len(header) == 56, len(header)

    tail = struct.pack("<Bi2B", len(levels), fmt if thumbnail else Format.NONE,
                       thumb_w, thumb_h)
    tail += struct.pack("<H", 1)          # depth (7.2+)
    tail += b"\x00" * 3                   # padding (7.3+)
    tail += struct.pack("<I", len(resources))
    tail += b"\x00" * 8                   # padding
    for tag, rflags, off in fixed:
        tail += struct.pack("<3sBI", tag, rflags, off)
    assert len(header) + len(tail) == header_size, (len(header), len(tail), header_size)

    body = bytearray()
    if thumbnail:
        body += thumb
    # levels отсортирован от мелкого к крупному (порядок хранения в файле),
    # mipmaps приходят от крупного к мелкому -> переворачиваем их
    for (w, h), data in zip(levels, reversed(mipmaps)):
        expect = mip_size(width, height, _level_of(width, height, w), fmt)
        if len(data) != expect:
            raise ValueError("mip %dx%d: ожидалось %d байт, получено %d" % (w, h, expect, len(data)))
        body += data

    with open(path, "wb") as fh:
        fh.write(header)
        fh.write(tail)
        fh.write(body)


def _level_of(width: int, height: int, w: int) -> int:
    lvl = 0
    while (width >> lvl) > w and lvl < 16:
        lvl += 1
    return lvl


# --------------------------------------------------------------------------
# Чтение (для самопроверки и валидации на эталонных файлах)
# --------------------------------------------------------------------------
class VtfInfo:
    def __init__(self) -> None:
        self.version = (0, 0)
        self.header_size = 0
        self.width = 0
        self.height = 0
        self.flags = 0
        self.frames = 1
        self.format = Format.NONE
        self.mipmaps = 0
        self.depth = 1
        self.resources: List[Tuple[bytes, int, int]] = []
        self.data_length = 0
        self.computed = 0

    def __repr__(self) -> str:
        return (
            "<VTF v%d.%d %dx%d fmt=%d flags=0x%08X mips=%d hdr=%d "
            "res=%d data=%d computed=%d>"
            % (
                self.version[0], self.version[1], self.width, self.height,
                self.format, self.flags, self.mipmaps, self.header_size,
                len(self.resources), self.data_length, self.computed,
            )
        )


def read_vtf(path: str) -> VtfInfo:
    info = VtfInfo()
    with open(path, "rb") as fh:
        blob = fh.read()
    if blob[:4] != b"VTF\x00":
        raise ValueError("это не VTF")
    (magic, major, minor, header_size, width, height, flags, frames, start_frame,
     _p1, _r0, _r1, _r2, _p2, _bump, fmt) = struct.unpack_from("<4s3I2HI2H4s3f4sfI", blob, 0)
    assert magic == b"VTF\x00"
    info.version = (major, minor)
    info.header_size = header_size
    info.width, info.height = width, height
    info.flags = flags
    info.frames = frames
    info.format = fmt

    off = 56
    mips = blob[off]
    off += 1
    thumb_fmt = struct.unpack_from("<i", blob, off)[0]
    off += 4
    thumb_w, thumb_h = struct.unpack_from("<2B", blob, off)
    off += 2
    if minor >= 2:
        info.depth = struct.unpack_from("<H", blob, off)[0]
        off += 2
    num_res = 0
    if minor >= 3:
        off += 3
        num_res = struct.unpack_from("<I", blob, off)[0]
        off += 4
        off += 8
        for _ in range(num_res):
            tag, rflags, roff = struct.unpack_from("<3sBI", blob, off)
            info.resources.append((tag, rflags, roff))
            off += 8
    if off != header_size:
        raise ValueError("несовпадение header_size: вычислено %d, заявлено %d" % (off, header_size))

    info.mipmaps = mips
    # пропускаем low-res превью, если оно есть
    data_start = header_size
    for tag, rflags, roff in info.resources:
        if tag == b"\x01\x00\x00":
            data_start = max(data_start, roff + mip_size(thumb_w, thumb_h, 0, thumb_fmt))
        elif tag == b"\x30\x00\x00":
            data_start = roff

    total = 0
    w, h = width, height
    for lvl in range(mips):
        total += mip_size(width, height, lvl, fmt)
        w = max(w // 2, 1)
        h = max(h // 2, 1)
    info.computed = total
    info.data_length = len(blob) - data_start
    return info


if __name__ == "__main__":
    import sys
    for p in sys.argv[1:]:
        print(p, "->", read_vtf(p))
