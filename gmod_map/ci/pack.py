"""Пакует собственные материалы в pakfile-лумп BSP и проверяет, что все материалы карты доступны.
Использование: pack.py <bsp> <materials_dir> <gmod_dir> <report.json>"""
import io
import json
import os
import re
import struct
import sys
import zipfile

sys.path.insert(0, os.path.dirname(__file__))
import vpklib  # noqa: E402

bsp, matdir, gmod, report = sys.argv[1:5]
d = bytearray(open(bsp, 'rb').read())
ofs, ln = struct.unpack_from('<ii', d, 8 + 16 * 40)
old = zipfile.ZipFile(io.BytesIO(bytes(d[ofs:ofs + ln])))
buf = io.BytesIO()
with zipfile.ZipFile(buf, 'w', zipfile.ZIP_STORED) as z:
    for n in old.namelist():
        z.writestr(n, old.read(n))
    have = {n.lower() for n in old.namelist()}
    added = 0
    for r, _, fs in os.walk(matdir):
        for f in fs:
            arc = 'materials/' + os.path.relpath(os.path.join(r, f), matdir).replace('\\', '/').lower()
            if arc not in have:
                z.write(os.path.join(r, f), arc)
                added += 1
pak = buf.getvalue()
while len(d) % 4:
    d.append(0)
struct.pack_into('<ii', d, 8 + 16 * 40, len(d), len(pak))
d += pak
open(bsp, 'wb').write(d)

# проверка: каждый материал из BSP и его $basetexture есть в pak или в VPK игры
pz = zipfile.ZipFile(io.BytesIO(pak))
pk = {n.lower(): n for n in pz.namelist()}
idx = vpklib.index(gmod)


def read(p):
    p = p.lower().replace('\\', '/')
    if p in pk:
        return pz.read(pk[p])
    if p in idx:
        return vpklib.read_file(idx[p])


lump = lambda i: bytes(d[struct.unpack_from('<i', d, 8 + 16 * i)[0]:][:struct.unpack_from('<i', d, 12 + 16 * i)[0]])
names = sorted({s.decode().lower() for s in lump(43).split(b'\0') if s})
missing = []
for n in names:
    if n.startswith('tools/'):
        continue
    t = read('materials/' + n + '.vmt')
    if t is None:
        missing.append(n + '.vmt')
        continue
    for tex in re.findall(r'\$(?:basetexture2?|bumpmap|normalmap)"?\s+"?([^"\r\n]+?)"?\s*[\r\n]', t.decode('latin1'), re.I):
        tex = tex.strip().lower().replace('\\', '/')
        if not tex.startswith(('_rt_', 'env_')) and read('materials/' + re.sub(r'\.vtf$', '', tex) + '.vtf') is None:
            missing.append(n + ' -> ' + tex)
res = dict(materials_in_bsp=len(names), packed_files=len(pk), added=added, missing=missing, bsp_bytes=len(d))
json.dump(res, open(report, 'w'), indent=1)
print(json.dumps(res))
