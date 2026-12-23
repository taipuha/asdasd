"""Офлайн-рендер скомпилированного BSP (лайтмапы из VRAD, текстуры и модели из VPK).
Это НЕ скриншоты из игры: эффекты движка (вода, отражения, туман, HDR) упрощены.
Использование: render.py <bsp> <gmod_dir> <outdir> <cameras.json>
"""
import io
import json
import math
import os
import re
import struct
import sys
import zipfile

import moderngl
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import vpklib  # noqa: E402

bsp_path, gmod, outdir, cam_path = sys.argv[1:5]
os.makedirs(outdir, exist_ok=True)
data = open(bsp_path, 'rb').read()
LUMP = [struct.unpack_from('<iii4s', data, 8 + 16 * i) for i in range(64)]


def lump(i):
    o, l = LUMP[i][0], LUMP[i][1]
    return data[o:o + l]


VPK = vpklib.index(gmod)
PAK = zipfile.ZipFile(io.BytesIO(lump(40)))
PAKN = {n.lower(): n for n in PAK.namelist()}


def read(path):
    p = path.lower().replace('\\', '/')
    if p in PAKN:
        return PAK.read(PAKN[p])
    if p in VPK:
        return vpklib.read_file(VPK[p])
    return None


# ---------------------------------------------------------------- материалы
def vtf_image(buf):
    ver = struct.unpack_from('<II', buf, 4)
    hsize = struct.unpack_from('<I', buf, 12)[0]
    w, h = struct.unpack_from('<HH', buf, 16)
    frames = struct.unpack_from('<H', buf, 24)[0]
    fmt = struct.unpack_from('<i', buf, 52)[0]
    mips = buf[56]
    lfmt = struct.unpack_from('<i', buf, 57)[0]
    lw, lh = buf[61], buf[62]

    def size(f, w, h):
        if f in (13, 20):
            return max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * 8
        if f in (14, 15):
            return max(1, (w + 3) // 4) * max(1, (h + 3) // 4) * 16
        return w * h * {0: 4, 1: 4, 2: 3, 3: 3, 11: 4, 12: 4, 16: 4, 4: 2, 5: 1, 6: 2}.get(f, 4)

    if ver[1] >= 3:
        nres = struct.unpack_from('<I', buf, 68)[0]
        off = None
        for i in range(nres):
            tag, flags, o = struct.unpack_from('<3sBI', buf, 80 + 8 * i)
            if tag == b'\x30\0\0':
                off = o
    else:
        off = hsize + (size(lfmt, lw, lh) if lfmt != -1 and lw else 0)
    faces = 1
    for m in range(mips - 1, 0, -1):
        off += size(fmt, max(1, w >> m), max(1, h >> m)) * frames * faces
    raw = buf[off:off + size(fmt, w, h)]
    if fmt in (13, 14, 15, 20):
        cc = {13: b'DXT1', 20: b'DXT1', 14: b'DXT3', 15: b'DXT5'}[fmt]
        dds = b'DDS ' + struct.pack('<7I44x2I4s5I5I', 124, 0x81007, h, w, len(raw), 0, 0,
                                    32, 4, cc, 0, 0, 0, 0, 0, 0x1000, 0, 0, 0, 0)
        return Image.open(io.BytesIO(dds + raw)).convert('RGBA')
    mode = {0: ('RGBA', 'RGBA'), 2: ('RGB', 'RGB'), 3: ('RGB', 'BGR'), 12: ('RGBA', 'BGRA'),
            16: ('RGB', 'BGRX'), 1: ('RGBA', 'ABGR')}.get(fmt)
    if not mode:
        raise ValueError('vtf format %d' % fmt)
    return Image.frombytes(mode[0], (w, h), raw, 'raw', mode[1]).convert('RGBA')


def parse_vmt(name, depth=0):
    t = read('materials/' + name + '.vmt')
    if t is None:
        return None
    t = t.decode('latin1')
    t = re.sub(r'//[^\n]*', '', t)
    kv = {k.lower(): v for k, v in re.findall(r'"?(\$[a-z0-9_]+|include)"?[ \t]+"?([^"\r\n{}]+?)"?[ \t]*(?=[\r\n}])', t, re.I)}
    kv['shader'] = t.strip().split()[0].strip('"{').lower()
    if 'include' in kv and depth < 4:
        base = parse_vmt(re.sub(r'^materials/|\.vmt$', '', kv['include'].lower().replace('\\', '/')), depth + 1) or {}
        base.update({k: v for k, v in kv.items() if k not in ('include', 'shader')})
        return base
    return kv


ctx = moderngl.create_standalone_context(backend='egl')
TEX = {}
missing = set()


def texture(path):
    path = path.lower().replace('\\', '/').strip()
    if path.endswith('.vtf'):
        path = path[:-4]
    if path not in TEX:
        buf = read('materials/' + path + '.vtf')
        try:
            im = vtf_image(buf) if buf else None
        except Exception as e:
            print('vtf', path, e)
            im = None
        if im is None:
            missing.add(path)
            im = Image.new('RGBA', (4, 4), (255, 0, 255, 255))
        t = ctx.texture(im.size, 4, im.tobytes())
        t.build_mipmaps()
        t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        t.anisotropy = 8.0
        TEX[path] = t
    return TEX[path]


MATS = {}


def material(name):
    name = name.lower().replace('\\', '/')
    if name not in MATS:
        kv = parse_vmt(name)
        m = dict(tex=None, tex2=None, alpha=0, blend=1.0, water=False, skip=name.startswith('tools/'), unlit=False)
        if kv is None:
            missing.add(name)
            m['tex'] = texture('__missing__')
        elif kv['shader'] == 'water' or 'water_canals' in name:
            m['water'] = True
        else:
            m['tex'] = texture(kv.get('$basetexture', '__missing__'))
            if '$basetexture2' in kv:
                m['tex2'] = texture(kv['$basetexture2'])
            if kv.get('$alphatest', '0').strip() == '1':
                m['alpha'] = 0.5
            if kv.get('$translucent', '0').strip() == '1' or 'glass' in name:
                m['blend'] = float(kv.get('$alpha', '0.45'))
            m['unlit'] = kv['shader'] == 'unlitgeneric' or name.startswith('lights/')
        MATS[name] = m
    return MATS[name]


# ---------------------------------------------------------------- геометрия BSP
verts = np.frombuffer(lump(3), '<f4').reshape(-1, 3)
edges = np.frombuffer(lump(12), '<u2').reshape(-1, 2)
surfedges = np.frombuffer(lump(13), '<i4')
texinfo = [struct.unpack_from('<16fii', lump(6), i) for i in range(0, len(lump(6)), 72)]
texdata = [struct.unpack_from('<3f5i', lump(2), i) for i in range(0, len(lump(2)), 32)]
strtab = np.frombuffer(lump(44), '<i4')
strdata = lump(43)


def texname(i):
    o = strtab[texdata[i][3]]
    return strdata[o:strdata.index(b'\0', o)].decode()


faces_raw = lump(7) if len(lump(7)) else lump(58)
lighting = lump(8) if len(lump(8)) else lump(53)
light_arr = np.frombuffer(lighting, np.uint8).reshape(-1, 4)
rgb = light_arr[:, :3].astype(np.float32) / 255.0 * np.exp2(light_arr[:, 3].view(np.int8).astype(np.float32))[:, None]
ATLAS = 4096
atlas = np.zeros((ATLAS, ATLAS, 3), np.float32)
atlas[:4, :4] = 1.0
ax, ay, ah = 8, 0, 8
dispinfo = lump(26)
dverts = np.frombuffer(lump(33), '<f4').reshape(-1, 5)


def place(ofs, w, h):
    global ax, ay, ah
    if ax + w + 2 > ATLAS:
        ax, ay, ah = 0, ay + ah + 2, 0
    assert ay + h + 2 < ATLAS, 'lightmap atlas overflow'
    block = rgb[ofs // 4: ofs // 4 + w * h].reshape(h, w, 3)
    atlas[ay:ay + h + 2, ax:ax + w + 2] = np.pad(block, ((1, 1), (1, 1), (0, 0)), 'edge')
    r = (ax + 1, ay + 1)
    ax += w + 2
    ah = max(ah, h)
    return r


batches = {}     # material -> list of vertex arrays [pos3, uv2, lm2, alpha1, light3]


def add(mat, arr):
    batches.setdefault(mat, []).append(arr)


def face_geom(fi, offset=np.zeros(3)):
    f = struct.unpack_from('<HBBihhhh4BifiiiiiHHI', faces_raw, fi * 56)
    first, num, ti, di = f[3], f[4], f[5], f[6]
    lightofs, mins, size = f[12], (f[14], f[15]), (f[16], f[17])
    info = texinfo[ti]
    flags, td = info[16], info[17]
    if flags & (0x2 | 0x4 | 0x80 | 0x100 | 0x200):     # sky2d, sky, nodraw, hint, skip
        return
    name = texname(td)
    if material(name)['skip']:
        return
    pts = []
    for k in range(num):
        se = surfedges[first + k]
        pts.append(verts[edges[abs(se)][0 if se >= 0 else 1]])
    pts = np.array(pts, np.float64)
    tv = np.array(info[0:8]).reshape(2, 4)
    lv = np.array(info[8:16]).reshape(2, 4)
    tw, th = texdata[td][4], texdata[td][5]
    w, h = size[0] + 1, size[1] + 1
    loc = place(lightofs, w, h) if lightofs >= 0 else None

    def uv_of(p):
        return (p @ tv[:, :3].T + tv[:, 3]) / np.array([tw, th])

    if di >= 0:
        sp = np.array(struct.unpack_from('<3f', dispinfo, di * 176))
        vstart, _, power = struct.unpack_from('<iii', dispinfo, di * 176 + 12)
        s = int(np.argmin(((pts - sp) ** 2).sum(1)))
        p = np.roll(pts, -s, axis=0)
        n = 2 ** power + 1
        t = np.linspace(0, 1, n)
        e0 = p[0] + (p[1] - p[0]) * t[:, None]
        e1 = p[3] + (p[2] - p[3]) * t[:, None]
        base = e0[:, None, :] + (e1 - e0)[:, None, :] * t[None, :, None]
        dv = dverts[vstart:vstart + n * n].reshape(n, n, 5)
        pos = base + dv[:, :, :3] * dv[:, :, 3:4]
        uv = uv_of(base.reshape(-1, 3)).reshape(n, n, 2)
        alpha = dv[:, :, 4] / 255.0
        lm = np.stack(np.broadcast_arrays(t[None, :] * size[0], t[:, None] * size[1]), -1)
        lm = (lm + 0.5 + np.array(loc if loc else (0, 0))) / ATLAS if loc else np.full((n, n, 2), 1.5 / ATLAS)
        rows = np.concatenate([pos, uv, lm, alpha[..., None], np.zeros((n, n, 3))], -1)
        tris = []
        for i in range(n - 1):
            for j in range(n - 1):
                a, b, c, d = rows[i, j], rows[i + 1, j], rows[i + 1, j + 1], rows[i, j + 1]
                tris += [a, b, c, a, c, d]
        add(name, np.array(tris))
        return
    uv = uv_of(pts)
    if loc:
        lm = pts @ lv[:, :3].T + lv[:, 3] - np.array(mins)
        lm = (lm + 0.5 + np.array(loc)) / ATLAS
    else:
        lm = np.full((num, 2), 1.5 / ATLAS)
    rows = np.concatenate([pts + offset, uv, lm, np.zeros((num, 4))], 1)
    tris = []
    for k in range(1, num - 1):
        tris += [rows[0], rows[k], rows[k + 1]]
    add(name, np.array(tris))


models = [struct.unpack_from('<9f3i', lump(14), i) for i in range(0, len(lump(14)), 48)]
ents = []
for block in re.findall(r'\{([^{}]*)\}', lump(0).decode('latin1')):
    ents.append(dict(re.findall(r'"([^"]*)" "([^"]*)"', block)))
for i in range(models[0][10], models[0][10] + models[0][11]):
    face_geom(i)
for e in ents:
    m = e.get('model', '')
    if m.startswith('*'):
        md = models[int(m[1:])]
        off = np.array([float(x) for x in e.get('origin', '0 0 0').split()])
        for i in range(md[10], md[10] + md[11]):
            face_geom(i, off)

# ---------------------------------------------------------------- модели
SUN = np.array([math.cos(math.radians(232 - 180)), math.sin(math.radians(232 - 180)), math.sin(math.radians(46))])
SUN /= np.linalg.norm(SUN)
MDL = {}


def load_model(path):
    if path in MDL:
        return MDL[path]
    base = path[:-4]
    mdl, vvd, vtx = read(path), read(base + '.vvd'), read(base + '.dx90.vtx')
    out = []
    if not (mdl and vvd and vtx):
        missing.add(path)
        MDL[path] = out
        return out
    ntex, texi, ncd, cdi = struct.unpack_from('<4i', mdl, 204)
    cstr = lambda b, o: b[o:b.index(b'\0', o)].decode('latin1')
    names = [cstr(mdl, texi + 64 * i + struct.unpack_from('<i', mdl, texi + 64 * i)[0]) for i in range(ntex)]
    cds = [cstr(mdl, struct.unpack_from('<i', mdl, cdi + 4 * i)[0]) for i in range(ncd)]
    nskinref, nfam, skini = struct.unpack_from('<3i', mdl, 220)
    skin = struct.unpack_from('<%dh' % nskinref, mdl, skini)
    nfix, fixo, vdo = struct.unpack_from('<3i', vvd, 48)
    nlod0 = struct.unpack_from('<i', vvd, 16)[0]
    raw = np.frombuffer(vvd, np.uint8, offset=vdo, count=(len(vvd) - vdo) // 48 * 48).reshape(-1, 48)
    if nfix:
        parts = []
        for i in range(nfix):
            lod, src, num = struct.unpack_from('<3i', vvd, fixo + 12 * i)
            parts.append(raw[src:src + num])
        raw = np.concatenate(parts)
    vd = np.frombuffer(raw[:nlod0, 16:48].tobytes(), '<f4').reshape(-1, 8)
    nbp, bpi = struct.unpack_from('<2i', mdl, 232)
    vbpo = struct.unpack_from('<i', vtx, 32)[0]
    for b in range(nbp):
        bo = bpi + 16 * b
        _, nm, _, mi = struct.unpack_from('<4i', mdl, bo)
        vb = vbpo + 8 * b
        _, vmo = struct.unpack_from('<2i', vtx, vb)
        for m in range(1):      # только первый вариант bodygroup
            mo = bo + mi + 148 * m
            nmesh, meshi, _, vindex = struct.unpack_from('<4i', mdl, mo + 72)
            vm = vb + vmo + 8 * m
            _, lodo = struct.unpack_from('<2i', vtx, vm)
            lod = vm + lodo
            _, mesho = struct.unpack_from('<2i', vtx, lod)
            for k in range(nmesh):
                me = mo + meshi + 116 * k
                matid, _, _, voff = struct.unpack_from('<4i', mdl, me)
                vmesh = lod + mesho + 9 * k
                nsg, sgo = struct.unpack_from('<2i', vtx, vmesh)
                tris = []
                for g in range(nsg):
                    sg = vmesh + sgo + 25 * g
                    nv, vo, ni, io_ = struct.unpack_from('<4i', vtx, sg)
                    ids = [struct.unpack_from('<H', vtx, sg + vo + 9 * q + 4)[0] for q in range(nv)]
                    idx = np.frombuffer(vtx, '<u2', ni, sg + io_)
                    tris += [vindex // 48 + voff + ids[q] for q in idx]
                if not tris:
                    continue
                tname = names[skin[matid]] if matid < len(skin) else names[0]
                mat = None
                for cd in cds:
                    cand = (cd + tname).replace('\\', '/').lstrip('/').lower()
                    if read('materials/' + cand + '.vmt') is not None:
                        mat = cand
                        break
                out.append((mat or tname.lower(), vd[np.array(tris)]))
    MDL[path] = out
    return out


def place_model(path, origin, angles):
    pitch, yaw, roll = [math.radians(a) for a in angles]
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    R = np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1]]) @ np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])
    for mat, vd in load_model(path):
        pos = vd[:, :3] @ R.T + origin
        nrm = vd[:, 3:6] @ R.T
        li = np.array([0.20, 0.23, 0.28]) + np.clip(nrm @ SUN, 0, 1)[:, None] * np.array([0.75, 0.68, 0.55])
        n = len(pos)
        add(mat, np.concatenate([pos, vd[:, 6:8], np.full((n, 2), -1.0), np.zeros((n, 1)), li], 1))


gl = lump(35)
for i in range(struct.unpack_from('<i', gl, 0)[0]):
    gid, gflags, gver, ofs, ln = struct.unpack_from('<iHHii', gl, 4 + 16 * i)
    if gid == 0x73707270:
        b = data[ofs:ofs + ln]
        n = struct.unpack_from('<i', b, 0)[0]
        names = [b[4 + 128 * k:4 + 128 * (k + 1)].split(b'\0')[0].decode() for k in range(n)]
        o = 4 + 128 * n
        nl = struct.unpack_from('<i', b, o)[0]
        o += 4 + 2 * nl
        cnt = struct.unpack_from('<i', b, o)[0]
        o += 4
        stride = (len(b) - o) // cnt
        for k in range(cnt):
            v = struct.unpack_from('<6fH', b, o + stride * k)
            place_model(names[v[6]].lower(), np.array(v[0:3]), v[3:6])
        print('static props', cnt)
for e in ents:
    if e.get('classname') in ('prop_door_rotating', 'prop_dynamic'):
        place_model(e['model'].lower(), np.array([float(x) for x in e['origin'].split()]),
                    [float(x) for x in e.get('angles', '0 0 0').split()])

# ---------------------------------------------------------------- отрисовка
prog = ctx.program(vertex_shader='''#version 330
uniform mat4 mvp; in vec3 p; in vec2 uv; in vec2 lm; in float a; in vec3 li;
out vec2 vuv; out vec2 vlm; out float va; out vec3 vli; out vec3 wp;
void main(){ gl_Position = mvp * vec4(p,1); vuv=uv; vlm=lm; va=a; vli=li; wp=p; }''',
                   fragment_shader='''#version 330
uniform sampler2D t0; uniform sampler2D t1; uniform sampler2D atlas; uniform vec3 eye;
uniform float maxy; uniform float cut; uniform float blend; uniform int blend2; uniform int unlit; uniform int water;
in vec2 vuv; in vec2 vlm; in float va; in vec3 vli; in vec3 wp; out vec4 o;
void main(){
  if (wp.y > maxy) discard;
  vec4 c = texture(t0, vuv);
  if (blend2==1) c = mix(c, texture(t1, vuv), clamp(va,0.0,1.0));
  if (cut>0.0 && c.a<cut) discard;
  vec3 light = vlm.x < 0.0 ? vli : texture(atlas, vlm).rgb;
  vec3 col = pow(c.rgb, vec3(2.2)) * light;
  if (unlit==1) col = pow(c.rgb, vec3(2.2));
  float al = blend;
  if (water==1) {
    vec3 v = normalize(eye - wp);
    float fr = pow(1.0 - max(v.z,0.0), 3.0);
    float rip = 0.5 + 0.5*sin(wp.x*0.045 + sin(wp.y*0.021)*3.0)*sin(wp.y*0.033);
    col = mix(vec3(0.012,0.040,0.050), vec3(0.20,0.30,0.42), fr*0.8 + rip*0.06);
    al = 0.86;
  }
  float d = length(wp - eye);
  float fog = clamp((d-1800.0)/9200.0, 0.0, 0.55);
  col = col / (1.0 + col*0.18) * 1.12;
  col = pow(max(col,0.0), vec3(1.0/2.2));
  col = mix(col, vec3(0.69,0.75,0.80), fog);
  o = vec4(col, al);
}''')
at = ctx.texture((ATLAS, ATLAS), 3, atlas.astype('f4').tobytes(), dtype='f4')
at.filter = (moderngl.LINEAR, moderngl.LINEAR)
white = texture_white = ctx.texture((1, 1), 4, b'\xff' * 4)
draws = []
for name, arrs in batches.items():
    arr = np.concatenate(arrs).astype('f4')
    m = material(name)
    vbo = ctx.buffer(arr.tobytes())
    vao = ctx.vertex_array(prog, [(vbo, '3f 2f 2f 1f 3f', 'p', 'uv', 'lm', 'a', 'li')])
    draws.append((m, vao))
draws.sort(key=lambda d: (d[0]['water'] or d[0]['blend'] < 1))
W, H = 1600, 900
ms = ctx.simple_framebuffer((W * 2, H * 2), components=4)
ms.use()


def look(eye, at_, fov):
    f = np.array(at_, float) - eye
    f /= np.linalg.norm(f)
    r = np.cross(f, (0, 0, 1))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    view = np.identity(4)
    view[0, :3], view[1, :3], view[2, :3] = r, u, -f
    view[:3, 3] = -view[:3, :3] @ eye
    n, fa = 6.0, 40000.0
    t = math.tan(math.radians(fov) / 2)
    proj = np.array([[1 / t, 0, 0, 0], [0, W / H / t, 0, 0], [0, 0, (fa + n) / (n - fa), 2 * fa * n / (n - fa)], [0, 0, -1, 0]])
    return (proj @ view).T.astype('f4').tobytes()


prog['t0'].value, prog['t1'].value, prog['atlas'].value = 0, 1, 2
for cam in json.load(open(cam_path)):
    eye = np.array(cam['eye'], float)
    ctx.clear(0.55, 0.68, 0.85, 1.0, depth=1.0)
    ctx.enable(moderngl.DEPTH_TEST)
    ctx.disable(moderngl.CULL_FACE)
    prog['mvp'].write(look(eye, cam['at'], cam.get('fov', 90)))
    prog['eye'].value = tuple(eye)
    prog['maxy'].value = cam.get('maxy', 1e9)
    for m, vao in draws:
        if m['water'] or m['blend'] < 1:
            ctx.enable(moderngl.BLEND)
        else:
            ctx.disable(moderngl.BLEND)
        (m['tex'] or white).use(0)
        (m['tex2'] or white).use(1)
        at.use(2)
        prog['cut'].value = m['alpha']
        prog['blend'].value = m['blend']
        prog['blend2'].value = 1 if m['tex2'] else 0
        prog['unlit'].value = 1 if m['unlit'] else 0
        prog['water'].value = 1 if m['water'] else 0
        vao.render(moderngl.TRIANGLES)
    im = Image.frombytes('RGB', (W * 2, H * 2), ms.read(components=3)).transpose(Image.FLIP_TOP_BOTTOM)
    im.resize((W, H), Image.LANCZOS).save(os.path.join(outdir, cam['name'] + '.jpg'), quality=88)
    print('rendered', cam['name'])
print('MISSING', sorted(missing))
open(os.path.join(outdir, 'missing.txt'), 'w').write('\n'.join(sorted(missing)))
# средняя яркость лайтмапов
print('lightmap mean', float(rgb.mean()), 'faces', len(faces_raw) // 56)
