"""Кодирование/декодирование блоков BC1 (DXT1) и BC3 (DXT5) на чистом numpy.

Нужен для конвейера рескина: Source берёт текстуры из .vtf, а весит всё сжатие
DXT. Нативные библиотеки (NVDXT / libtxc_dxtn / DirectXTex) не требуются —
сборка работает на любой машине с Python + Pillow + numpy.

Блок = 4x4 пикселя:
  BC1 -> 8 байт: uint16 c0, uint16 c1 (RGB565) + 32 бита индексов (4 строки x 8 бит)
  BC3 -> 16 байт: 8 байт альфы (a0, a1, 48 бит индексов) + 8 байт BC1

Два нюанса формата, зашитые здесь:
  * BC1 при c0 <= c1 переходит в режим 1-битной альфы (индекс 3 = прозрачный).
    Для карты это дырки в текстуре, поэтому кодировщик жёстко держит c0 > c1.
  * Индексы укладываются LSB-первым: пиксель (r,c) блока занимает биты
    8*r + 2*c (BC1) или 3*(r*4+c) (альфа BC3).
"""

from __future__ import annotations

import numpy as np

__all__ = ["encode_dxt1", "encode_dxt5", "decode_dxt1", "decode_dxt5",
           "block_size", "block_count"]


# --------------------------------------------------------------------- helpers

def _pack_bits(fields: list[tuple[np.ndarray, int]], nbytes: int) -> np.ndarray:
    """Собирает LSB-first битовые поля в (n, nbytes) uint8."""
    n = len(fields[0][0])
    acc = np.zeros(n, np.uint64)
    shift = 0
    for value, width in fields:
        mask = np.uint64((1 << width) - 1) if width < 64 else np.uint64(0xFFFFFFFFFFFFFFFF)
        acc |= (value.astype(np.uint64) & mask) << np.uint64(shift)
        shift += width
    out = np.empty((n, nbytes), np.uint8)
    for b in range(nbytes):
        out[:, b] = ((acc >> np.uint64(8 * b)) & np.uint64(0xFF)).astype(np.uint8)
    return out


def rgb888_to_565(rgb: np.ndarray) -> np.ndarray:
    """(...,3) uint8 -> uint16 RGB565."""
    rgb = np.asarray(rgb)
    r = (rgb[..., 0].astype(np.uint16) >> 3) << 11
    g = (rgb[..., 1].astype(np.uint16) >> 2) << 5
    b = rgb[..., 2].astype(np.uint16) >> 3
    return (r | g | b).astype(np.uint16)


def rgb565_to_888(c565: np.ndarray) -> np.ndarray:
    """uint16 RGB565 -> (...,3) uint8 с корректной растяжкой бит."""
    c = np.asarray(c565, np.uint16)
    r = ((c >> 11) & 0x1F).astype(np.uint16)
    g = ((c >> 5) & 0x3F).astype(np.uint16)
    b = (c & 0x1F).astype(np.uint16)
    return np.stack([(r << 3) | (r >> 2), (g << 2) | (g >> 4), (b << 3) | (b >> 2)],
                    axis=-1).astype(np.uint8)


def block_count(width: int, height: int) -> int:
    return max(1, (width + 3) // 4) * max(1, (height + 3) // 4)


def block_size(width: int, height: int, fmt: str) -> int:
    """Размер mip-уровня w x h в байтах для формата VTF."""
    if fmt in ("RGBA8888", "BGRA8888", "ARGB8888", "ABGR8888"):
        return width * height * 4
    if fmt in ("RGB888", "BGR888"):
        return width * height * 3
    if fmt in ("I8", "A8"):
        return width * height
    if fmt in ("DXT1", "DXT1_ONEBITALPHA"):
        return block_count(width, height) * 8
    if fmt in ("DXT3", "DXT5"):
        return block_count(width, height) * 16
    raise ValueError(f"неизвестный формат {fmt}")


def _to_blocks(rgba: np.ndarray) -> np.ndarray:
    """(H,W,4) uint8 -> (n,16,4). Края дополняются репликацией (mip'ы мельче 4x4)."""
    h, w = rgba.shape[:2]
    bh, bw = max(1, (h + 3) // 4), max(1, (w + 3) // 4)
    pad_h, pad_w = bh * 4, bw * 4
    if pad_h > h:
        rgba = np.concatenate([rgba, np.repeat(rgba[h - 1:h], pad_h - h, axis=0)], axis=0)
    if pad_w > w:
        rgba = np.concatenate([rgba, np.repeat(rgba[:, w - 1:w], pad_w - w, axis=1)], axis=1)
    return (rgba.reshape(bh, 4, bw, 4, 4)
            .transpose(0, 2, 1, 3, 4)
            .reshape(-1, 16, 4))


# ------------------------------------------------------------------- BC1/DXT1

def _palette4(c0: np.ndarray, c1: np.ndarray) -> np.ndarray:
    """Палитра 4 цветов BC1 (режим c0 > c1). Вход (n,) uint16 565 -> (n,4,3) uint8."""
    a = rgb565_to_888(c0).astype(np.int16)
    b = rgb565_to_888(c1).astype(np.int16)
    return np.stack([a, b, (2 * a + b) // 3, (a + 2 * b) // 3], axis=1).astype(np.uint8)


def _fix_order(c0: np.ndarray, c1: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Гарантирует строгое c0 > c1 (иначе движок включит 1-битную альфу)."""
    hi = np.maximum(c0, c1).astype(np.uint16)
    lo = np.minimum(c0, c1).astype(np.uint16)
    same = hi == lo
    if np.any(same):
        lo = np.where(same & (hi > 0), (hi - 1).astype(np.uint16), lo)
        hi = np.where(same & ~hi.astype(bool), np.uint16(1), hi)
    return hi, lo


def _encode_color(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(n,16,3) uint8 -> (c0, c1, индексы (n,16) uint8)."""
    n = rgb.shape[0]
    x = rgb.astype(np.float32)
    mean = x.mean(axis=1, keepdims=True)
    y = x - mean

    # --- вариант A: главная ось ковариации (PCA), даёт минимум среднеквадратичной ошибки
    cov = np.einsum("nki,nkj->nij", y, y) / 16.0
    cov[:, np.arange(3), np.arange(3)] += 1e-3
    try:
        _, vecs = np.linalg.eigh(cov.astype(np.float64))
        axis = vecs[:, :, -1].astype(np.float32)
    except np.linalg.LinAlgError:
        axis = np.zeros((n, 3), np.float32)
        axis[:, 0] = 1.0
    t = (y * axis[:, None, :]).sum(axis=-1)
    tmin, tmax = t.min(axis=1)[:, None], t.max(axis=1)[:, None]
    e0a = np.clip(mean[:, 0, :] + axis * tmax, 0, 255).astype(np.uint8)
    e1a = np.clip(mean[:, 0, :] + axis * tmin, 0, 255).astype(np.uint8)

    # --- вариант B: самые светлый и тёмный пиксели (устойчив на шуме типа асфальта)
    lum = (0.299 * x[..., 0] + 0.587 * x[..., 1] + 0.114 * x[..., 2])
    i_hi = np.argmax(lum, axis=1)
    i_lo = np.argmin(lum, axis=1)
    rows = np.arange(n)
    e0b = rgb[rows, i_hi]
    e1b = rgb[rows, i_lo]

    def candidate(e0: np.ndarray, e1: np.ndarray):
        cc0, cc1 = _fix_order(rgb888_to_565(e0), rgb888_to_565(e1))
        pal = _palette4(cc0, cc1).astype(np.int16)
        err = ((x[:, :, None, :].astype(np.int16) - pal[:, None, :, :]) ** 2).sum(axis=-1)
        return err.min(axis=-1).sum(axis=1), cc0, cc1, err.argmin(axis=-1).astype(np.uint8)

    sse_a, c0_a, c1_a, idx_a = candidate(e0a, e1a)
    sse_b, c0_b, c1_b, idx_b = candidate(e0b, e1b)
    take = sse_a <= sse_b                      # выбираем вариант с меньшей ошибкой на блок
    return (np.where(take, c0_a, c0_b), np.where(take, c1_a, c1_b),
            np.where(take[:, None], idx_a, idx_b))


def encode_bc1_blocks(rgb: np.ndarray) -> np.ndarray:
    """(n,16,3) uint8 -> (n,8) uint8."""
    c0, c1, idx = _encode_color(rgb)
    rows = np.zeros(len(idx), np.uint64)
    for r in range(4):
        row = (idx[:, 4 * r].astype(np.uint64)
               | (idx[:, 4 * r + 1].astype(np.uint64) << 2)
               | (idx[:, 4 * r + 2].astype(np.uint64) << 4)
               | (idx[:, 4 * r + 3].astype(np.uint64) << 6))
        rows |= row << np.uint64(8 * r)
    return _pack_bits([(c0, 16), (c1, 16), (rows, 32)], 8)


def encode_dxt1(img: np.ndarray) -> bytes:
    """(H,W,3|4) uint8 -> сырой DXT1-стрим. Размер обязан быть кратен 4."""
    rgba = _ensure_rgba(img)
    blocks = _to_blocks(rgba)[..., :3]
    return encode_bc1_blocks(blocks).tobytes()


def decode_bc1_blocks(data: np.ndarray) -> np.ndarray:
    """(n,8) uint8 -> (n,16,3) uint8 (в режиме 1-битной альфы индекс 3 = чёрный)."""
    n = data.shape[0]
    d = data.astype(np.uint32)
    c0 = (d[:, 0] | (d[:, 1] << 8)).astype(np.uint16)
    c1 = (d[:, 2] | (d[:, 3] << 8)).astype(np.uint16)
    rows = np.zeros(n, np.uint32)
    for i in range(4):
        rows |= (d[:, 4 + i] << np.uint32(8 * i))
    pal = _palette4(c0, c1).astype(np.int16)
    three = c0.astype(np.uint32) <= c1.astype(np.uint32)
    if np.any(three):
        mid = ((rgb565_to_888(c0).astype(np.int16) + rgb565_to_888(c1).astype(np.int16)) // 2)
        pal[three, 2] = mid[three].astype(np.uint8)
        pal[three, 3] = 0
    out = np.empty((n, 16, 3), np.uint8)
    for p in range(16):
        idx = ((rows >> np.uint32(8 * (p // 4) + 2 * (p % 4))) & 3).astype(np.int64)
        out[:, p] = pal[np.arange(n), idx]
    return out


def decode_dxt1(data: bytes | np.ndarray, size: tuple[int, int]) -> np.ndarray:
    w, h = size
    arr = np.frombuffer(data, np.uint8) if isinstance(data, (bytes, bytearray)) else data
    n = block_count(w, h)
    blocks = decode_bc1_blocks(arr[:n * 8].reshape(n, 8))
    return _blocks_to_image(blocks, (w, h), 3)


# ------------------------------------------------------------------- BC3/DXT5

def _alpha_palette(a0: np.ndarray, a1: np.ndarray) -> np.ndarray:
    """Палитра альфы BC3: (n,) uint8 -> (n,8) uint8."""
    A0 = a0.astype(np.int32)
    A1 = a1.astype(np.int32)
    eight = A0 > A1
    p = np.zeros((len(a0), 8), np.int32)
    p[:, 0] = A0
    p[:, 1] = A1
    eight_vals = np.stack([((8 - i) * A0 + i * A1) // 7 for i in range(2, 8)], axis=1)
    six = [np.where(j == 1, (5 * A0 + A1) // 6,
          np.where(j == 2, (4 * A0 + 2 * A1) // 6,
          np.where(j == 3, (2 * A0 + 4 * A1) // 6,
                   (A0 + 5 * A1) // 6))) for j in range(1, 5)]
    six_vals = np.stack([six[0], six[1], six[2], six[3],
                         np.zeros_like(A0), np.full_like(A0, 255)], axis=1)
    p[:, 2:8] = np.where(eight[:, None], eight_vals, six_vals)
    return np.clip(p, 0, 255).astype(np.uint8)


def encode_bc3_blocks(rgba: np.ndarray) -> np.ndarray:
    """(n,16,4) uint8 -> (n,16) uint8."""
    a = rgba[..., 3].astype(np.int32)
    a0 = a.max(axis=1).astype(np.uint8)
    a1 = a.min(axis=1).astype(np.uint8)
    pal = _alpha_palette(a0, a1).astype(np.int32)
    err = np.abs(a[:, :, None] - pal[:, None, :])
    idx = err.argmin(axis=2).astype(np.uint64)
    acc = np.zeros(len(idx), np.uint64)
    for p in range(16):
        acc |= idx[:, p] << np.uint64(3 * p)
    alpha_part = _pack_bits([(a0, 8), (a1, 8), (acc, 48)], 8)
    color_part = encode_bc1_blocks(rgba[..., :3])
    return np.concatenate([alpha_part, color_part], axis=1)


def encode_dxt5(img: np.ndarray) -> bytes:
    """(H,W,4) uint8 -> сырой DXT5-стрим. Прозрачность сохраняется."""
    rgba = _ensure_rgba(img)
    return encode_bc3_blocks(_to_blocks(rgba)).tobytes()


def decode_dxt5(data: bytes | np.ndarray, size: tuple[int, int]) -> np.ndarray:
    w, h = size
    arr = np.frombuffer(data, np.uint8) if isinstance(data, (bytes, bytearray)) else data
    n = block_count(w, h)
    d = arr[:n * 16].reshape(n, 16).astype(np.uint32)
    a0 = d[:, 0].astype(np.uint8)
    a1 = d[:, 1].astype(np.uint8)
    pal = _alpha_palette(a0, a1)
    acc = np.zeros(n, np.uint64)
    for i in range(6):
        acc |= d[:, 2 + i].astype(np.uint64) << np.uint64(8 * i)
    rgb = decode_bc1_blocks(d[:, 8:16].astype(np.uint8))
    out = np.empty((n, 16, 4), np.uint8)
    out[..., :3] = rgb
    for p in range(16):
        idx = ((acc >> np.uint64(3 * p)) & 7).astype(np.int64)
        out[:, p, 3] = pal[np.arange(n), idx]
    img = out.reshape(n, 4, 4, 4)
    bh, bw = max(1, (h + 3) // 4), max(1, (w + 3) // 4)
    big = img.reshape(bh, bw, 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(bh * 4, bw * 4, 4)
    return big[:h, :w]


# --------------------------------------------------------------------- image io

def _ensure_rgba(img: np.ndarray) -> np.ndarray:
    img = np.asarray(img, np.uint8)
    if img.ndim != 3 or img.shape[2] not in (3, 4):
        raise ValueError(f"ожидался массив (H,W,3|4), получено {img.shape}")
    if img.shape[2] == 3:
        alpha = np.full(img.shape[:2] + (1,), 255, np.uint8)
        img = np.concatenate([img, alpha], axis=-1)
    return img


def _blocks_to_image(blocks: np.ndarray, size: tuple[int, int], ch: int) -> np.ndarray:
    w, h = size
    bh, bw = max(1, (h + 3) // 4), max(1, (w + 3) // 4)
    big = blocks.reshape(bh, bw, 4, 4, ch).transpose(0, 2, 1, 3, 4).reshape(bh * 4, bw * 4, ch)
    return big[:h, :w]


def decode_dxt1_blocks(data: np.ndarray) -> np.ndarray:  # совместимость
    return decode_bc1_blocks(data)
