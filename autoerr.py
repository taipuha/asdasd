import os, re, sys
sys.path.insert(0, '/tmp')
from fixinc import resolve


def insert_include(path, hdr):
    txt = open(path, encoding='utf-8', errors='surrogateescape').read()
    inc = '#include ' + hdr
    if inc in txt:
        return False
    m = re.search(r'^[ \t]*#[ \t]*include[^\n]*$', txt, re.M)
    if m:
        txt = txt[:m.end()] + '\n' + inc + txt[m.end():]
    else:
        txt = inc + '\n' + txt
    open(path, 'w', encoding='utf-8', errors='surrogateescape').write(txt)
    return True


out = sys.stdin.read()

# 1) отсутствующий файл заголовка: имя с бэксшлом или неверным регистром -> правим строку include
for line in out.splitlines():
    if 'fatal error:' in line and 'No such file' in line:
        try:
            name = line.split('fatal error: ', 1)[1].split(': No such file', 1)[0].strip()
        except Exception:
            name = ''
        # путь исходника: ../path.cpp:13:10:
        head = line.split(': fatal error: ', 1)[0]
        parts = head.rsplit(':', 2)
        srcfile = parts[0] if len(parts) == 3 else ''
        fixed = False
        if srcfile:
            for base in ('/tmp/se/build', '/tmp/se'):
                p = os.path.join(base, srcfile)
                if os.path.exists(p):
                    try:
                        lines = open(p, encoding='utf-8', errors='surrogateescape').read().splitlines(True)
                    except OSError:
                        continue
                    want = name.replace(chr(92), '/')
                    for idx, l in enumerate(lines):
                        if 'include' in l and name in l:
                            nl = l.replace(name, want)
                            if nl != l:
                                lines[idx] = nl
                                open(p, 'w', encoding='utf-8', errors='surrogateescape').write(''.join(lines))
                                fixed = True
                                print('INCFIX %s: %s -> %s' % (srcfile, name, want))
                                break
                    break
        if not fixed:
            r = resolve(name.replace(chr(92), '/'))
            if r:
                print('FILE_OK ' + r)
            else:
                print('FILE_FAIL ' + name)
        sys.exit(0)

# 2) gcc note: 'X' is defined in header '<H>'
seen = set()
fixed = 0
for line in out.splitlines():
    if ': note: ' not in line or 'is defined in header' not in line:
        continue
    head = line.split(': note: ', 1)[0]
    parts = head.rsplit(':', 2)
    if len(parts) != 3:
        continue
    f = parts[0]
    a = line.find('<')
    b = line.find('>', a + 1) if a >= 0 else -1
    if a < 0 or b < 0:
        continue
    h = line[a + 1:b]
    key = (f, h)
    if key in seen:
        continue
    seen.add(key)
    p = os.path.join('/tmp/se/build', f)
    if not os.path.exists(p):
        p = os.path.join('/tmp/se', f)
    if os.path.exists(p) and insert_include(p, '<' + h + '>'):
        fixed += 1
        print('INC_OK %s <%s>' % (f, h))

if fixed == 0:
    print('NO_AUTO_FIX')
