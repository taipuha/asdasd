#!/usr/bin/env python3
"""Generate all textures and sounds for VOID HORROR addon (Minecraft Bedrock 26.70)."""
import os, math
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BP = os.path.join(ROOT, "VoidHorror_BP")
RP = os.path.join(ROOT, "VoidHorror_RP")

# ---------------------------------------------------------------- helpers
def base_tex(w, h, rgb, amp, seed, alpha=255):
    rng = np.random.default_rng(seed)
    n = rng.integers(-amp, amp + 1, (h, w))
    arr = np.zeros((h, w, 4), dtype=np.int16)
    for i in range(3):
        arr[:, :, i] = rgb[i] + n
    arr[:, :, 3] = alpha
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")

def save(img, *parts):
    p = os.path.join(*parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    img.save(p)
    print("wrote", p)

# ================================================================ TEXTURES
def tex_stalker():
    im = base_tex(64, 64, (12, 11, 14), 7, 101)
    d = ImageDraw.Draw(im)
    # subtle cloth streaks on body [0,0,20,16], arms, legs
    rng = np.random.default_rng(7)
    for _ in range(60):
        x = int(rng.integers(0, 64)); y = int(rng.integers(0, 64))
        ln = int(rng.integers(2, 6))
        c = int(rng.integers(20, 34))
        d.line([(x, y), (x, y + ln)], fill=(c, c - 2, c + 3), width=1)
    # head faces (both z sides): black with glowing eyes
    for (ox, oy) in [(29, 7), (43, 7)]:
        d.rectangle([ox, oy, ox + 6, oy + 7], fill=(4, 4, 6))
        # glow halo
        for hx in (1, 4):
            d.rectangle([ox + hx - 1, oy + 2, ox + hx + 2, oy + 4], fill=(90, 120, 150))
        # bright eyes
        for hx in (1, 4):
            d.rectangle([ox + hx, oy + 3, ox + hx + 1, oy + 4], fill=(235, 245, 255))
    # faint ribs on torso
    for ry in (3, 6, 9, 12):
        d.line([(2, ry), (17, ry)], fill=(30, 28, 34), width=1)
    save(im, RP, "textures", "entity", "vh", "stalker.png")

def tex_watcher():
    im = base_tex(64, 64, (8, 8, 10), 5, 202)
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(11)
    for _ in range(40):
        x = int(rng.integers(0, 64)); y = int(rng.integers(0, 64))
        d.line([(x, y), (x, y + 3)], fill=(18, 17, 21), width=1)
    # pale uncanny face on both head sides
    for (ox, oy) in [(29, 7), (43, 7)]:
        d.rectangle([ox, oy, ox + 6, oy + 7], fill=(205, 198, 186))
        # mottling
        for _ in range(14):
            px = int(rng.integers(ox, ox + 7)); py = int(rng.integers(oy, oy + 8))
            d.point((px, py), fill=(180, 170, 158))
        # huge black eyes
        d.rectangle([ox + 1, oy + 2, ox + 2, oy + 4], fill=(6, 6, 6))
        d.rectangle([ox + 4, oy + 2, ox + 5, oy + 4], fill=(6, 6, 6))
        # too-wide smile
        d.line([(ox + 1, oy + 5), (ox + 5, oy + 5)], fill=(20, 8, 8), width=1)
        d.point((ox + 0, oy + 4), fill=(20, 8, 8))
        d.point((ox + 6, oy + 4), fill=(20, 8, 8))
    save(im, RP, "textures", "entity", "vh", "watcher.png")

def paint_face_side(d, ox, oy, rng, seed):
    """24x14 face artwork."""
    # flesh base + mottling
    d.rectangle([ox, oy, ox + 23, oy + 13], fill=(198, 182, 166))
    for _ in range(70):
        px = int(rng.integers(ox, ox + 24)); py = int(rng.integers(oy, oy + 14))
        v = int(rng.integers(-25, 25))
        d.point((px, py), fill=(198 + v, 170 + v // 2, 158 + v // 3))
    for _ in range(18):  # red blotches
        px = int(rng.integers(ox, ox + 24)); py = int(rng.integers(oy, oy + 14))
        d.ellipse([px - 1, py - 1, px + 1, py + 1], fill=(168, 118, 106))
    # huge hollow eyes (asymmetric)
    d.ellipse([ox + 2, oy + 2, ox + 10, oy + 9], fill=(8, 5, 6))
    d.ellipse([ox + 13, oy + 2, ox + 22, oy + 10], fill=(8, 5, 6))
    # red rims
    d.ellipse([ox + 2, oy + 2, ox + 10, oy + 9], outline=(120, 30, 30))
    d.ellipse([ox + 13, oy + 2, ox + 22, oy + 10], outline=(130, 35, 32))
    # wet glints
    d.point((ox + 5, oy + 4), fill=(235, 230, 225))
    d.point((ox + 17, oy + 4), fill=(235, 230, 225))
    # nostril slits
    d.rectangle([ox + 11, oy + 10, ox + 11, oy + 11], fill=(40, 20, 18))
    d.rectangle([ox + 13, oy + 10, ox + 13, oy + 11], fill=(40, 20, 18))
    # forehead veins
    for _ in range(6):
        x0 = int(rng.integers(ox + 1, ox + 22)); y0 = oy
        pts = [(x0, y0)]
        for s in range(4):
            pts.append((pts[-1][0] + int(rng.integers(-2, 3)), pts[-1][1] + 2))
        d.line(pts, fill=(140, 45, 45), width=1)
    # upper lip dark band (mouth continues on jaw)
    d.rectangle([ox + 4, oy + 12, ox + 19, oy + 13], fill=(70, 24, 24))
    # blood spatter
    for _ in range(26):
        px = int(rng.integers(ox, ox + 24)); py = int(rng.integers(oy, oy + 14))
        d.point((px, py), fill=(96, 14, 16))

def tex_face():
    im = base_tex(64, 64, (60, 45, 42), 10, 303)
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(33)
    # head: slot2 (8,8,24,14), slot4 (40,8,24,14)
    paint_face_side(d, 8, 8, rng, 1)
    paint_face_side(d, 40, 8, rng, 2)
    # scalp (up face 8,0,24,8) darker flesh + veins
    d.rectangle([8, 0, 31, 7], fill=(150, 122, 112))
    for _ in range(20):
        px = int(rng.integers(8, 32)); py = int(rng.integers(0, 8))
        d.point((px, py), fill=(128, 96, 90))
    for _ in range(5):
        x0 = int(rng.integers(9, 30))
        d.line([(x0, 0), (x0 + int(rng.integers(-3, 4)), 7)], fill=(120, 40, 40), width=1)
    # throat (down face 32,0,24,8)
    d.rectangle([32, 0, 55, 7], fill=(30, 7, 8))
    d.ellipse([38, 1, 50, 6], fill=(12, 3, 4))
    # sides of head: dark flesh
    d.rectangle([0, 8, 7, 21], fill=(140, 104, 96))
    d.rectangle([32, 8, 39, 21], fill=(140, 104, 96))
    # ---- jaw (uv 0,24): slot2 (7,31,20,6), slot4 (34,31,20,6)
    for (ox, oy) in [(7, 31), (34, 31)]:
        d.rectangle([ox, oy, ox + 19, oy + 5], fill=(34, 9, 10))
        # gums
        d.rectangle([ox, oy + 3, ox + 19, oy + 5], fill=(78, 26, 28))
        # teeth row (biting edge on top)
        for i in range(7):
            tx = ox + 1 + i * 3
            if tx + 1 <= ox + 19:
                h = 2 if i % 2 == 0 else 1
                d.rectangle([tx, oy, tx + 1, oy + h - 1], fill=(226, 219, 201))
    # jaw top/other faces dark
    d.rectangle([0, 24, 63, 30], fill=(45, 14, 14))
    d.rectangle([0, 38, 63, 63], fill=(52, 16, 16))
    save(im, RP, "textures", "entity", "vh", "face.png")

def tex_hollow():
    im = base_tex(64, 64, (16, 14, 20), 6, 404)
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(44)
    # skull faces: slot2 (10,10,10,10), slot4 (30,10,10,10)
    for (ox, oy) in [(10, 10), (30, 10)]:
        d.rectangle([ox, oy, ox + 9, oy + 9], fill=(216, 212, 196))
        for _ in range(30):
            px = int(rng.integers(ox, ox + 10)); py = int(rng.integers(oy, oy + 10))
            v = int(rng.integers(-16, 16))
            d.point((px, py), fill=(216 + v, 212 + v, 190 + v))
        # sockets
        d.ellipse([ox + 1, oy + 2, ox + 4, oy + 5], fill=(5, 5, 7))
        d.ellipse([ox + 6, oy + 2, ox + 9, oy + 5], fill=(5, 5, 7))
        # cold glow inside sockets
        d.point((ox + 2, oy + 3), fill=(140, 230, 255))
        d.point((ox + 7, oy + 3), fill=(140, 230, 255))
        # nose crack
        d.polygon([(ox + 5, oy + 6), (ox + 4, oy + 7), (ox + 6, oy + 7)], fill=(10, 10, 12))
        # teeth ticks
        for i in range(5):
            d.line([(ox + 2 + i * 2, oy + 8), (ox + 2 + i * 2, oy + 9)], fill=(30, 28, 26))
        # cracks
        for _ in range(4):
            x0 = int(rng.integers(ox, ox + 10))
            d.line([(x0, oy), (x0 + int(rng.integers(-2, 3)), oy + 3)], fill=(170, 165, 150), width=1)
    # skull top/bottom/sides bone
    d.rectangle([10, 0, 19, 9], fill=(205, 200, 185))   # up
    d.rectangle([20, 0, 29, 9], fill=(150, 145, 132))   # down
    d.rectangle([0, 10, 9, 19], fill=(190, 185, 170))   # slot1
    d.rectangle([20, 10, 29, 19], fill=(190, 185, 170)) # slot3
    d.rectangle([30, 0, 39, 9], fill=(205, 200, 185))
    d.rectangle([40, 0, 49, 9], fill=(150, 145, 132))
    d.rectangle([50, 10, 59, 19], fill=(190, 185, 170))
    d.rectangle([60, 10, 63, 19], fill=(190, 185, 170))
    # cloak (uv 0,24): slot2 (12,36,12,8), slot4 (36,36,12,8), up (12,24,12,12)
    d.rectangle([12, 24, 23, 35], fill=(20, 17, 26))
    for (ox, oy, w, h) in [(0, 36, 12, 8), (12, 36, 12, 8), (24, 36, 12, 8), (36, 36, 12, 8),
                           (48, 36, 12, 8), (24, 24, 12, 12), (36, 24, 12, 12), (48, 24, 12, 12)]:
        d.rectangle([ox, oy, ox + w - 1, oy + h - 1], fill=(22, 19, 29))
        # fold streaks
        for i in range(0, w, 4):
            d.line([(ox + i, oy), (ox + i, oy + h - 1)], fill=(34, 30, 44), width=1)
        # tattered bottom rows -> transparent (alphatest holes)
        arr = np.array(im)
        rows = min(2, h)
        for yy in range(oy + h - rows, oy + h):
            for xx in range(ox, ox + w):
                if rng.random() < 0.55:
                    arr[yy, xx, 3] = 0
        im = Image.fromarray(arr, "RGBA")
        d = ImageDraw.Draw(im)
    save(im, RP, "textures", "entity", "vh", "hollow.png")

def tex_crawler():
    im = base_tex(64, 64, (24, 18, 13), 8, 505)
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(55)
    # body up (14,0,8,14) down (22,0,8,14) west (0,14,14,5) north (14,14,8,5) east (22,14,14,5) south (30,14,8,5)
    for (ox, oy, w, h) in [(14, 0, 8, 14), (22, 0, 8, 14), (0, 14, 14, 5), (14, 14, 8, 5),
                           (22, 14, 14, 5), (30, 14, 8, 5)]:
        d.rectangle([ox, oy, ox + w - 1, oy + h - 1], fill=(26, 19, 14))
        # segment bands
        for by in range(oy, oy + h, 3):
            d.line([(ox, by), (ox + w - 1, by)], fill=(13, 10, 8), width=1)
        # chitin shine
        for _ in range(10):
            px = int(rng.integers(ox, ox + w)); py = int(rng.integers(oy, oy + h))
            d.point((px, py), fill=(64, 46, 26))
    # head faces (44,4,6,5) & (54,4,6,5): eye cluster
    for (ox, oy) in [(44, 4), (54, 4)]:
        d.rectangle([ox, oy, ox + 5, oy + 4], fill=(16, 11, 9))
        for (ex, ey) in [(1, 1), (4, 1), (2, 3), (3, 3), (0, 2), (5, 2)]:
            d.point((ox + ex, oy + ey), fill=(240, 240, 230))
        d.line([(ox + 1, oy + 4), (ox + 4, oy + 4)], fill=(40, 25, 18))  # mandibles
    # head other faces
    d.rectangle([44, 0, 49, 3], fill=(32, 23, 16))
    d.rectangle([50, 0, 55, 3], fill=(16, 12, 9))
    d.rectangle([40, 4, 43, 8], fill=(30, 22, 16))
    d.rectangle([50, 4, 53, 8], fill=(30, 22, 16))
    d.rectangle([56, 4, 59, 8], fill=(30, 22, 16))
    # legs (uv rows at y=24): up/down/north/south per leg
    for u in (0, 16, 32, 48):
        d.rectangle([u + 2, 24, u + 7, 25], fill=(20, 15, 11))     # up
        d.rectangle([u + 8, 24, u + 13, 25], fill=(14, 11, 8))     # down
        d.rectangle([u, 26, u + 1, 29], fill=(44, 34, 24))         # west
        d.rectangle([u + 2, 26, u + 7, 29], fill=(52, 40, 28))     # north (pale-ish)
        d.rectangle([u + 8, 26, u + 9, 29], fill=(44, 34, 24))     # east
        d.rectangle([u + 10, 26, u + 15, 29], fill=(38, 29, 20))   # south
        d.point((u + 4, 29), fill=(150, 140, 120))                 # pale tip
        d.point((u + 12, 29), fill=(150, 140, 120))
    save(im, RP, "textures", "entity", "vh", "crawler.png")

# ------------------------------------------------------------- particles
def radial(size, color, power=1.0):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    arr = np.zeros((size, size, 4), dtype=np.uint8)
    c = (size - 1) / 2.0
    yy, xx = np.mgrid[0:size, 0:size]
    r = np.sqrt((xx - c) ** 2 + (yy - c) ** 2) / (c + 0.001)
    a = np.clip(1.0 - r, 0, 1) ** power
    arr[:, :, 0] = color[0]; arr[:, :, 1] = color[1]; arr[:, :, 2] = color[2]
    arr[:, :, 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(arr, "RGBA")

def tex_particles():
    # ash: soot flake
    rng = np.random.default_rng(99)
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for _ in range(16):
        x = int(rng.integers(4, 12)); y = int(rng.integers(4, 12))
        if rng.random() < 0.7:
            d.point((x, y), fill=(46, 42, 40, 255))
        d.point((x, y + 1), fill=(34, 31, 30, 230))
    d.rectangle([6, 6, 9, 9], fill=(52, 48, 45, 255))
    save(im, RP, "textures", "particle", "vh_ash.png")
    save(radial(16, (205, 228, 255), 1.6), RP, "textures", "particle", "vh_wisp.png")
    save(radial(16, (170, 22, 28), 1.2), RP, "textures", "particle", "vh_blood.png")
    # frost diamond
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    arr = np.zeros((16, 16, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:16, 0:16]
    man = np.abs(xx - 7.5) + np.abs(yy - 7.5)
    a = np.clip(1.0 - man / 7.0, 0, 1)
    arr[:, :, 0] = 225; arr[:, :, 1] = 244; arr[:, :, 2] = 255
    arr[:, :, 3] = (a * 255).astype(np.uint8)
    Image.fromarray(arr, "RGBA").save(os.path.join(RP, "textures", "particle", "vh_frost.png"))
    print("wrote vh_frost.png")

# ------------------------------------------------------------ pack icons
def pack_icon(path, iris):
    S = 128
    im = base_tex(S, S, (9, 8, 11), 6, abs(hash(path)) % 9999)
    d = ImageDraw.Draw(im)
    # vignette
    for rr in range(64, 20, -4):
        v = int(6 + (64 - rr) * 0.35)
        d.ellipse([S // 2 - rr, S // 2 - rr, S // 2 + rr, S // 2 + rr],
                  outline=(v, v - 1, v + 2))
    # sclera
    d.ellipse([18, 42, 110, 86], fill=(222, 218, 210))
    d.ellipse([18, 42, 110, 86], outline=(120, 30, 30), width=3)
    # veins
    rng = np.random.default_rng(5)
    for _ in range(14):
        ang = rng.uniform(0, 2 * math.pi)
        x0 = 64 + math.cos(ang) * 44; y0 = 64 + math.sin(ang) * 21
        x1 = 64 + math.cos(ang) * 30; y1 = 64 + math.sin(ang) * 13
        d.line([(x0, y0), (x1, y1)], fill=(170, 50, 50), width=1)
    # iris + pupil
    d.ellipse([44, 42, 84, 86], fill=iris)
    d.ellipse([54, 51, 74, 77], fill=(8, 4, 6))
    d.ellipse([58, 55, 65, 62], fill=(240, 244, 255))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im.save(path)
    print("wrote", path)

# ================================================================ SOUNDS
SR = 44100
import soundfile as sf

def t_axis(dur):
    return np.arange(int(dur * SR)) / SR

def norm(y, peak=0.92):
    m = np.max(np.abs(y)) + 1e-9
    return (y / m) * peak

def saw(f, t, nh=8):
    y = np.zeros_like(t)
    for n in range(1, nh + 1):
        y += np.sin(2 * np.pi * f * t * n) / n
    return y

def bp_coeffs(fc, Q):
    w0 = 2 * np.pi * fc / SR
    alpha = math.sin(w0) / (2 * Q)
    b0, b1, b2 = alpha, 0.0, -alpha
    a0 = 1 + alpha
    a1 = -2 * math.cos(w0)
    a2 = 1 - alpha
    return (b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0)

def lp_coeffs(fc, Q=0.707):
    w0 = 2 * np.pi * fc / SR
    alpha = math.sin(w0) / (2 * Q)
    c = math.cos(w0)
    b0 = (1 - c) / 2; b1 = 1 - c; b2 = (1 - c) / 2
    a0 = 1 + alpha; a1 = -2 * c; a2 = 1 - alpha
    return (b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0)

def biquad(x, coeffs):
    b0, b1, b2, a1, a2 = coeffs
    y = np.zeros_like(x)
    x1 = x2 = y1 = y2 = 0.0
    for i in range(len(x)):
        xi = x[i]
        yi = b0 * xi + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        y[i] = yi
        x2 = x1; x1 = xi
        y2 = y1; y1 = yi
    return y

def lp_sweep(x, fc_arr):
    y = np.empty_like(x)
    prev = 0.0
    a = 1.0 - np.exp(-2.0 * np.pi * fc_arr / SR)
    for i in range(len(x)):
        prev += a[i] * (x[i] - prev)
        y[i] = prev
    return y

def env(t, attack, decay, curve=4.0):
    e = np.ones_like(t)
    na = max(1, int(attack * SR))
    e[:na] = np.linspace(0, 1, na)
    dec = np.exp(-np.maximum(t - attack, 0) * curve)
    return e * dec

def save_sound(name, y):
    y = norm(y)
    p = os.path.join(RP, "sounds", "vh", name + ".ogg")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    sf.write(p, y, SR, format="OGG", subtype="VORBIS")
    print("wrote", p, f"{len(y)/SR:.2f}s")

def gen_sounds():
    rng = np.random.default_rng(1234)

    # --- scream1: rising tearing scream
    t = t_axis(1.3)
    f = 210 + 1350 * (t / 1.3) ** 1.4
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = saw(np.ones_like(t), t) * 0  # placeholder
    y = np.sin(ph) * 0.7 + np.sin(2 * ph) * 0.3 + np.sin(3 * ph) * 0.18
    n = rng.standard_normal(len(t))
    n = biquad(n, bp_coeffs(2200, 1.2)) * 0.55
    trem = 0.65 + 0.35 * np.sin(2 * np.pi * 13 * t)
    y = (y + n) * trem * env(t, 0.02, 0.0, 2.6)
    y = np.tanh(2.6 * y)
    save_sound("scream1", y)

    # --- scream2: deep guttural
    t = t_axis(1.6)
    f = 75 + 300 * (t / 1.6) + 18 * np.sin(2 * np.pi * 6 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph)
    growl = 0.45 + 0.55 * (0.5 + 0.5 * np.sin(2 * np.pi * 27 * t))
    n = biquad(rng.standard_normal(len(t)), lp_coeffs(1400)) * 0.5
    y = (y * growl + n) * env(t, 0.05, 0.0, 2.0)
    y = np.tanh(3.0 * y)
    save_sound("scream2", y)

    # --- whispers x3
    for idx, (fc, nb, seed) in enumerate([(1100, 6, 11), (1700, 5, 22), (2400, 7, 33)], start=1):
        r = np.random.default_rng(seed)
        dur = 1.7
        t = t_axis(dur)
        n = r.standard_normal(len(t))
        n = biquad(n, bp_coeffs(fc, 2.2))
        envl = np.zeros_like(t)
        for b in range(nb):
            c = 0.15 + b * (1.35 / nb) + r.uniform(-0.05, 0.05)
            w = r.uniform(0.08, 0.16)
            envl += np.exp(-((t - c) ** 2) / (2 * w * w))
        envl = np.clip(envl, 0, 1.4)
        rumble = biquad(r.standard_normal(len(t)), lp_coeffs(180)) * 0.15
        y = (n * envl + rumble * envl * 0.5)
        save_sound(f"whisper{idx}", y)

    # --- breath (two slow exhales)
    t = t_axis(2.2)
    n = rng.standard_normal(len(t))
    fc = 350 + 900 * np.sin(np.pi * np.clip(t / 2.2, 0, 1)) ** 2
    y = lp_sweep(n, fc)
    swell = np.sin(np.pi * np.clip(t / 2.2, 0, 1)) ** 1.5
    y = y * swell * 1.4
    save_sound("breath", y)

    # --- heartbeat (lub-dub x2)
    dur = 1.7
    y = np.zeros(int(dur * SR))
    def thump(t0, amp, f=58, dec=13):
        n = int(0.35 * SR)
        i0 = int(t0 * SR)
        tt = np.arange(n) / SR
        w = (np.sin(2 * np.pi * f * tt) + 0.4 * np.sin(2 * np.pi * f * 2 * tt)) * np.exp(-tt * dec)
        w += rng.standard_normal(n) * np.exp(-tt * 70) * 0.35
        seg = w * amp
        i1 = min(len(y), i0 + n)
        y[i0:i1] += seg[:i1 - i0]
    thump(0.05, 1.0); thump(0.33, 0.75); thump(0.95, 0.9); thump(1.22, 0.6)
    save_sound("heartbeat", y)

    # --- static crackle
    t = t_axis(1.0)
    n = rng.standard_normal(len(t))
    n = biquad(n, bp_coeffs(2600, 0.8))
    gates = (rng.random(len(t)) < 0.004).astype(float)
    crackle = np.convolve(gates, np.exp(-np.arange(400) / 60.0), mode="same")[:len(t)]
    drop = np.ones_like(t)
    dm = rng.random(len(t)) < 0.01
    drop[dm] = 0.1
    y = (n * 0.5 + crackle * 3.0) * drop * env(t, 0.01, 0.0, 3.0)
    save_sound("static", y)

    # --- roar
    t = t_axis(2.2)
    f = 95 + 45 * np.sin(2 * np.pi * 0.8 * t) - 25 * (t / 2.2)
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.zeros_like(t)
    for n_h in range(1, 9):
        y += np.sin(ph * n_h) / n_h
    growl = 0.4 + 0.6 * (0.5 + 0.5 * np.sin(2 * np.pi * 23 * t))
    n = biquad(rng.standard_normal(len(t)), lp_coeffs(2500)) * 0.45
    y = (y * growl + n) * env(t, 0.08, 0.0, 1.7)
    y = np.tanh(3.2 * y)
    save_sound("roar", y)

    # --- laughs x2 (echoing bursts)
    for idx, seed in enumerate([71, 72], start=1):
        r = np.random.default_rng(seed)
        dur = 2.0
        y = np.zeros(int(dur * SR))
        for b in range(6):
            t0 = 0.08 + b * 0.27 + r.uniform(-0.03, 0.03)
            n = int(0.18 * SR)
            i0 = int(t0 * SR)
            if i0 + n > len(y):
                break
            tt = np.arange(n) / SR
            f0 = 330 - b * 32 + 25 * np.sin(2 * np.pi * 7 * tt)
            ph = 2 * np.pi * np.cumsum(f0) / SR
            src = (np.sin(ph) + 0.4 * np.sin(2 * ph)) * 0.8
            src += r.standard_normal(n) * 0.35
            e = np.sin(np.pi * np.clip(tt / 0.18, 0, 1)) ** 1.2
            y[i0:i0 + n] += src * e * (1.0 - b * 0.08)
        # echo
        dl = int(0.19 * SR)
        y[dl:] += y[:-dl] * 0.45
        y = np.tanh(2.2 * y)
        save_sound(f"laugh{idx}", y)

    # --- vanish (down whoosh)
    t = t_axis(0.9)
    n = rng.standard_normal(len(t))
    fc = 6500 * np.exp(-t * 4.2) + 150
    y = lp_sweep(n, fc)
    f = 850 * np.exp(-t * 3.6) + 60
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = y * 1.2 + np.sin(ph) * 0.5 * np.exp(-t * 3.0)
    y *= np.exp(-t * 2.2)
    save_sound("vanish", y)

    # --- appear (up whoosh + hit)
    t = t_axis(0.9)
    n = rng.standard_normal(len(t))
    fc = 200 * np.exp(t * 3.1) + 120
    y = lp_sweep(n, fc) * (t / 0.9) ** 1.5
    f = 90 * np.exp(t * 2.4)
    ph = 2 * np.pi * np.cumsum(f) / SR
    y += np.sin(ph) * 0.4 * (t / 0.9)
    # impact at end
    i0 = int(0.78 * SR)
    tt = np.arange(len(t) - i0) / SR
    boom = np.sin(2 * np.pi * 55 * tt) * np.exp(-tt * 12)
    y[i0:] += boom * 1.5
    save_sound("appear", y)

    # --- drone (ambient dread)
    t = t_axis(3.5)
    y = (np.sin(2 * np.pi * 55 * t) * 0.5 +
         np.sin(2 * np.pi * 57.4 * t + 1.0) * 0.42 +
         np.sin(2 * np.pi * 110.6 * t + 0.5) * 0.22 +
         np.sin(2 * np.pi * 165.9 * t) * 0.1)
    y *= 0.8 + 0.2 * np.sin(2 * np.pi * 0.35 * t)
    n = biquad(rng.standard_normal(len(t)), lp_coeffs(400)) * 0.18
    fade = np.minimum(t / 0.7, 1.0) * np.minimum((3.5 - t) / 0.9, 1.0).clip(0, 1)
    y = (y + n) * fade
    save_sound("drone", y)

    # --- cold (wind + ice crack)
    t = t_axis(2.0)
    n = rng.standard_normal(len(t))
    whistle = biquad(n, bp_coeffs(3100, 6.0))
    mod = 1.0 + 0.35 * np.sin(2 * np.pi * 0.9 * t)
    y = whistle * mod * np.sin(np.pi * np.clip(t / 2.0, 0, 1)) * 1.2
    # crack at 0.8s
    i0 = int(0.8 * SR)
    m = len(t) - i0
    tt = np.arange(m) / SR
    crack = rng.standard_normal(m) * np.exp(-tt * 90)
    crack = biquad(crack, bp_coeffs(4200, 1.5)) * 3.0
    for fr in (2400, 3700, 5100):
        crack += np.sin(2 * np.pi * fr * tt) * np.exp(-tt * 28) * 0.5
    y[i0:] += crack
    save_sound("cold", y)

    # --- creak (stick-slip door)
    t = t_axis(1.5)
    f = 300 + 120 * np.sin(2 * np.pi * 1.3 * t) + 60 * np.sin(2 * np.pi * 4.7 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.zeros_like(t)
    for n_h in range(1, 7):
        y += np.sin(ph * n_h) / (n_h ** 1.4)
    am = 0.35 + 0.65 * (0.5 + 0.5 * np.sin(2 * np.pi * 9.3 * t + np.sin(2 * np.pi * 3.1 * t)))
    y = y * am + biquad(rng.standard_normal(len(t)), bp_coeffs(1800, 2.0)) * 0.12
    y *= env(t, 0.05, 0.0, 2.2)
    y = np.tanh(2.0 * y)
    save_sound("creak", y)

    # --- footstep
    t = t_axis(0.35)
    n = biquad(rng.standard_normal(len(t)), lp_coeffs(950)) * np.exp(-t * 20)
    th = np.sin(2 * np.pi * 95 * t) * np.exp(-t * 26) * 0.8
    y = n * 1.2 + th
    save_sound("footstep", y)

# ------------------------------------------------------------------ main
if __name__ == "__main__":
    tex_stalker()
    tex_watcher()
    tex_face()
    tex_hollow()
    tex_crawler()
    tex_particles()
    pack_icon(os.path.join(BP, "pack_icon.png"), (150, 22, 22))
    pack_icon(os.path.join(RP, "pack_icon.png"), (60, 110, 150))
    gen_sounds()
    print("ALL ASSETS DONE")
