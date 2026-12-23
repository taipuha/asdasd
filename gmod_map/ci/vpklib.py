"""Минимальный читатель VPK (v1/v2) и габаритов MDL."""
import os, struct, glob

def read_dir(path):
    """{внутренний путь: (vpk_dir, archive_index, offset, length, preload)}"""
    out = {}
    with open(path, 'rb') as f:
        sig, ver, tree = struct.unpack('<III', f.read(12))
        assert sig == 0x55aa1234, path
        hdr = 12 if ver == 1 else 28
        f.seek(hdr)
        def s():
            b = bytearray()
            while True:
                c = f.read(1)
                if c in (b'\0', b''):
                    return b.decode('latin1')
                b += c
        while True:
            ext = s()
            if not ext: break
            while True:
                d = s()
                if not d: break
                while True:
                    n = s()
                    if not n: break
                    crc, pre, arc, off, ln, _ = struct.unpack('<IHHIIH', f.read(18))
                    preload = f.read(pre)
                    if arc == 0x7fff: off += hdr + tree
                    full = ('' if d == ' ' else d + '/') + n + '.' + ext
                    out[full.lower()] = (path, arc, off, ln, preload)
    return out

def read_file(ent):
    path, arc, off, ln, pre = ent
    if ln == 0: return pre
    if arc != 0x7fff:
        path = path.replace('_dir.vpk', '_%03d.vpk' % arc)
    with open(path, 'rb') as f:
        f.seek(off)
        return pre + f.read(ln)

def index(root):
    idx = {}
    for p in sorted(glob.glob(os.path.join(root, '**', '*_dir.vpk'), recursive=True)):
        for k, v in read_dir(p).items():
            idx.setdefault(k, v)
    return idx

def mdl_info(data):
    if data[:4] != b'IDST': return None
    hmin = struct.unpack_from('<3f', data, 104); hmax = struct.unpack_from('<3f', data, 116)
    flags = struct.unpack_from('<i', data, 152)[0]
    return {'min': [round(x, 1) for x in hmin], 'max': [round(x, 1) for x in hmax],
            'staticprop': bool(flags & 0x10)}
