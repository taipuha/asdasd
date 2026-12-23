import sys, os, re, json
sys.path.insert(0, os.path.dirname(__file__))
import vpklib
server, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
with open(out + '/server_files.txt', 'w') as f:
    for r, d, fs in os.walk(server):
        for n in fs:
            if re.search(r'\.(vpk|so|dll|exe)$', n): f.write(os.path.relpath(os.path.join(r, n), server) + '\n')
idx = vpklib.index(server)
rx = re.compile(r'(door|window|roof|chimney|lamp|light_|bench|tree|pine|bush|shrub|hedge|trash|garbage|fence|sign|mail|hydrant|fountain|vend|dumpster|rock|boulder|barrel|payphone|phone|clock|flag|bollard|planter|pot|desk|chair|table|cabinet|locker|bed|radiator|grass|fern|log|stump|wood|crate|aircondition|antenna|gutter|pipe|pole|utility)')
models = {}
for k in idx:
    if k.startswith('models/') and k.endswith('.mdl') and rx.search(k):
        i = vpklib.mdl_info(vpklib.read_file(idx[k]))
        if i:
            i['phy'] = k[:-4] + '.phy' in idx
            i['vtx'] = k[:-4] + '.dx90.vtx' in idx
            i['vpk'] = os.path.basename(idx[k][0])
            models[k] = i
json.dump(models, open(out + '/models.json', 'w'), separators=(',', ':'), sort_keys=True)
mats = sorted(k for k in idx if k.startswith('materials/'))
print('models', len(models), 'materials', len(mats), 'vtf', sum(k.endswith('.vtf') for k in mats))
open(out + '/material_stats.txt', 'w').write('materials %d vmt %d vtf %d\n' % (len(mats), sum(k.endswith('.vmt') for k in mats), sum(k.endswith('.vtf') for k in mats)))

import struct
rows = []
folders = ('brick','concrete','wood','plaster','stone','tile','nature','metal','glass','building_template','buildings','skybox','maps_water','water','cs_italy','de_tides','props','models_brush')
for k in mats:
    if not k.endswith('.vmt') or k.split('/')[1] not in folders or k.split('/')[1]=='props': continue
    t = vpklib.read_file(idx[k]).decode('latin1', 'replace')
    sh = t.strip().split()[0].strip('"{') if t.strip() else '?'
    m = re.search(r'\$basetexture"?[\s]+"?([^"\r\n]+)', t, re.I)
    info = ''
    if m:
        v = 'materials/' + m.group(1).strip().lower().replace('\\', '/') + '.vtf'
        if v in idx:
            d = vpklib.read_file(idx[v])
            w, h = struct.unpack_from('<HH', d, 16); r = struct.unpack_from('<3f', d, 32)
            info = '%dx%d %d,%d,%d' % (w, h, *[min(255, int(255 * max(c, 0) ** (1 / 2.2))) for c in r])
        else: info = 'NOVTF'
    flags = ','.join(x for x in ('$translucent','$alphatest','%compile','$surfaceprop') if x in t.lower())
    rows.append('%s|%s|%s|%s' % (k[10:-4], sh, info, flags))
open(out + '/materials.txt', 'w').write('\n'.join(rows) + '\n')
