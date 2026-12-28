#!/usr/bin/env python3
"""zipalign-подобное выравнивание APK: resources.arsc и *.so без сжатия, offset % 4 == 0."""
import struct
import sys
import zipfile
import zlib


def build(src, dst):
    zin = zipfile.ZipFile(src, 'r')
    entries = []
    with open(dst, 'wb') as f:
        for info in zin.infolist():
            name = info.filename
            if name.endswith('/'):
                continue
            data = zin.read(name)
            raw = name.encode('utf-8')
            store = name == 'resources.arsc' or name.endswith('.so')
            method = zipfile.ZIP_STORED if store else zipfile.ZIP_DEFLATED
            if store:
                pad = (-f.tell()) % 4
                if pad:
                    f.write(b'\0' * pad)
            offset = f.tell()
            if store:
                payload = data
            else:
                compressor = zlib.compressobj(9, zlib.DEFLATED, -15)
                payload = compressor.compress(data) + compressor.flush()
            crc = zlib.crc32(data) & 0xFFFFFFFF
            f.write(b'PK\x03\x04')
            f.write(struct.pack('<HHHHHIIIHH', 20, 0, method, 0, 0x21,
                                crc, len(payload), len(data), len(raw), 0))
            f.write(raw)
            f.write(payload)
            entries.append((raw, method, crc, len(payload), len(data), offset))

        cd_start = f.tell()
        for raw, method, crc, csize, usize, offset in entries:
            f.write(b'PK\x01\x02')
            f.write(struct.pack('<HHHHHHIIIHHHHHII', 20, 20, 0, method, 0, 0x21,
                                crc, csize, usize, len(raw), 0, 0, 0, 0, 0, offset))
            f.write(raw)
        cd_size = f.tell() - cd_start
        f.write(b'PK\x05\x06')
        f.write(struct.pack('<HHHHIIH', 0, 0, len(entries), len(entries),
                            cd_size, cd_start, 0))
    zin.close()
    print('выровнено:', dst, len(entries), 'файлов')


if __name__ == '__main__':
    build(sys.argv[1], sys.argv[2])
