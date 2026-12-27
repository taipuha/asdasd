"""Чтение/запись/оптимизация VMT (Valve Material Type).

VMT — это KeyVal-файл. «Рескин ради FPS» здесь работает лучше, чем замена
текстур: из материала выкидываются дорогие проходы движка (bump, phong, envmap,
detail, refract, proxies), а basetexture переводится на наш low-res вариант.
"""

from __future__ import annotations

import re
from pathlib import Path

class Node:
    """Узел VMT: имя + атрибуты (строки) и дочерние узлы."""

    def __init__(self, name: str = ""):
        self.name = name
        self.attrs: dict[str, str] = {}
        self.children: list["Node"] = []
        self.order: list[str] = []            # порядок ключей для аккуратной перезаписи

    # ------------------------------------------------------------------ API
    def set(self, key: str, value: str) -> None:
        if key not in self.attrs:
            self.order.append(key)
        self.attrs[key] = str(value)

    def get(self, key: str, default=None):
        return self.attrs.get(key, default)

    def pop(self, key: str):
        if key in self.attrs:
            self.order.remove(key)
            return self.attrs.pop(key)
        return None

    def child(self, name: str) -> "Node | None":
        for c in self.children:
            if c.name.lower() == name.lower():
                return c
        return None

    def remove_child(self, name: str) -> "Node | None":
        for i, c in enumerate(self.children):
            if c.name.lower() == name.lower():
                return self.children.pop(i)
        return None

    def add_child(self, node: "Node") -> "Node":
        self.children.append(node)
        return node

    # ----------------------------------------------------------------- text
    def dumps(self, indent: int = 0) -> str:
        pad = "    " * indent
        lines = [f'{pad}"{self.name}"' if self.name else pad.rstrip()]
        lines.append(f"{pad}{{")
        for k in self.order:
            if k in self.attrs:
                lines.append(f'{pad}    "{k}" "{self.attrs[k]}"')
        for c in self.children:
            lines.append(c.dumps(indent + 1))
        lines.append(f"{pad}}}")
        return "\n".join(lines)

    def __repr__(self) -> str:                                # pragma: no cover
        return f"<Node {self.name} attrs={len(self.attrs)} kids={[c.name for c in self.children]}>"


def parse_vmt(text: str) -> Node:
    """Разбирает VMT: вложенные блоки + пары "ключ" "значение"."""
    root = _parse_block(text.replace("\ufeff", ""), "ROOT")
    return root.children[0] if root.children else root


def _parse_block(text: str, name: str) -> Node:
    node = Node(name)
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch.isspace():
            i += 1
            continue
        if ch != '"':
            i += 1
            continue
        j = text.index('"', i + 1)
        key = text[i + 1:j]
        k = j + 1
        while k < n and text[k].isspace():
            k += 1
        if k < n and text[k] == "{":
            depth, m = 1, k + 1
            while m < n and depth:
                if text[m] == "{":
                    depth += 1
                elif text[m] == "}":
                    depth -= 1
                m += 1
            node.add_child(_parse_block(text[k + 1:m - 1], key))
            i = m
            continue
        if k < n and text[k] == '"':
            e = text.index('"', k + 1)
            node.set(key, text[k + 1:e])
            i = e + 1
            continue
        node.set(key, "")
        i = j + 1
    return node


def dumps(node: Node) -> str:
    return node.dumps(0) + "\n"


def read_vmt(path: str | Path) -> Node:
    return parse_vmt(Path(path).read_text(encoding="utf-8-sig", errors="replace"))


def write_vmt(path: str | Path, node: Node) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(dumps(node), encoding="utf-8")
    return p


# ------------------------------------------------------------------- "lite"

# дорогие проходы Source, которые можно убрать без потери узнаваемости карты
STRIP_KEYS = [
    "$bumpmap", "$normalmap", "$phong", "$phongtint", "$phongexponent", "$phongboost",
    "$phongfresnelranges", "$rimlight", "$rimlightexponent", "$rimlightboost",
    "$envmap", "$envmapmask", "$envmaptint", "$envmapcontrast", "$envmapsaturation",
    "$envmapfresnel", "$basealphaenvmapmask", "$additive",
    "$detail", "$detailblendmode", "$detailblendtintbybasealpha", "$detailnormal",
    "$parallaxmap", "$parallaxmapscale", "$refract", "$refractamount", "$reflectivity",
    "$diffuseexp", "$selfillumtint", "$scrollscale", "$scrollrotate",
]
STRIP_CHILDREN = ["Proxies", "TextureTransform", "VertexAlphaTest"]

# что оставляем обязательно: иначе ломается внешний вид/коллизия/прозрачность
KEEP_KEYS = ["$basetexture", "$surfaceprop", "$translucent", "$halflambert",
             "$nocull", "$vertexcolor", "$vertexalpha", "$model", "$decal",
             "$translucentwater", "$water", "$nofog", "$blendmodulatetexture",
             "$alpha", "$seamless_scale"]


def lite(node: Node, *, keep: list[str] | None = None, strip_children: bool = True,
         force: dict[str, str] | None = None) -> tuple[Node, list[str]]:
    """Возвращает (оптимизированный узел, список изменений)."""
    changes: list[str] = []
    keepset = {k.lower() for k in (keep or [])} | {k.lower() for k in KEEP_KEYS}
    for k in list(node.attrs):
        kl = k.lower()
        if kl in (s.lower() for s in STRIP_KEYS) and kl not in keepset:
            changes.append(f"-{k}={node.attrs[k]}")
            node.pop(k)
    if strip_children:
        for c in list(node.children):
            if c.name in STRIP_CHILDREN or c.name.lower() in ("proxies", "texturetransform"):
                changes.append(f"-block:{c.name}")
                node.children.remove(c)
    # вложенные блоки (локалитеты, прокси у скинов) тоже чистим рекурсивно
    for c in node.children:
        _, sub = lite(c, keep=keep, strip_children=strip_children, force=None)
        changes += sub
    for k, v in (force or {}).items():
        node.set(k, v)
        changes.append(f"+{k}={v}")
    return node, changes


def lite_file(path: str | Path, out: str | Path | None = None, **kw) -> tuple[Path, list[str]]:
    src = Path(path)
    node = read_vmt(src)
    node, changes = lite(node, **kw)
    dst = Path(out) if out else src
    write_vmt(dst, node)
    return dst, changes
