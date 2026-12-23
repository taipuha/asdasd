"""Небольшая библиотека для генерации VMF (выпуклые браши, дисплейсменты, энтити)."""
import math
import struct

NODRAW = 'tools/toolsnodraw'


def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def norm(a):
    l = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / l, a[1] / l, a[2] / l)


def fmt(v):
    return ('%.4f' % v).rstrip('0').rstrip('.') if abs(v - round(v)) > 1e-6 else str(int(round(v)))


class Face:
    def __init__(self, pts, mat, centroid):
        a, b, c = pts[0], pts[1], pts[2]
        n = cross(sub(a, b), sub(c, b))          # так же, как VBSP PlaneFromPoints
        if dot(n, sub(a, centroid)) < 0:
            pts = list(reversed(pts))
            n = (-n[0], -n[1], -n[2])
        self.pts = pts
        self.n = norm(n)
        self.mat = mat
        self.scale = 0.25
        self.lm = 16
        self.u, self.v, self.su, self.sv = self.default_axes()
        self.disp = None

    def default_axes(self):
        n = self.n
        if abs(n[2]) > 0.999:
            return (1, 0, 0), (0, -1, 0), 0.0, 0.0
        if abs(n[2]) < 0.001 and abs(n[0]) > 0.999:
            return (0, 1, 0), (0, 0, -1), 0.0, 0.0
        u = norm(cross((0, 0, 1), n))
        v = cross(n, u)
        if v[2] > 0:
            v = (-v[0], -v[1], -v[2])
        return u, norm(v), 0.0, 0.0

    def fit(self, tex_w, tex_h):
        """Растянуть текстуру ровно на грань (для вывесок и дверных табличек)."""
        us = [dot(p, self.u) for p in self.pts]
        vs = [dot(p, self.v) for p in self.pts]
        # берём крайние точки по всем вершинам грани
        us = [dot(p, self.u) for p in self.all_pts]
        vs = [dot(p, self.v) for p in self.all_pts]
        self.uscale = (max(us) - min(us)) / tex_w
        self.vscale = (max(vs) - min(vs)) / tex_h
        self.su = (-min(us) / self.uscale) % tex_w
        self.sv = (-min(vs) / self.vscale) % tex_h


class Brush:
    def __init__(self, faces_pts, mats):
        allp = [p for f in faces_pts for p in f]
        self.verts = list(dict.fromkeys(allp))
        c = tuple(sum(p[i] for p in self.verts) / len(self.verts) for i in range(3))
        self.faces = []
        for i, pts in enumerate(faces_pts):
            f = Face(list(pts[:3]), mats[i], c)
            f.all_pts = pts
            self.faces.append(f)

    @property
    def mins(self): return tuple(min(p[i] for p in self.verts) for i in range(3))
    @property
    def maxs(self): return tuple(max(p[i] for p in self.verts) for i in range(3))


def _mat_for(m, key, default):
    return m.get(key, default) if isinstance(m, dict) else m


def box(x0, y0, z0, x1, y1, z1, mat):
    """mat: строка или dict с ключами '+x','-x','+y','-y','top','bottom','side','*'."""
    x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1)); z0, z1 = sorted((z0, z1))
    assert x1 > x0 and y1 > y0 and z1 > z0, (x0, y0, z0, x1, y1, z1)
    p = lambda x, y, z: (x, y, z)
    faces = {
        'top': [p(x0, y0, z1), p(x0, y1, z1), p(x1, y1, z1), p(x1, y0, z1)],
        'bottom': [p(x0, y0, z0), p(x1, y0, z0), p(x1, y1, z0), p(x0, y1, z0)],
        '-x': [p(x0, y0, z0), p(x0, y1, z0), p(x0, y1, z1), p(x0, y0, z1)],
        '+x': [p(x1, y0, z0), p(x1, y0, z1), p(x1, y1, z1), p(x1, y1, z0)],
        '-y': [p(x0, y0, z0), p(x0, y0, z1), p(x1, y0, z1), p(x1, y0, z0)],
        '+y': [p(x0, y1, z0), p(x1, y1, z0), p(x1, y1, z1), p(x0, y1, z1)],
    }
    mats = []
    for k in faces:
        if isinstance(mat, dict):
            m = mat.get(k)
            if m is None and k[0] in '+-':
                m = mat.get('side')
            mats.append(m or mat.get('*', NODRAW))
        else:
            mats.append(mat)
    return Brush(list(faces.values()), mats)


def hexa(bottom, top, mat, top_mat=None, bottom_mat=None):
    """Призма/усечённая пирамида: два списка вершин одинаковой длины (в обходе по кругу)."""
    n = len(bottom)
    faces = [list(top), list(bottom)]
    mats = [top_mat or mat, bottom_mat or mat]
    for i in range(n):
        j = (i + 1) % n
        q = [bottom[i], bottom[j], top[j], top[i]]
        u = list(dict.fromkeys(q))
        if len(u) >= 3:
            faces.append(u)
            mats.append(mat)
    faces_ok, mats_ok = [], []
    for f, m in zip(faces, mats):
        u = list(dict.fromkeys(f))
        if len(u) >= 3 and math.sqrt(dot(*(2 * [cross(sub(u[1], u[0]), sub(u[2], u[0]))]))) > 1e-6:
            faces_ok.append(u)
            mats_ok.append(m)
    return Brush(faces_ok, mats_ok)


class Entity:
    def __init__(self, classname, **kv):
        self.kv = {'classname': classname}
        self.kv.update({k: v for k, v in kv.items()})
        self.brushes = []


class Disp:
    """Плоская (по XY) плитка рельефа: height(x,y) и alpha(x,y) 0..255."""
    def __init__(self, x0, y0, x1, y1, power, height, alpha):
        self.x0, self.y0, self.x1, self.y1, self.power = x0, y0, x1, y1, power
        self.height, self.alpha = height, alpha


class VMF:
    def __init__(self):
        self.world = []
        self.ents = []
        self.detail = Entity('func_detail')
        self.disps = []
        self.sky = 'sky_day01_01'
        self.detail_vbsp = None

    def w(self, b):
        self.world.append(b); return b

    def d(self, b):
        self.detail.brushes.append(b); return b

    def ent(self, classname, origin=None, **kv):
        e = Entity(classname, **kv)
        if origin is not None:
            e.kv['origin'] = ' '.join(fmt(v) for v in origin)
        self.ents.append(e)
        return e

    def disp(self, d, mat, under=NODRAW):
        b = box(d.x0, d.y0, -16, d.x1, d.y1, 0, {'top': mat, '*': under})
        b.faces[0].disp = d
        b.faces[0].lm = 32
        self.disps.append(b)

    # ------------------------------------------------------------------ запись
    def _solid(self, out, b, ids):
        ids[0] += 1
        out.append('solid\n{\n"id" "%d"\n' % ids[0])
        for f in b.faces:
            ids[1] += 1
            us = getattr(f, 'uscale', f.scale); vs = getattr(f, 'vscale', f.scale)
            plane = ' '.join('(%s %s %s)' % tuple(fmt(v) for v in p) for p in f.pts)
            out.append('side\n{\n"id" "%d"\n"plane" "%s"\n"material" "%s"\n'
                       '"uaxis" "[%s %s %s %s] %.6f"\n"vaxis" "[%s %s %s %s] %.6f"\n'
                       '"rotation" "0"\n"lightmapscale" "%d"\n"smoothing_groups" "0"\n'
                       % (ids[1], plane, f.mat.upper(),
                          fmt(f.u[0]), fmt(f.u[1]), fmt(f.u[2]), fmt(f.su), us,
                          fmt(f.v[0]), fmt(f.v[1]), fmt(f.v[2]), fmt(f.sv), vs, f.lm))
            if f.disp:
                self._dispinfo(out, f.disp)
            out.append('}\n')
        out.append('}\n')

    def _dispinfo(self, out, d):
        n = 2 ** d.power + 1
        out.append('dispinfo\n{\n"power" "%d"\n"startposition" "[%s %s 0]"\n"flags" "0"\n'
                   '"elevation" "0"\n"subdiv" "0"\n' % (d.power, fmt(d.x0), fmt(d.y0)))
        # строка i идёт по +Y (p0->p1), столбец j по +X (p0->p3)
        xs = [d.x0 + (d.x1 - d.x0) * j / (n - 1) for j in range(n)]
        ys = [d.y0 + (d.y1 - d.y0) * i / (n - 1) for i in range(n)]
        def block(name, fn, cnt):
            out.append(name + '\n{\n')
            for i in range(cnt):
                out.append('"row%d" "%s"\n' % (i, fn(i)))
            out.append('}\n')
        block('normals', lambda i: ' '.join(['0 0 1'] * n), n)
        block('distances', lambda i: ' '.join(fmt(round(d.height(x, ys[i]), 2)) for x in xs), n)
        block('offsets', lambda i: ' '.join(['0 0 0'] * n), n)
        block('offset_normals', lambda i: ' '.join(['0 0 1'] * n), n)
        block('alphas', lambda i: ' '.join(str(int(d.alpha(x, ys[i]))) for x in xs), n)
        block('triangle_tags', lambda i: ' '.join(['9'] * (2 * (n - 1))), n - 1)
        out.append('allowed_verts\n{\n"10" "-1 -1 -1 -1 -1 -1 -1 -1 -1 -1"\n}\n}\n')

    def write(self, path):
        ids = [1, 1]
        out = ['versioninfo\n{\n"editorversion" "400"\n"mapversion" "1"\n"formatversion" "100"\n}\n',
               'world\n{\n"id" "1"\n"mapversion" "1"\n"classname" "worldspawn"\n'
               '"skyname" "%s"\n"maxpropscreenwidth" "-1"\n"detailmaterial" "detail/detailsprites"\n'
               '"detailvbsp" "detail.vbsp"\n' % self.sky]
        for b in self.world + self.disps:
            self._solid(out, b, ids)
        out.append('}\n')
        eid = 2
        for e in [self.detail] + self.ents:
            eid += 1
            out.append('entity\n{\n"id" "%d"\n' % (eid + 100000))
            for k, v in e.kv.items():
                out.append('"%s" "%s"\n' % (k, v))
            for b in e.brushes:
                self._solid(out, b, ids)
            out.append('}\n')
        open(path, 'w', encoding='utf-8', newline='\n').write(''.join(out))
        return ids


def dxt1(rgb):
    """Простое DXT1-сжатие (концы отрезка по bounding box блока)."""
    import numpy as np
    h, w = rgb.shape[:2]
    pad = np.pad(rgb, ((0, (-h) % 4), (0, (-w) % 4), (0, 0)), 'edge').astype(np.int32)
    H, W = pad.shape[:2]
    b = pad.reshape(H // 4, 4, W // 4, 4, 3).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 3)
    hi, lo = b.max(1), b.min(1)

    def to565(c):
        return ((c[:, 0] * 31 + 127) // 255 << 11) | ((c[:, 1] * 63 + 127) // 255 << 5) | ((c[:, 2] * 31 + 127) // 255)

    def from565(v):
        return np.stack([(v >> 11) * 255 // 31, ((v >> 5) & 63) * 255 // 63, (v & 31) * 255 // 31], -1)

    c0, c1 = to565(hi), to565(lo)
    flat = c0 <= c1
    p0, p1 = from565(c0), from565(c1)
    pal = np.stack([p0, p1, (2 * p0 + p1) // 3, (p0 + 2 * p1) // 3], 1)
    idx = ((b[:, :, None, :] - pal[:, None, :, :]) ** 2).sum(-1).argmin(-1)
    idx[flat] = 0
    bits = (idx << (2 * np.arange(16))).sum(1)
    out = np.zeros(len(b), dtype=[('c0', '<u2'), ('c1', '<u2'), ('bits', '<u4')])
    out['c0'], out['c1'], out['bits'] = c0, c1, bits
    return out.tobytes()


def write_vtf(path, rgb):
    """rgb: numpy uint8 [h,w,3], h и w — степени двойки. VTF 7.2, DXT1 с мипами."""
    import numpy as np
    from PIL import Image
    h, w = rgb.shape[:2]
    mips = [rgb]
    while mips[-1].shape[0] > 1 or mips[-1].shape[1] > 1:
        m = mips[-1]
        nw, nh = max(1, m.shape[1] // 2), max(1, m.shape[0] // 2)
        mips.append(np.asarray(Image.fromarray(m).resize((nw, nh), Image.BOX)))
    refl = ((rgb.reshape(-1, 3).mean(0) / 255.0) ** 2.2)
    hdr = struct.pack('<4sII I HH I HH 4x 3f 4x f I B i BB H',
                      b'VTF\0', 7, 2, 80, w, h, 0, 1, 0,
                      refl[0], refl[1], refl[2], 1.0, 13, len(mips), -1, 0, 0, 1)
    hdr += b'\0' * (80 - len(hdr))
    with open(path, 'wb') as f:
        f.write(hdr)
        for m in reversed(mips):
            f.write(dxt1(m))
