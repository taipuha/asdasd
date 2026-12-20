#!/usr/bin/env python3
"""Валидация VoidHorror против официальных JSON-схем Mojang + кросс-проверки ссылок.

Схемы берутся из распакованного bedrock-samples (каталог ../_ref/bedrock-samples-*).
Запуск:  python3 tools/validate_pack.py
"""
import glob
import json
import os
import re
import sys

import jsonschema
from jsonschema import RefResolver

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # void_horror/
BP = os.path.join(ROOT, "VoidHorror_BP")
RP = os.path.join(ROOT, "VoidHorror_RP")
REFS = sorted(glob.glob(os.path.join(os.path.dirname(ROOT), "_ref",
                                     "bedrock-samples-*", "metadata", "json_schemas")))
SCHEMA_ROOT = REFS[-1] if REFS else None

errors, warns = [], []


def err(msg):
    errors.append(msg)


def warn(msg):
    warns.append(msg)


def load(p):
    with open(p, encoding="utf-8") as f:
        text = f.read()
    # файлы bedrock-samples содержат // комментарии
    text = re.sub(r"(?<!:)//[^\n]*", "", text)
    return json.loads(text)


# ---------------------------------------------------------------- 1. JSON parse
def check_json_parse():
    n = 0
    for base in (BP, RP):
        for p in glob.glob(os.path.join(base, "**", "*.json"), recursive=True):
            try:
                load(p)
            except Exception as e:
                err(f"JSON parse {os.path.relpath(p, ROOT)}: {e}")
            n += 1
    return n


# ---------------------------------------------------------------- 2. mcfunction
def check_functions():
    fn_files = glob.glob(os.path.join(BP, "**", "*.mcfunction"), recursive=True)
    known = {os.path.relpath(p, os.path.join(BP, "functions"))[:-11].replace(os.sep, "/")
             for p in fn_files}
    sound_defs = set(load(os.path.join(RP, "sounds", "sound_definitions.json"))
                     .get("sound_definitions", {}).keys())
    particle_ids = set()
    for p in glob.glob(os.path.join(RP, "particles", "*.json")):
        try:
            d = load(p)
            particle_ids.add(d["particle_effect"]["description"]["identifier"])
        except Exception as e:
            err(f"particle {os.path.relpath(p, ROOT)}: {e}")
    fog_ids = set()
    for p in glob.glob(os.path.join(RP, "fogs", "*.json")):
        try:
            d = load(p)
            fog_ids.add(d.get("fog_identifier") or d.get("description", {}).get("identifier"))
        except Exception:
            pass
    entity_ids = set()
    for p in glob.glob(os.path.join(BP, "entities", "*.json")):
        entity_ids.add(load(p)["minecraft:entity"]["description"]["identifier"])

    for p in fn_files:
        rel = os.path.relpath(p, os.path.join(BP, "functions"))
        for i, line in enumerate(open(p, encoding="utf-8"), 1):
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith("/"):
                err(f"{rel}:{i} leading slash: {s}")
            m = re.match(r"(?:(?<=^)|(?<=run ))function (\S+)", s)
            if m and m.group(1) not in known:
                err(f"{rel}:{i} unknown function ref: {m.group(1)}")
            for m in re.finditer(r"tellraw|titleraw|title", s):
                jm = re.search(r"(\{.*\})\s*$", s)
                if jm:
                    try:
                        json.loads(jm.group(1))
                    except Exception as e:
                        err(f"{rel}:{i} bad json: {e}")
            for m in re.finditer(r"playsound (\S+)", s):
                if m.group(1) not in sound_defs:
                    err(f"{rel}:{i} unknown sound: {m.group(1)}")
            for m in re.finditer(r"particle (\S+)", s):
                if m.group(1) not in particle_ids:
                    err(f"{rel}:{i} unknown particle: {m.group(1)}")
            for m in re.finditer(r"(?:summon|kill|type=)(voidhorror:\S+?)[,\]\s]", s):
                if m.group(1) not in entity_ids:
                    err(f"{rel}:{i} unknown entity: {m.group(1)}")
    # tick.json
    tick = load(os.path.join(BP, "functions", "tick.json"))
    for f in tick.get("values", []):
        if f not in known:
            err(f"tick.json unknown function: {f}")
    return len(fn_files)


# ---------------------------------------------------------------- 3. schema val
def make_resolver():
    index = {}
    for p in glob.glob(os.path.join(SCHEMA_ROOT, "**", "*.json"), recursive=True):
        index.setdefault(os.path.basename(p), p)

    class R(RefResolver):
        def resolve_remote(self, uri):
            # схемы ссылаются относительно друг друга — ищем по имени файла
            name = uri.split("/")[-1].split("#")[0]
            name = name.replace("%20", " ").replace("%3A", ":")
            path = index.get(name)
            if path is None:
                raise jsonschema.RefResolutionError(f"unresolved {uri}")
            with open(path, encoding="utf-8") as f:
                return json.load(f)

    return R(base_uri="file:///", referrer={})


def schema_doc(kind):
    if kind == "actor":
        p = os.path.join(SCHEMA_ROOT, "server", "entity", "1.26.70", "ActorDocument.json")
    elif kind == "spawn":
        p = os.path.join(SCHEMA_ROOT, "server", "spawn", "1.21.50", "Spawn Rules.json")
    elif kind == "client":
        p = os.path.join(SCHEMA_ROOT, "client", "entity", "beta", "AtomicClientEntityDocument.json")
    elif kind == "manifest":
        p = os.path.join(SCHEMA_ROOT, "client_server", "packaging", "3.0.0", "Manifest.json")
    d = load(p)
    d.pop("$id", None)
    return d


def validate_doc(kind, doc, resolver=None):
    """Список (json_path, validator, message) для одного документа."""
    schema = schema_doc(kind)
    v = jsonschema.Draft7Validator(schema, resolver=resolver or make_resolver())
    return [(e.json_path, e.validator, e.message) for e in v.iter_errors(doc)]


def vanilla_baseline(kind):
    """Ошибки, которые ДАЖЕ у ванильных файлов = ложные срабатывания схемы."""
    if not SCHEMA_ROOT:
        return set()
    if kind == "spawn":
        cands = glob.glob(os.path.join(SCHEMA_ROOT, "..", "..",
                                       "behavior_pack", "spawn_rules", "*.json"))
        cands = [c for c in cands if "zombie" in c] or cands[:1]
        if not cands:
            return set()
        docs = [load(cands[0])["minecraft:spawn_rules"]]
    elif kind == "manifest":
        docs = [load(os.path.join(SCHEMA_ROOT, "..", "..",
                                  "behavior_pack", "manifest.json"))]
    else:
        return set()
    return {(jp, val) for jp, val, _ in validate_doc(kind, docs[0])}


def validate_instances(kind, instances):
    if not SCHEMA_ROOT:
        warn("bedrock-samples schemas not found — skipping schema validation")
        return
    resolver = make_resolver()
    baseline = vanilla_baseline(kind)
    for name, doc in instances:
        for jp, val, msg in validate_doc(kind, doc, resolver):
            if kind == "client" and "scripts.animate" in jp:
                continue  # известный false positive (ванильные файлы падают так же)
            if (jp, val) in baseline:
                warn(f"[{kind}] {name}: {jp} — то же, что у ванили (ложное срабатывание)")
                continue
            err(f"[{kind}] {name}: {jp}: {msg[:160]}")


def check_schemas():
    actors = [(os.path.relpath(p, ROOT), load(p)["minecraft:entity"])
              for p in sorted(glob.glob(os.path.join(BP, "entities", "*.json")))]
    validate_instances("actor", actors)
    spawns = [(os.path.relpath(p, ROOT), load(p)["minecraft:spawn_rules"])
              for p in sorted(glob.glob(os.path.join(BP, "spawn_rules", "*.json")))]
    validate_instances("spawn", spawns)
    clients = [(os.path.relpath(p, ROOT), load(p)["minecraft:client_entity"])
               for p in sorted(glob.glob(os.path.join(RP, "entity", "*.entity.json")))]
    validate_instances("client", clients)
    for base in (BP, RP):
        validate_instances("manifest", [(os.path.relpath(os.path.join(base, "manifest.json"), ROOT),
                                        load(os.path.join(base, "manifest.json")))])


# ---------------------------------------------------------------- 4. cross refs
def check_cross():
    # geometry ids
    geo_ids = set()
    for p in glob.glob(os.path.join(RP, "models", "**", "*.geo.json"), recursive=True):
        d = load(p)
        if "minecraft:geometry" in d:
            for g in d["minecraft:geometry"]:
                geo_ids.add(g["description"]["identifier"])
        else:
            geo_ids.update(k for k in d if k.startswith("geometry."))
    anims, acs, rcs = set(), set(), set()
    for p in glob.glob(os.path.join(RP, "animations", "*.json")):
        anims.update(load(p).get("animations", {}).keys())
    for p in glob.glob(os.path.join(RP, "animation_controllers", "*.json")):
        acs.update(load(p).get("animation_controllers", {}).keys())
    for p in glob.glob(os.path.join(RP, "render_controllers", "*.json")):
        rcs.update(load(p).get("render_controllers", {}).keys())
    tex_files = {os.path.relpath(p, RP)[:-4] for p in
                 glob.glob(os.path.join(RP, "textures", "**", "*.png"), recursive=True)}

    bp_ids = {load(p)["minecraft:entity"]["description"]["identifier"]
              for p in glob.glob(os.path.join(BP, "entities", "*.json"))}
    for p in sorted(glob.glob(os.path.join(RP, "entity", "*.entity.json"))):
        d = load(p)["minecraft:client_entity"]["description"]
        name = os.path.basename(p)
        if d["identifier"] not in bp_ids:
            err(f"{name}: identifier {d['identifier']} not in BP entities")
        for g in d.get("geometry", {}).values():
            if g not in geo_ids:
                err(f"{name}: geometry {g} missing")
        for t in d.get("textures", {}).values():
            if t not in tex_files:
                err(f"{name}: texture {t} missing")
        anim_map = d.get("animations", {})
        for a in anim_map.values():
            if a not in anims and a not in acs:
                err(f"{name}: anim/AC {a} missing")
        for entry in d.get("scripts", {}).get("animate", []):
            key = entry if isinstance(entry, str) else next(iter(entry), None)
            if key and key not in anim_map:
                err(f"{name}: animate key {key} not mapped")
        for r in d.get("render_controllers", []):
            if r not in rcs:
                err(f"{name}: render controller {r} missing")
    # lang keys
    bp_ns = {i.split(":")[0] for i in bp_ids}
    for lang in ("en_US", "ru_RU"):
        p = os.path.join(RP, "texts", f"{lang}.lang")
        if os.path.exists(p):
            keys = {l.split("=")[0] for l in open(p, encoding="utf-8") if "=" in l}
            for i in bp_ids:
                if f"entity.{i}.name" not in keys and f"entity.{i.split(':')[1]}.name" not in keys:
                    warn(f"{lang}.lang: no name for {i}")


def main():
    if not SCHEMA_ROOT:
        warn("нет _ref/bedrock-samples-* — только кросс-проверки")
    n_json = check_json_parse()
    n_fn = check_functions()
    check_schemas()
    check_cross()
    print(f"JSON files: {n_json} | mcfunction: {n_fn}")
    for w in warns:
        print("WARN:", w)
    if errors:
        print(f"\nFAIL — {len(errors)} ошибок:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print("\nOK — все проверки пройдены")


if __name__ == "__main__":
    main()
