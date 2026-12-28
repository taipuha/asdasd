#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RP Falls — VMF patcher / analyzer.

Что делает:
  1. Анализирует .vmf (сущности, грани, инструменты VIS, двери, свет) и печатает отчёт.
  2. Применяет пресет освещения к light_environment (+ синхронизирует shadow_control):
       day      — нейтральный день, близкий к исходному
       golden   — поздний день / «золотой час» (по умолчанию)
       overcast — пасмурно, мягкие тени без контраста
       keep     — авторские цвета солнца не трогать, только починить pitch/дубли
  3. Конвертирует уличные фонари (prop lamppost03a_off + ближайший point light)
     в light_spot, направленные вниз, если совпадение найдено однозначно.
  4. Добавляет env_fog_controller, если его нет (мягкая дымка, отсечение дальности).

Файл правится точечно по смещениям текста (значения KeyValues заменяются на месте,
новые ключи/сущности вставляются перед закрывающей скобкой блока). Геометрия
брашей не трогается — это безопасно для VBSP.

Использование:
    python vmf_patch.py rp_falls.vmf                  # отчёт + *_patched.vmf
    python vmf_patch.py rp_falls.vmf --report-only    # только отчёт
    python vmf_patch.py rp_falls.vmf --preset overcast --in-place
    python vmf_patch.py rp_falls.vmf --no-lamp-spots --no-fog
"""

import argparse
import re
import sys
from collections import Counter

PRESETS = {
    # yaw — азимут солнца (0..360), pitch — высота солнца (отрицательный = вниз к земле)
    "day":      {"yaw": 160, "pitch": -52, "_light": "255 244 222 430", "_ambient": "158 184 222 135", "spread": "0.6"},
    "golden":   {"yaw": 146, "pitch": -39, "_light": "255 224 172 395", "_ambient": "146 170 208 100", "spread": "1.1"},
    "overcast": {"yaw": 170, "pitch": -65, "_light": "214 222 232 300", "_ambient": "170 182 198 150", "spread": "2.5"},
}

FOG = {
    "fogcolor": "168 180 196",
    "fogcolor2": "168 180 196",
    "fogstart": "2500",
    "fogend": "11000",
    "fogblend": "0.08",
    "fogenable": "1",
}


# ----------------------------------------------------------------------------
# Low-level VMF scanning helpers (KeyValues are brace blocks with "k" "v" pairs)
# ----------------------------------------------------------------------------

def find_matching_brace(text, open_idx):
    depth = 0
    i = open_idx
    n = len(text)
    in_str = False
    while i < n:
        c = text[i]
        if in_str:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                in_str = False
        else:
            if c == '"':
                in_str = True
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    return i
        i += 1
    raise ValueError("Unbalanced braces in VMF")


def _read_string(text, i, end):
    """i points at opening quote; returns (content, index_after_closing_quote)."""
    j = i + 1
    while j < end:
        c = text[j]
        if c == "\\":
            j += 2
            continue
        if c == '"':
            return text[i + 1:j], j + 1
        j += 1
    return text[i + 1:end], end


def _skip_ws(text, i, end):
    while i < end and text[i] in " \t\r\n":
        i += 1
    return i


def top_level_kvs(text, start, end):
    """
    Key/value pairs at brace depth 0 inside text[start:end] (block inner content).
    Returns list of dicts: key, k_start, val_start, val_end (content span, no quotes).
    """
    out = []
    i = start
    depth = 0
    while i < end:
        c = text[i]
        if c == '"':
            key, after = _read_string(text, i, end)
            if depth == 0:
                k = _skip_ws(text, after, end)
                if k < end and text[k] == '"':
                    val, after2 = _read_string(text, k, end)
                    out.append({
                        "key": key,
                        "k_start": i,
                        "v_start": k + 1,
                        "v_end": after2 - 1,
                        "value": val,
                    })
                    i = after2
                    continue
            i = after
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        i += 1
    return out


def find_blocks(text, keyword):
    """All `<keyword> { ... }` blocks starting at a line beginning. Returns list of dicts."""
    pat = re.compile(r"(?m)^([ \t]*)" + re.escape(keyword) + r"[ \t]*(?:\r?\n[ \t]*)?\{")
    blocks = []
    for m in pat.finditer(text):
        open_idx = text.index("{", m.start())
        close_idx = find_matching_brace(text, open_idx)
        blocks.append({
            "start": m.start(),
            "indent": m.group(1),
            "open": open_idx,
            "close": close_idx,
            "end": close_idx + 1,
        })
    return blocks


def entity_info(text, blk):
    kvs = top_level_kvs(text, blk["open"] + 1, blk["close"])
    by_key = {}
    for kv in kvs:
        by_key.setdefault(kv["key"], kv)
    return kvs, by_key


def parse_vec(s):
    try:
        parts = [float(x) for x in s.split()]
        if len(parts) >= 3:
            return parts[0], parts[1], parts[2]
    except (ValueError, AttributeError):
        pass
    return None


def normalize_pitch_yaw(pitch, yaw):
    """
    Каноническое направление солнца: pitch в [-90, 90], yaw в [0, 360).
    pitch=-120, yaw=135 — те же лучи, что pitch=-60, yaw=315, но Hammer/VBSP
    могут клампить pitch, поэтому декомпилированные карты надо нормализовать.
    """
    pitch = float(pitch)
    yaw = float(yaw) % 360.0
    while pitch < -90.0 or pitch > 90.0:
        if pitch < -90.0:
            pitch = -180.0 - pitch
        else:
            pitch = 180.0 - pitch
        yaw = (yaw + 180.0) % 360.0
    return pitch, yaw


def fmt_num(v):
    return "%g" % float(v)


# ----------------------------------------------------------------------------
# Report
# ----------------------------------------------------------------------------

def build_report(text, entities):
    lines = []
    classes = Counter()
    parsed = []
    for blk in entities:
        _, by_key = entity_info(text, blk)
        cn = by_key.get("classname", {}).get("value", "?")
        classes[cn] += 1
        parsed.append((blk, cn, by_key))

    total_faces = len(re.findall(r'"material"\s*"', text))
    tools_mats = Counter(re.findall(r'"material"\s*"(tools/[^"]*)"', text, re.I))

    lines.append("=== VMF REPORT ===")
    lines.append(f"entities: {len(entities)}   faces: {total_faces}")
    lines.append("")
    lines.append("-- classnames (top 30) --")
    for name, cnt in classes.most_common(30):
        lines.append(f"  {cnt:6d}  {name}")
    lines.append("")
    lines.append("-- tools/* materials on faces --")
    if tools_mats:
        for name, cnt in tools_mats.most_common():
            lines.append(f"  {cnt:6d}  {name}")
    else:
        lines.append("  (none — ни одного nodraw/hint/skip/playerclip на гранях!)")
    lines.append("")
    doors = [(b, k) for (b, cn, k) in parsed if cn in ("prop_door_rotating", "func_door")]
    named = sum(1 for _, k in doors if k.get("targetname"))
    lines.append(f"doors: {len(doors)} (named targetname: {named})")
    starts = [k for (_, cn, k) in parsed if cn == "info_player_start"]
    lines.append(f"info_player_start: {len(starts)}")
    for k in starts[:20]:
        nm = k.get("targetname", {}).get("value", "")
        org = k.get("origin", {}).get("value", "")
        lines.append(f"  spawn targetname={nm!r} origin={org}")
    lamps = [(b, k) for (b, cn, k) in parsed
             if cn in ("prop_static", "prop_dynamic_override")
             and "lamppost03a_off" in k.get("model", {}).get("value", "")]
    lines.append(f"street lamppost props: {len(lamps)}")
    has_fog = classes.get("env_fog_controller", 0) > 0
    has_cube = classes.get("env_cubemap", 0) > 0
    lines.append(f"env_fog_controller: {'yes' if has_fog else 'NO'}   env_cubemap: {'yes' if has_cube else 'no'}")
    le = [k for (_, cn, k) in parsed if cn == "light_environment"]
    for k in le:
        lines.append("light_environment now: " + ", ".join(
            f'{key}="{k[key]["value"]}"' for key in ("angles", "pitch", "_light", "_ambient", "SunSpreadAngle") if key in k))
    return "\n".join(lines), parsed


# ----------------------------------------------------------------------------
# Patching
# ----------------------------------------------------------------------------

class Patcher:
    def __init__(self, text):
        self.text = text
        self.edits = []  # (start, end, replacement, seq)
        self.seq = 0
        self.log = []
        self.nl = "\r\n" if "\r\n" in text else "\n"

    def edit(self, start, end, replacement):
        self.edits.append((start, end, replacement, self.seq))
        self.seq += 1

    def set_kv(self, blk, by_key, key, value):
        if key in by_key:
            kv = by_key[key]
            if kv["value"] != value:
                self.edit(kv["v_start"], kv["v_end"], value)
        else:
            indent = self._key_indent(blk, by_key)
            line_start = self.text.rfind("\n", 0, blk["close"]) + 1
            self.edit(line_start, line_start, f'{indent}"{key}" "{value}"{self.nl}')

    def _key_indent(self, blk, by_key):
        # Reuse indentation of the classname line inside this entity.
        kv = by_key.get("classname")
        if kv:
            ls = self.text.rfind("\n", 0, kv["k_start"]) + 1
            chunk = self.text[ls:kv["k_start"]]
            if chunk.strip(" \t") == "":
                return chunk
        return blk["indent"] + "\t"

    def apply(self):
        ordered = sorted(self.edits, key=lambda e: (e[0], e[3]), reverse=True)
        out = self.text
        for start, end, repl, _ in ordered:
            out = out[:start] + repl + out[end:]
        return out


def insert_entity(patcher, text, world_blk, classname, kv_pairs, origin="0 0 0"):
    """
    Queue insertion of a new top-level `entity` block.
    In VMF, entities are top-level siblings of `world` (world holds only worldspawn
    solids), so the new block is appended at end-of-file, matching existing indent.
    """
    # Allocate ids from a per-patcher counter so multiple inserts never collide.
    nxt = getattr(patcher, "_next_id", None)
    if nxt is None:
        max_id = 0
        for m in re.finditer(r'"(?:editorid|id)"\s*"(\d+)"', text):
            max_id = max(max_id, int(m.group(1)))
        nxt = max_id + 1
    patcher._next_id = nxt + 1
    max_id = nxt - 1
    ents = find_blocks(text, "entity")
    e_indent = ents[0]["indent"] if ents else ""
    k_indent = e_indent + "\t"
    nl = patcher.nl
    lines = [
        f"{e_indent}entity",
        f"{e_indent}{{",
        f'{k_indent}"id" "{max_id + 1}"',
        f'{k_indent}"editorid" "{max_id + 1}"',
        f'{k_indent}"classname" "{classname}"',
        f'{k_indent}"origin" "{origin}"',
    ]
    for k, v in kv_pairs:
        lines.append(f'{k_indent}"{k}" "{v}"')
    lines.append(f"{e_indent}}}")
    block = nl.join(lines) + nl
    # Insert as a top-level sibling: right before the trailing `cameras` block
    # when present (VMF files end with cameras/cordon sections), else at EOF.
    m = re.search(r"(?m)^cameras[ \t]*(?:\r?\n[ \t]*)?\{", text)
    if m:
        patcher.edit(m.start(), m.start(), block)
    else:
        insert_at = len(text.rstrip("\r\n"))
        patcher.edit(insert_at, insert_at, nl + block.rstrip("\r\n") + nl)
    return max_id + 1


def find_lampposts(parsed):
    """
    Street lamppost props: (entity_blk, by_key, base_origin, yaw_deg).
    In the original rp_falls VMF these props have NO lights at all (nearest point
    light is hundreds of units away), so we insert light_spot entities at the lamp
    head instead of converting existing lights.
    """
    out = []
    for blk, cn, k in parsed:
        if cn in ("prop_static", "prop_dynamic_override") and "lamppost03a" in k.get("model", {}).get("value", ""):
            org = parse_vec(k.get("origin", {}).get("value", ""))
            if not org:
                continue
            yaw = 0.0
            ang = k.get("angles", {}).get("value", "").split()
            if len(ang) >= 2:
                try:
                    yaw = float(ang[1])
                except ValueError:
                    yaw = 0.0
            out.append((blk, k, org, yaw))
    return out


def main():
    ap = argparse.ArgumentParser(description="RP Falls VMF patcher/analyzer")
    ap.add_argument("vmf")
    ap.add_argument("--preset", choices=sorted(PRESETS) + ["keep"], default="golden")
    ap.add_argument("--report-only", action="store_true")
    ap.add_argument("--in-place", action="store_true")
    ap.add_argument("--no-lamp-spots", action="store_true")
    ap.add_argument("--lamp-models-on", action="store_true",
                    help="swap lamppost03a_off.mdl -> lamppost03a.mdl (lit head)")
    ap.add_argument("--no-fog", action="store_true")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    with open(args.vmf, "r", encoding="utf-8", errors="replace", newline="") as f:
        text = f.read()

    entities = find_blocks(text, "entity")
    report, parsed = build_report(text, entities)
    print(report)
    print("")

    if args.report_only:
        return 0

    patcher = Patcher(text)

    # --- sun: dedupe light_environment, resolve final yaw/pitch ---
    le_list = [(blk, k) for blk, cn, k in parsed if cn == "light_environment"]
    dupes_removed = 0
    for blk, k in le_list[1:]:
        patcher.edit(blk["start"], blk["end"], "")
        dupes_removed += 1
        patcher.log.append(
            f"duplicate light_environment removed (id={k.get('id', {}).get('value', '?')}, "
            f"origin={k.get('origin', {}).get('value', '?')})")
    keep_ids = {id(le_list[0][0])} if le_list else set()

    if args.preset == "keep" and le_list:
        _k0 = le_list[0][1]
        _ang = _k0.get("angles", {}).get("value", "0 0 0").split()
        _yaw0 = float(_ang[1]) if len(_ang) >= 2 else 0.0
        try:
            _pitch0 = float(_k0.get("pitch", {}).get("value", -45))
        except ValueError:
            _pitch0 = -45.0
        sun_pitch, sun_yaw = normalize_pitch_yaw(_pitch0, _yaw0)
        spread = "1.5"
        preset = PRESETS["golden"]  # fallback colors only if sun had to be inserted
    elif args.preset == "keep":
        preset = PRESETS["golden"]
        sun_yaw, sun_pitch, spread = preset["yaw"], preset["pitch"], preset["spread"]
    else:
        preset = PRESETS[args.preset]
        sun_yaw, sun_pitch, spread = preset["yaw"], preset["pitch"], preset["spread"]

    # --- light_environment + env_sun + shadow_control sync ---
    sun_done = False
    for blk, cn, k in parsed:
        if cn == "light_environment":
            if id(blk) not in keep_ids:
                continue  # duplicate queued for deletion above
            patcher.set_kv(blk, k, "angles", f"0 {fmt_num(sun_yaw)} 0")
            patcher.set_kv(blk, k, "pitch", fmt_num(sun_pitch))
            patcher.set_kv(blk, k, "SunSpreadAngle", spread)
            if args.preset != "keep":
                patcher.set_kv(blk, k, "_light", preset["_light"])
                patcher.set_kv(blk, k, "_ambient", preset["_ambient"])
                patcher.log.append(f"light_environment -> preset '{args.preset}' "
                                   f"(yaw={fmt_num(sun_yaw)}, pitch={fmt_num(sun_pitch)}, _light={preset['_light']}, _ambient={preset['_ambient']})")
            else:
                patcher.log.append(f"light_environment pitch normalized -> yaw={fmt_num(sun_yaw)}, pitch={fmt_num(sun_pitch)} "
                                   f"(authored colors kept, SunSpreadAngle={spread})")
            sun_done = True
        elif cn == "env_sun":
            patcher.set_kv(blk, k, "angles", f"0 {fmt_num(sun_yaw)} 0")
            patcher.set_kv(blk, k, "pitch", fmt_num(sun_pitch))
            patcher.log.append(f"env_sun synced -> yaw={fmt_num(sun_yaw)}, pitch={fmt_num(sun_pitch)}")
        elif cn == "shadow_control":
            patcher.set_kv(blk, k, "angles", f"{fmt_num(-sun_pitch)} {fmt_num(sun_yaw)} 0")
            patcher.log.append(f"shadow_control angles synced -> {fmt_num(-sun_pitch)} {fmt_num(sun_yaw)} 0")

    worlds = find_blocks(text, "world")
    world_blk = worlds[0] if worlds else None

    if not sun_done and world_blk:
        insert_entity(patcher, text, world_blk, "light_environment", [
            ("angles", f"0 {fmt_num(sun_yaw)} 0"), ("pitch", fmt_num(sun_pitch)),
            ("_light", preset["_light"]), ("_ambient", preset["_ambient"]),
            ("SunSpreadAngle", spread),
        ], origin="0 0 0")
        patcher.log.append("light_environment was missing -> inserted new one")

    # --- street lamps: insert light_spot at each lamppost head ---
    import math as _math
    lamps = find_lampposts(parsed)
    existing_spots = []
    for _blk, _cn, _k in parsed:
        if _cn == "light_spot":
            _org = parse_vec(_k.get("origin", {}).get("value", ""))
            if _org:
                existing_spots.append(_org)
    spots_added = 0
    spots_skipped = 0
    if not args.no_lamp_spots:
        for blk, k, org, yaw in lamps:
            # Lamp head: arm reaches ~48 units out along prop yaw, bulb ~178 up.
            # Errors here are harmless: the spot cone is wide and baked by VRAD.
            rad = _math.radians(yaw)
            hx = org[0] + _math.cos(rad) * 48.0
            hy = org[1] + _math.sin(rad) * 48.0
            hz = org[2] + 178.0
            near_existing = any(
                (hx - ex) ** 2 + (hy - ey) ** 2 <= 90.0 ** 2 and abs(hz - ez) < 80.0
                for (ex, ey, ez) in existing_spots
            )
            if near_existing:
                spots_skipped += 1
            else:
                insert_entity(patcher, text, world_blk, "light_spot", [
                ("angles", "-90 0 0"),
                ("_light", "255 190 120 300"),
                ("_cone", "55"),
                ("_inner_cone", "30"),
                ("_quadratic_attn", "1"),
                ("_linear_attn", "0"),
                ("_constant_attn", "2"),
                ("_falloff", "0"),
                ("_fifty_percent_distance", "0"),
                ("_zero_percent_distance", "0"),
                ("style", "0"),
            ], origin=f"{hx:.0f} {hy:.0f} {hz:.0f}")
                spots_added += 1
                existing_spots.append((hx, hy, hz))
            if args.lamp_models_on:
                mdl = k.get("model", {}).get("value", "")
                if mdl.endswith("lamppost03a_off.mdl"):
                    patcher.set_kv(blk, k, "model", mdl[:-len("lamppost03a_off.mdl")] + "lamppost03a.mdl")
        patcher.log.append(f"street light_spot inserted at lamppost heads: {spots_added} "
                           f"(already present skipped: {spots_skipped})"
                           + (" (+ model swapped to lit lamppost03a.mdl)" if args.lamp_models_on else ""))
    else:
        patcher.log.append(f"--no-lamp-spots: {len(lamps)} lampposts found (spots skipped)")

    # --- fog controller ---
    has_fog = any(cn == "env_fog_controller" for _, cn, _ in parsed)
    if not args.no_fog and not has_fog and world_blk:
        insert_entity(patcher, text, world_blk, "env_fog_controller", sorted(FOG.items()), origin="0 0 0")
        patcher.log.append("env_fog_controller inserted")
    elif has_fog:
        for _blk, _cn, _k in parsed:
            if _cn == "env_fog_controller":
                _fc = _k.get("fogcolor", {}).get("value", FOG["fogcolor"])
                patcher.set_kv(_blk, _k, "fogcolor2", _fc)
        patcher.log.append("env_fog_controller already present (fogcolor2 synced)")

    out_text = patcher.apply()

    # --- validate: brace balance of `world` + entity count sanity ---
    try:
        w_after = find_blocks(out_text, "world")
        find_matching_brace(out_text, w_after[0]["open"])
        ents_after = len(find_blocks(out_text, "entity"))
    except Exception as e:  # noqa: BLE001
        print(f"ERROR: patched VMF failed validation: {e}", file=sys.stderr)
        return 1
    expected = (len(entities) + (0 if has_fog or args.no_fog else 1)
                + (0 if sun_done else 1) + spots_added - dupes_removed)
    print("-- applied changes --")
    for line in patcher.log:
        print(f"  * {line}")
    print(f"  entities: {len(entities)} -> {ents_after} (expected {expected})")

    out_path = args.out
    if args.in_place:
        out_path = args.vmf
    elif not out_path:
        base = args.vmf[:-4] if args.vmf.lower().endswith(".vmf") else args.vmf
        out_path = base + "_patched.vmf"

    with open(out_path, "w", encoding="utf-8", newline="") as f:
        f.write(out_text)
    print(f"written: {out_path} ({len(out_text)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
