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
rx = re.compile(r'(lamp|light_|bench|tree|pine|bush|shrub|hedge|trash|garbage|fence|sign|mail|hydrant|fountain|vend|dumpster|rock|boulder|barrel|payphone|phone|clock|flag|bollard|planter|pot|desk|chair|table|cabinet|locker|bed|radiator|grass|fern|log|stump|wood|crate|aircondition|antenna|gutter|pipe|pole|utility)')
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
