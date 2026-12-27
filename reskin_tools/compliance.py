"""Правила допустимости переопределений (соответствие правилам сервера).

Единый источник правды для build_pack / autoname / verify: что перекрывать
нельзя ни при каких настройках. См. docs/PRAVILA.md.

Логика простая: материал, у которого в оригинале есть альфа, нельзя делать
непрозрачным (перекрывает обзор = игровое преимущество) и нельзя делать
прозрачнее (правила запрещают прозрачные заменки). Поэтому такие пути просто
выносятся из покрытия.
"""

from __future__ import annotations

import re

# Имена материалов, которые в типовых HL2/CS:S-ассетах прозрачные или alpha-tested.
ALPHA_PRONE_RE = re.compile(
    r"(^|/)(glass|windows?|chain_?link|chainlink|fence|grate|grille|mesh|net|grass|foliage|"
    r"leaf|leaves|vine|curtain|screen|monitor|tv|light|lamp|neon|emissive|display|"
    r"holo|holo|decal|overlay|sprite|particle|water|blood|smoke|flame)",
    re.I,
)

# Служебные материалы: их замена не даёт FPS, но может сломать карту/читаемость.
SERVICE_RE = re.compile(
    r"(^|/)(tools|nodraw|clip|sky|skybox|invisible|hint|solid|origin|toolstrings|ai_|nav)",
    re.I,
)

# Знаки различия и читаемость — меняем только по явному согласованию с админом.
# Проверяем по ТОКАНАМ пути, а не подстрокой: иначе «metal_plate_floor» попадал бы
# как «номерной знак», а «textures/» — как «текст».
IDENTITY_WORDS = {
    "sign", "signs", "logo", "logos", "badge", "badges", "emblem", "emblems",
    "livery", "number", "numbers", "letter", "letters", "text", "texts",
    "license", "licence", "advertis", "advertising", "plaque",
}
IDENTITY_RE = re.compile(r"[^a-z0-9]+", re.I)

# Что запрещено в .vmt нашего пака.
FORBIDDEN_VMT_KEYS = {"$translucent", "$alphatest", "$alphareference", "$alpha",
                      "$selfillum", "$additive", "$nocull", "$nodecal"}


def violation(material: str, *, allow_identity: bool = False) -> str | None:
    """Возвращает причину, почему материал перекрывать нельзя (или None)."""
    m = material.replace("\\", "/").strip("/")
    if ALPHA_PRONE_RE.search(m):
        return "потенциально прозрачный материал (альфа) — не перекрываем"
    if SERVICE_RE.search(m):
        return "служебный материал карты (tools/clip/sky) — не перекрываем"
    if not allow_identity and IDENTITY_WORDS.intersection(IDENTITY_RE.split(m.lower())):
        return "знаки различия/текст/вывеска — только по согласованию с администрацией"
    return None


def filter_overrides(overrides: list[dict], *, allow_identity: bool = False) -> tuple[list[dict], list[tuple[str, str]]]:
    """([оставленные], [(имя, причина)]) — для манифестов и отчётов."""
    keep, dropped = [], []
    for ov in overrides:
        why = violation(ov.get("material", ""), allow_identity=allow_identity)
        (dropped.append((ov.get("material", "?"), why)) if why else keep.append(ov))
    return keep, dropped
