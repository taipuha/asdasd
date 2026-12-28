#!/usr/bin/env python3
"""Готовит mipmap-иконки приложения из одного PNG 1024x1024."""
import sys
import os
from PIL import Image

SIZES = {
    'mipmap-mdpi': 48,
    'mipmap-hdpi': 72,
    'mipmap-xhdpi': 96,
    'mipmap-xxhdpi': 144,
    'mipmap-xxxhdpi': 192,
}


def main():
    src, res_dir = sys.argv[1], sys.argv[2]
    img = Image.open(src).convert('RGBA')
    side = min(img.size)
    left = (img.width - side) // 2
    top = (img.height - side) // 2
    img = img.crop((left, top, left + side, top + side))
    for folder, size in SIZES.items():
        out_dir = os.path.join(res_dir, folder)
        os.makedirs(out_dir, exist_ok=True)
        img.resize((size, size), Image.LANCZOS).save(
            os.path.join(out_dir, 'ic_launcher.png'), optimize=True
        )
    # иконка 512 для сайта
    web_dir = os.path.join(os.path.dirname(res_dir), '..', 'icons')
    os.makedirs(web_dir, exist_ok=True)
    img.resize((512, 512), Image.LANCZOS).save(os.path.join(web_dir, 'icon-512.png'), optimize=True)
    img.resize((192, 192), Image.LANCZOS).save(os.path.join(web_dir, 'icon-192.png'), optimize=True)
    print('иконки готовы')


if __name__ == '__main__':
    main()
