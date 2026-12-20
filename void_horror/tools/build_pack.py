#!/usr/bin/env python3
"""Build all JSON + mcfunction files for VOID HORROR addon (Bedrock 26.70)."""
import os, json, uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BP = os.path.join(ROOT, "VoidHorror_BP")
RP = os.path.join(ROOT, "VoidHorror_RP")

def w(path, content):
    p = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(content)
    print("wrote", path)

def wj(path, obj):
    w(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")

# ============================================================ MANIFESTS
# СТАБИЛЬНЫЕ UUID паков — НЕ менять (каждая смена = «новый» пак, повторный импорт ломает миры)
bp_header = "20308242-eef2-42bf-a53e-6f97384dec8b"
bp_module = "a3c37d2a-e6f6-43e1-b55a-e06968610181"
rp_header = "9ba1f5b1-bfb9-4660-ba8f-8b0ba0e7280f"
rp_module = "862d0e90-720b-44c4-bb28-70e2921fb18a"

wj("VoidHorror_BP/manifest.json", {
    "format_version": 2,
    "header": {
        "description": "ПУСТОТА — самый страшный хоррор-мод для Minecraft Bedrock 26.70. Шёпот, скримеры, туман, фигуры в темноте.",
        "name": "ПУСТОТА [Behavior]",
        "uuid": bp_header,
        "version": [1, 0, 0],
        "min_engine_version": [1, 26, 70]
    },
    "modules": [
        {"description": "ПУСТОТА behavior", "type": "data", "uuid": bp_module, "version": [1, 0, 0]}
    ],
    "dependencies": [
        {"uuid": rp_header, "version": [1, 0, 0]}
    ]
})

wj("VoidHorror_RP/manifest.json", {
    "format_version": 2,
    "header": {
        "description": "ПУСТОТА — ресурсы хоррор-мода: модели, скримеры, туман, звуки, частицы.",
        "name": "ПУСТОТА [Resource]",
        "uuid": rp_header,
        "version": [1, 0, 0],
        "min_engine_version": [1, 26, 70]
    },
    "modules": [
        {"description": "ПУСТОТА resources", "type": "resources", "uuid": rp_module, "version": [1, 0, 0]}
    ]
})

# ============================================================ FUNCTIONS
def fn(name, lines):
    body = "\n".join(lines) + "\n"
    w(os.path.join("VoidHorror_BP/functions", name), body)

fn("tick.json", [json.dumps({"values": ["vh/engine"]})])

fn("vh/engine.mcfunction", [
    "execute unless score #vh_load vh_aux matches 1 run function vh/init",
    "execute as @a unless score @s vh_state matches 0.. run function vh/init_player",
    "execute as @a at @s run function vh/player_tick",
    "scoreboard players add #vh_tick vh_aux 1",
    "execute if score #vh_tick vh_aux matches 20.. run function vh/tick_second",
])

fn("vh/tick_second.mcfunction", [
    "scoreboard players set #vh_tick vh_aux 0",
    "execute as @a at @s run function vh/player_second",
])

fn("vh/init.mcfunction", [
    "scoreboard objectives add vh_state dummy",
    "scoreboard objectives add vh_state_t dummy",
    "scoreboard objectives add vh_timer dummy",
    "scoreboard objectives add vh_pick dummy",
    "scoreboard objectives add vh_last dummy",
    "scoreboard objectives add vh_fear dummy",
    "scoreboard objectives add vh_aux dummy",
    "scoreboard objectives add vh_f2 dummy",
    "scoreboard objectives add vh_fog dummy",
    "scoreboard players set #vh_load vh_aux 1",
    "scoreboard players set #vh_tick vh_aux 0",
    "scoreboard players set #five vh_f2 5",
])

fn("vh/init_player.mcfunction", [
    "scoreboard players set @s vh_state 0",
    "scoreboard players set @s vh_state_t 0",
    "scoreboard players set @s vh_last 0",
    "scoreboard players set @s vh_fear 0",
    "scoreboard players set @s vh_pick 0",
    "scoreboard players set @s vh_fog 0",
    "scoreboard players random @s vh_timer 600 1400",
])

fn("vh/player_tick.mcfunction", [
    "execute if score @s vh_state matches 1.. run scoreboard players remove @s vh_state_t 1",
    "execute if score @s vh_state matches 1.. if score @s vh_state_t matches ..0 run function vh/state_end",
    "execute if score @s vh_state matches 3 if entity @e[type=voidhorror:watcher,r=6,c=1] run function vh/watcher_caught",
    "execute if score @s vh_state matches 9 if entity @e[type=voidhorror:watcher,r=6,c=1] run function vh/behind_caught",
    "execute if score @s vh_state matches 11 if entity @e[type=voidhorror:stalker,r=5,c=1] run function vh/stalk_caught",
    "execute if score @s vh_state matches 12 if entity @e[type=voidhorror:hollow,r=5,c=1] run function vh/phase_caught",
    "execute if score @s vh_state matches 13 if entity @e[type=voidhorror:watcher,r=7,c=1] run function vh/crowd_caught",
    "execute if score @s vh_state matches 0 if score @s vh_fog matches 1 run function vh/fog_pop",
])

fn("vh/player_second.mcfunction", [
    "execute if score @s vh_state matches 0 run scoreboard players remove @s vh_timer 1",
    "execute if score @s vh_state matches 0 if score @s vh_timer matches ..0 run function vh/pick",
    "execute if score @s vh_state matches 0 if score @s vh_timer matches 200.. run function vh/ambient_roll",
    "execute if score @s vh_state matches 4 run function vh/static_flicker",
    "execute if score @s vh_state matches 11 run function vh/stalk_watch",
    "execute if score @s vh_state matches 12 if entity @e[type=voidhorror:hollow,r=30,c=1] unless entity @e[type=voidhorror:hollow,r=6,c=1] run function vh/phase_hop",
    "execute if score @s vh_state matches 14 run function vh/blackout_heart",
])

fn("vh/pick.mcfunction", [
    "scoreboard players random @s vh_pick 1 15",
    "execute if score @s vh_fear matches ..14 if score @s vh_pick matches 7..15 run scoreboard players random @s vh_pick 1 6",
    "execute if score @s vh_fear matches 15..34 if score @s vh_pick matches 11..15 run scoreboard players random @s vh_pick 1 10",
    "execute if score @s vh_fear matches 35..54 if score @s vh_pick matches 14..15 run scoreboard players random @s vh_pick 1 13",
    "execute if score @s vh_pick = @s vh_last run scoreboard players add @s vh_pick 1",
    "execute if score @s vh_fear matches ..14 if score @s vh_pick matches 7.. run scoreboard players set @s vh_pick 1",
    "execute if score @s vh_fear matches 15..34 if score @s vh_pick matches 11.. run scoreboard players set @s vh_pick 1",
    "execute if score @s vh_fear matches 35..54 if score @s vh_pick matches 14.. run scoreboard players set @s vh_pick 1",
    "execute if score @s vh_fear matches 55.. if score @s vh_pick matches 16.. run scoreboard players set @s vh_pick 1",
    "scoreboard players operation @s vh_last = @s vh_pick",
    "function vh/dispatch",
])

fn("vh/dispatch.mcfunction", [
    f"execute if score @s vh_pick matches {i} run function vh/events/e{i}" for i in range(1, 16)
])

fn("vh/state_end.mcfunction", [
    f"execute if score @s vh_state matches {i} run function vh/ends/e{i}" for i in range(1, 16)
])

fn("vh/fear_up.mcfunction", [
    "scoreboard players add @s vh_fear 10",
    "execute if score @s vh_fear matches 101.. run scoreboard players set @s vh_fear 100",
])

fn("vh/reset_timer.mcfunction", [
    "scoreboard players random @s vh_timer 600 1400",
    "scoreboard players operation @s vh_f2 = @s vh_fear",
    "scoreboard players operation @s vh_f2 *= #five vh_f2",
    "scoreboard players operation @s vh_timer -= @s vh_f2",
    "execute if score @s vh_timer matches ..199 run scoreboard players set @s vh_timer 300",
])

fn("vh/fog_push_abyss.mcfunction", [
    "fog @s push voidhorror:abyss vh_fog",
    "scoreboard players set @s vh_fog 1",
])
fn("vh/fog_push_black.mcfunction", [
    "fog @s push voidhorror:black vh_fog",
    "scoreboard players set @s vh_fog 1",
])
fn("vh/fog_push_blood.mcfunction", [
    "fog @s push voidhorror:blood vh_fog",
    "scoreboard players set @s vh_fog 1",
])
fn("vh/fog_pop.mcfunction", [
    "fog @s pop vh_fog",
    "scoreboard players set @s vh_fog 0",
])

fn("vh/start_face.mcfunction", [
    "kill @e[type=voidhorror:face,r=4]",
    "execute positioned ~ ~1.4 ~ run summon voidhorror:face ~ ~ ~",
    "execute positioned ~ ~1.4 ~ run tp @e[type=voidhorror:face,r=3,c=1] ^0 ^0 ^1.1",
    "playsound voidhorror.scream1 @s ~ ~ ~ 1 1",
    "camerashake add @s 2.0 0.7 rotational",
    "particle voidhorror:blood_mist ~ ~ ~",
    "scoreboard players random @s vh_aux 1 4",
    "execute if score @s vh_aux matches1 run title @s title §4§lОН ЗДЕСЬ",
    "execute if score @s vh_aux matches2 run title @s title §4§lНЕ СМОТРИ",
    "execute if score @s vh_aux matches3 run title @s title §c§lЯ ТЕБЯ ВИЖУ",
    "execute if score @s vh_aux matches4 run title @s title §4§lБЕГИ",
    "scoreboard players set @s vh_state 7",
    "scoreboard players set @s vh_state_t 16",
])

fn("vh/ambient_roll.mcfunction", [
    "scoreboard players random @s vh_aux 1 100",
    "execute if score @s vh_aux matches 1..6 run function vh/ambient_do",
])

fn("vh/ambient_do.mcfunction", [
    "scoreboard players random @s vh_aux 1 7",
    "execute if score @s vh_aux matches1 run playsound voidhorror.creak @s ~ ~ ~ 0.7 1",
    "execute if score @s vh_aux matches2 run playsound voidhorror.drone @s ~ ~ ~ 0.25 1.3",
    "execute if score @s vh_aux matches3 run playsound voidhorror.whisper2 @s ^4 ^0 ^5 0.55 1",
    "execute if score @s vh_aux matches4 run playsound voidhorror.footstep @s ^0 ^0 ^-3 0.8 1",
    'execute if score @s vh_aux matches5 run titleraw @s subtitle {"rawtext":[{"text":"§8кажется, вы не один..."}]}',
    "execute if score @s vh_aux matches6 run particle voidhorror:wisp ^5 ^1 ^5",
    "execute if score @s vh_aux matches7 run playsound voidhorror.heartbeat @s ~ ~ ~ 0.45 1",
])

fn("vh/static_flicker.mcfunction", [
    "effect @s blindness 1 0 true",
    "scoreboard players random @s vh_aux 1 3",
    "execute if score @s vh_aux matches1 run playsound voidhorror.static @s ~ ~ ~ 0.4 1.1",
    "execute if score @s vh_aux matches2 run playsound voidhorror.static @s ~ ~ ~ 0.4 0.85",
])

fn("vh/stalk_watch.mcfunction", [
    "execute unless entity @e[type=voidhorror:stalker,r=50,c=1] run function vh/ends/e11",
])

fn("vh/stalk_caught.mcfunction", [
    "kill @e[type=voidhorror:stalker,r=8]",
    "particle voidhorror:blood_mist ~ ~ ~",
    "function vh/start_face",
])

fn("vh/phase_hop.mcfunction", [
    "playsound voidhorror.appear @s ~ ~ ~ 0.75 1.1",
    "particle voidhorror:wisp ~ ~ ~",
    "scoreboard players random @s vh_aux 1 6",
    "execute if score @s vh_aux matches1 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=30,c=1] ^0 ^1.5 ^6.5",
    "execute if score @s vh_aux matches2 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=30,c=1] ^5 ^1.5 ^4.5",
    "execute if score @s vh_aux matches3 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=30,c=1] ^-5 ^1.5 ^4.5",
    "execute if score @s vh_aux matches4 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=30,c=1] ^6 ^1.5 ^-1",
    "execute if score @s vh_aux matches5 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=30,c=1] ^-6 ^1.5 ^-1",
    "execute if score @s vh_aux matches6 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=30,c=1] ^0 ^1.5 ^-6.5",
])

fn("vh/phase_caught.mcfunction", [
    "kill @e[type=voidhorror:hollow,r=8]",
    "particle voidhorror:blood_mist ~ ~ ~",
    "function vh/start_face",
])

fn("vh/watcher_caught.mcfunction", [
    "kill @e[type=voidhorror:watcher,r=8]",
    "playsound voidhorror.scream2 @s ~ ~ ~ 1 1.1",
    "camerashake add @s 1.8 0.6 rotational",
    "effect @s darkness 4 0 true",
    'titleraw @s subtitle {"rawtext":[{"text":"§4ОН ДВИГАЛСЯ"}]}',
])

fn("vh/behind_caught.mcfunction", [
    "kill @e[type=voidhorror:watcher,r=8]",
    "particle voidhorror:blood_mist ~ ~ ~",
    "function vh/start_face",
])

fn("vh/crowd_caught.mcfunction", [
    "kill @e[type=voidhorror:watcher,r=40]",
    "playsound voidhorror.scream2 @s ~ ~ ~ 1 1",
    "camerashake add @s 1.6 0.5 rotational",
    "particle voidhorror:blood_mist ~ ~ ~",
    "function vh/start_face",
])

fn("vh/blackout_heart.mcfunction", [
    "playsound voidhorror.heartbeat @s ~ ~ ~ 0.9 1",
    "scoreboard players random @s vh_aux 1 2",
    "execute if score @s vh_aux matches2 run playsound voidhorror.heartbeat @s ~ ~ ~ 0.7 1.15",
])

# ------------------------------------------------------------- events
def ev(i, lines):
    fn(f"vh/events/e{i}.mcfunction", lines)

def end(i, lines):
    fn(f"vh/ends/e{i}.mcfunction", lines)

ev(1, [
    "scoreboard players set @s vh_state 1",
    "scoreboard players set @s vh_state_t 90",
    "scoreboard players random @s vh_aux 1 3",
    "execute if score @s vh_aux matches1 run playsound voidhorror.whisper1 @s ~ ~ ~ 0.9 1",
    "execute if score @s vh_aux matches2 run playsound voidhorror.whisper2 @s ~ ~ ~ 0.9 1",
    "execute if score @s vh_aux matches3 run playsound voidhorror.whisper3 @s ~ ~ ~ 0.9 1",
    'titleraw @s subtitle {"rawtext":[{"text":"§8шёпот... откуда шёпот?"}]}',
])
ev(2, [
    "scoreboard players set @s vh_state 2",
    "scoreboard players set @s vh_state_t 80",
    "playsound voidhorror.breath @s ~ ~ ~ 0.9 1",
    'titleraw @s subtitle {"rawtext":[{"text":"§7кто-то дышит рядом..."}]}',
])
ev(3, [
    "scoreboard players set @s vh_state 3",
    "scoreboard players set @s vh_state_t 200",
    "summon voidhorror:watcher ~ ~ ~",
    "scoreboard players random @s vh_aux 1 6",
    "execute if score @s vh_aux matches1 run tp @e[type=voidhorror:watcher,r=6,c=1] ^0 ^0 ^16",
    "execute if score @s vh_aux matches2 run tp @e[type=voidhorror:watcher,r=6,c=1] ^11 ^0 ^11",
    "execute if score @s vh_aux matches3 run tp @e[type=voidhorror:watcher,r=6,c=1] ^-11 ^0 ^11",
    "execute if score @s vh_aux matches4 run tp @e[type=voidhorror:watcher,r=6,c=1] ^15 ^0 ^0",
    "execute if score @s vh_aux matches5 run tp @e[type=voidhorror:watcher,r=6,c=1] ^-15 ^0 ^0",
    "execute if score @s vh_aux matches6 run tp @e[type=voidhorror:watcher,r=6,c=1] ^0 ^0 ^-14",
    "playsound voidhorror.appear @s ~ ~ ~ 0.8 0.8",
    'titleraw @s subtitle {"rawtext":[{"text":"§8он смотрит на тебя..."}]}',
])
ev(4, [
    "scoreboard players set @s vh_state 4",
    "scoreboard players set @s vh_state_t 70",
    "playsound voidhorror.static @s ~ ~ ~ 0.9 1",
    "title @s title §7§kПОМЕХИ",
    "effect @s blindness 1 1 true",
    "effect @s darkness 8 0 true",
    "camerashake add @s 0.8 0.4 positional",
    "particle voidhorror:ash ~ ~ ~",
])
ev(5, [
    "scoreboard players set @s vh_state 5",
    "scoreboard players set @s vh_state_t 40",
    "scoreboard players random @s vh_aux 1 6",
    "execute if score @s vh_aux matches1 run playsound voidhorror.roar @s ^0 ^0 ^18 1 1",
    "execute if score @s vh_aux matches2 run playsound voidhorror.roar @s ^14 ^0 ^12 1 1.1",
    "execute if score @s vh_aux matches3 run playsound voidhorror.roar @s ^-14 ^0 ^12 0.95 0.9",
    "execute if score @s vh_aux matches4 run playsound voidhorror.roar @s ^18 ^0 ^-6 1 1.05",
    "execute if score @s vh_aux matches5 run playsound voidhorror.roar @s ^-18 ^0 ^-6 0.95 0.95",
    "execute if score @s vh_aux matches6 run playsound voidhorror.roar @s ^0 ^0 ^-17 1 1.15",
    "camerashake add @s 1.2 0.5 rotational",
    'titleraw @s subtitle {"rawtext":[{"text":"§4что-то ревёт вдали..."}]}',
])
ev(6, [
    "scoreboard players set @s vh_state 6",
    "scoreboard players set @s vh_state_t 90",
    "scoreboard players random @s vh_aux 1 6",
    "execute if score @s vh_aux matches1 run playsound voidhorror.laugh1 @s ^12 ^0 ^10 0.9 1",
    "execute if score @s vh_aux matches2 run playsound voidhorror.laugh1 @s ^-12 ^0 ^10 0.9 1.1",
    "execute if score @s vh_aux matches3 run playsound voidhorror.laugh1 @s ^0 ^0 ^-14 0.85 0.9",
    "execute if score @s vh_aux matches4 run playsound voidhorror.laugh1 @s ^16 ^0 ^-4 0.9 1.05",
    "execute if score @s vh_aux matches5 run playsound voidhorror.laugh1 @s ^-16 ^0 ^-4 0.9 0.95",
    "execute if score @s vh_aux matches6 run playsound voidhorror.laugh1 @s ^0 ^0 ^15 0.85 1.15",
    "camerashake add @s 0.7 0.4 rotational",
    'titleraw @s subtitle {"rawtext":[{"text":"§4ты смешной..."}]}',
])
ev(7, [
    "function vh/start_face",
])
ev(8, [
    "scoreboard players set @s vh_state 8",
    "scoreboard players set @s vh_state_t 260",
    "summon voidhorror:crawler ~ ~ ~",
    "summon voidhorror:crawler ~ ~ ~",
    "summon voidhorror:crawler ~ ~ ~",
    "scoreboard players random @s vh_aux 1 6",
    "execute if score @s vh_aux matches1 run tp @e[type=voidhorror:crawler,r=8] ^0 ^0 ^11",
    "execute if score @s vh_aux matches2 run tp @e[type=voidhorror:crawler,r=8] ^10 ^0 ^9",
    "execute if score @s vh_aux matches3 run tp @e[type=voidhorror:crawler,r=8] ^-10 ^0 ^9",
    "execute if score @s vh_aux matches4 run tp @e[type=voidhorror:crawler,r=8] ^13 ^0 ^-2",
    "execute if score @s vh_aux matches5 run tp @e[type=voidhorror:crawler,r=8] ^-13 ^0 ^-2",
    "execute if score @s vh_aux matches6 run tp @e[type=voidhorror:crawler,r=8] ^0 ^0 ^-13",
    "playsound voidhorror.scream2 @s ~ ~ ~ 1 0.7",
    "effect @s darkness 6 0 true",
    "particle voidhorror:ash ~ ~ ~",
    'titleraw @s subtitle {"rawtext":[{"text":"§4что-то ползёт к тебе..."}]}',
])
ev(9, [
    "scoreboard players set @s vh_state 9",
    "scoreboard players set @s vh_state_t 100",
    'titleraw @s subtitle {"rawtext":[{"text":"§8позади тебя..."}]}',
    "playsound voidhorror.whisper2 @s ^0 ^0 ^-2 1 1",
    "summon voidhorror:watcher ~ ~ ~",
    "tp @e[type=voidhorror:watcher,r=6,c=1] ^0 ^0 ^-5",
    "playsound voidhorror.appear @s ~ ~ ~ 0.6 0.6",
])
ev(10, [
    "scoreboard players set @s vh_state 10",
    "scoreboard players set @s vh_state_t 110",
    "effect @s freezing 8 0 true",
    "effect @s slowness 7 0 true",
    "playsound voidhorror.cold @s ~ ~ ~ 1 1",
    "particle voidhorror:frost ~ ~ ~",
    'titleraw @s subtitle {"rawtext":[{"text":"§bслишком холодно..."}]}',
])
ev(11, [
    "scoreboard players set @s vh_state 11",
    "scoreboard players set @s vh_state_t 500",
    "function vh/fog_push_abyss",
    "summon voidhorror:stalker ~ ~ ~",
    "scoreboard players random @s vh_aux 1 6",
    "execute if score @s vh_aux matches1 run tp @e[type=voidhorror:stalker,r=6,c=1] ^0 ^0 ^17",
    "execute if score @s vh_aux matches2 run tp @e[type=voidhorror:stalker,r=6,c=1] ^12 ^0 ^12",
    "execute if score @s vh_aux matches3 run tp @e[type=voidhorror:stalker,r=6,c=1] ^-12 ^0 ^12",
    "execute if score @s vh_aux matches4 run tp @e[type=voidhorror:stalker,r=6,c=1] ^16 ^0 ^-4",
    "execute if score @s vh_aux matches5 run tp @e[type=voidhorror:stalker,r=6,c=1] ^-16 ^0 ^-4",
    "execute if score @s vh_aux matches6 run tp @e[type=voidhorror:stalker,r=6,c=1] ^0 ^0 ^-15",
    "playsound voidhorror.drone @s ~ ~ ~ 0.8 0.9",
    'titleraw @s subtitle {"rawtext":[{"text":"§8он уже здесь..."}]}',
])
ev(12, [
    "scoreboard players set @s vh_state 12",
    "scoreboard players set @s vh_state_t 300",
    "function vh/fog_push_blood",
    "summon voidhorror:hollow ~ ~ ~",
    "scoreboard players random @s vh_aux 1 6",
    "execute if score @s vh_aux matches1 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=8,c=1] ^0 ^1.5 ^10",
    "execute if score @s vh_aux matches2 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=8,c=1] ^8 ^1.5 ^6",
    "execute if score @s vh_aux matches3 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=8,c=1] ^-8 ^1.5 ^6",
    "execute if score @s vh_aux matches4 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=8,c=1] ^10 ^1.5 ^0",
    "execute if score @s vh_aux matches5 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=8,c=1] ^-10 ^1.5 ^0",
    "execute if score @s vh_aux matches6 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=8,c=1] ^0 ^1.5 ^-9",
    "playsound voidhorror.appear @s ~ ~ ~ 0.9 0.8",
    'titleraw @s subtitle {"rawtext":[{"text":"§5он приближается..."}]}',
])
ev(13, [
    "scoreboard players set @s vh_state 13",
    "scoreboard players set @s vh_state_t 240",
    "function vh/fog_push_black",
    "summon voidhorror:watcher ~ ~ ~",
    "summon voidhorror:watcher ~ ~ ~",
    "summon voidhorror:watcher ~ ~ ~",
    "tp @e[type=voidhorror:watcher,r=8,c=1] ^13 ^0 ^9",
    "tp @e[type=voidhorror:watcher,r=8,c=1] ^-12 ^0 ^7",
    "tp @e[type=voidhorror:watcher,r=8,c=1] ^0 ^0 ^-13",
    "playsound voidhorror.roar @s ~ ~ ~ 0.6 0.8",
    "playsound voidhorror.drone @s ~ ~ ~ 0.5 0.8",
    'titleraw @s subtitle {"rawtext":[{"text":"§8они здесь. все трое."}]}',
])
ev(14, [
    "scoreboard players set @s vh_state 14",
    "scoreboard players set @s vh_state_t 160",
    "function vh/fog_push_black",
    "time set midnight",
    "weather thunder 90",
    "playsound voidhorror.drone @s ~ ~ ~ 1 0.75",
    "playsound voidhorror.heartbeat @s ~ ~ ~ 1 1",
    "effect @s darkness 12 0 true",
    'titleraw @s subtitle {"rawtext":[{"text":"§0свет погас..."}]}',
])
ev(15, [
    "scoreboard players set @s vh_state 15",
    "scoreboard players set @s vh_state_t 240",
    "function vh/fog_push_blood",
    "time set midnight",
    "weather thunder 60",
    "summon voidhorror:crawler ~ ~ ~",
    "summon voidhorror:crawler ~ ~ ~",
    "summon voidhorror:stalker ~ ~ ~",
    "scoreboard players random @s vh_aux 1 6",
    "execute if score @s vh_aux matches1 run tp @e[type=voidhorror:crawler,r=8] ^0 ^0 ^10",
    "execute if score @s vh_aux matches2 run tp @e[type=voidhorror:crawler,r=8] ^9 ^0 ^8",
    "execute if score @s vh_aux matches3 run tp @e[type=voidhorror:crawler,r=8] ^-9 ^0 ^8",
    "execute if score @s vh_aux matches4 run tp @e[type=voidhorror:crawler,r=8] ^12 ^0 ^-3",
    "execute if score @s vh_aux matches5 run tp @e[type=voidhorror:crawler,r=8] ^-12 ^0 ^-3",
    "execute if score @s vh_aux matches6 run tp @e[type=voidhorror:crawler,r=8] ^0 ^0 ^-12",
    "scoreboard players random @s vh_aux 1 6",
    "execute if score @s vh_aux matches1 run tp @e[type=voidhorror:stalker,r=8,c=1] ^0 ^0 ^16",
    "execute if score @s vh_aux matches2 run tp @e[type=voidhorror:stalker,r=8,c=1] ^13 ^0 ^11",
    "execute if score @s vh_aux matches3 run tp @e[type=voidhorror:stalker,r=8,c=1] ^-13 ^0 ^11",
    "execute if score @s vh_aux matches4 run tp @e[type=voidhorror:stalker,r=8,c=1] ^15 ^0 ^-5",
    "execute if score @s vh_aux matches5 run tp @e[type=voidhorror:stalker,r=8,c=1] ^-15 ^0 ^-5",
    "execute if score @s vh_aux matches6 run tp @e[type=voidhorror:stalker,r=8,c=1] ^0 ^0 ^-14",
    "playsound voidhorror.roar @s ~ ~ ~ 1 1",
    "playsound voidhorror.scream2 @s ~ ~ ~ 0.8 0.7",
    "effect @s darkness 5 0 true",
    "title @s title §4§lТЕБЯ НАШЛИ",
    "camerashake add @s 1.5 0.5 rotational",
])

# --------------------------------------------------------------- ends
end(1, [
    "playsound voidhorror.whisper1 @s ^5 ^0 ^5 0.8 0.95",
    "playsound voidhorror.whisper3 @s ^-4 ^0 ^3 0.7 1.1",
    "effect @s darkness 3 0 true",
    "function vh/fear_up",
    "function vh/reset_timer",
    "scoreboard players set @s vh_state 0",
])
end(2, [
    "playsound voidhorror.breath @s ^0 ^0 ^-2 1 0.85",
    "playsound voidhorror.footstep @s ^2 ^0 ^-2 0.9 1",
    "effect @s darkness 3 0 true",
    'titleraw @s subtitle {"rawtext":[{"text":"§7он сейчас позади..."}]}',
    "function vh/fear_up",
    "function vh/reset_timer",
    "scoreboard players set @s vh_state 0",
])
end(3, [
    "kill @e[type=voidhorror:watcher,r=30]",
    "playsound voidhorror.vanish @s ~ ~ ~ 1 1.1",
    "camerashake add @s 1.0 0.5 rotational",
    "effect @s darkness 3 0 true",
    "function vh/fear_up",
    "function vh/reset_timer",
    "scoreboard players set @s vh_state 0",
])
end(4, [
    "playsound voidhorror.static @s ~ ~ ~ 0.6 0.7",
    'titleraw @s subtitle {"rawtext":[{"text":"§7...или это не помехи"}]}',
    "function vh/fear_up",
    "function vh/reset_timer",
    "scoreboard players set @s vh_state 0",
])
end(5, [
    "function vh/fear_up",
    "function vh/reset_timer",
    "scoreboard players set @s vh_state 0",
])
end(6, [
    "scoreboard players random @s vh_aux 1 6",
    "execute if score @s vh_aux matches1 run playsound voidhorror.laugh2 @s ^10 ^0 ^8 1 1",
    "execute if score @s vh_aux matches2 run playsound voidhorror.laugh2 @s ^-10 ^0 ^8 1 1.1",
    "execute if score @s vh_aux matches3 run playsound voidhorror.laugh2 @s ^0 ^0 ^-12 0.95 0.9",
    "execute if score @s vh_aux matches4 run playsound voidhorror.laugh2 @s ^14 ^0 ^-3 1 1.05",
    "execute if score @s vh_aux matches5 run playsound voidhorror.laugh2 @s ^-14 ^0 ^-3 1 0.95",
    "execute if score @s vh_aux matches6 run playsound voidhorror.laugh2 @s ^0 ^0 ^13 0.95 1.15",
    "title @s title §4ОНИ СМЕЮТСЯ",
    "camerashake add @s 1.0 0.5 rotational",
    "function vh/fear_up",
    "function vh/reset_timer",
    "scoreboard players set @s vh_state 0",
])
end(7, [
    "kill @e[type=voidhorror:face,r=5]",
    "playsound voidhorror.vanish @s ~ ~ ~ 0.7 1.3",
    "effect @s darkness 2 0 true",
    "execute if score @s vh_fog matches 1 run function vh/fog_pop",
    "function vh/fear_up",
    "function vh/reset_timer",
    "scoreboard players set @s vh_state 0",
])
end(8, [
    "kill @e[type=voidhorror:crawler,r=35]",
    "playsound voidhorror.vanish @s ~ ~ ~ 0.8 1.4",
    "effect @s darkness 3 0 true",
    "function vh/fear_up",
    "function vh/reset_timer",
    "scoreboard players set @s vh_state 0",
])
end(9, [
    "kill @e[type=voidhorror:watcher,r=30]",
    "playsound voidhorror.vanish @s ~ ~ ~ 0.9 1.2",
    "function vh/fear_up",
    "function vh/reset_timer",
    "scoreboard players set @s vh_state 0",
])
end(10, [
    "playsound voidhorror.cold @s ~ ~ ~ 1 0.7",
    "camerashake add @s 0.9 0.4 positional",
    "title @s title §bЛЁД ТРЕЩИТ",
    "function vh/fear_up",
    "function vh/reset_timer",
    "scoreboard players set @s vh_state 0",
])
end(11, [
    "kill @e[type=voidhorror:stalker,r=50]",
    "execute if score @s vh_fog matches 1 run function vh/fog_pop",
    "playsound voidhorror.vanish @s ~ ~ ~ 0.9 0.9",
    "effect @s darkness 3 0 true",
    "function vh/fear_up",
    "function vh/reset_timer",
    "scoreboard players set @s vh_state 0",
])
end(12, [
    "kill @e[type=voidhorror:hollow,r=50]",
    "execute if score @s vh_fog matches 1 run function vh/fog_pop",
    "playsound voidhorror.vanish @s ~ ~ ~ 0.9 1",
    "function vh/fear_up",
    "function vh/reset_timer",
    "scoreboard players set @s vh_state 0",
])
end(13, [
    "kill @e[type=voidhorror:watcher,r=40]",
    "execute if score @s vh_fog matches 1 run function vh/fog_pop",
    "playsound voidhorror.vanish @s ~ ~ ~ 0.9 1.2",
    "function vh/fear_up",
    "function vh/reset_timer",
    "scoreboard players set @s vh_state 0",
])
end(14, [
    "playsound voidhorror.roar @s ~ ~ ~ 1 0.85",
    "camerashake add @s 1.5 0.6 rotational",
    "function vh/fear_up",
    "scoreboard players add @s vh_fear 4",
    "execute if score @s vh_fear matches 101.. run scoreboard players set @s vh_fear 100",
    "function vh/start_face",
])
end(15, [
    "kill @e[type=voidhorror:crawler,r=35]",
    "kill @e[type=voidhorror:stalker,r=45]",
    "playsound voidhorror.scream1 @s ~ ~ ~ 1 0.9",
    "function vh/fear_up",
    "scoreboard players add @s vh_fear 4",
    "execute if score @s vh_fear matches 101.. run scoreboard players set @s vh_fear 100",
    "function vh/start_face",
])

# ============================================================ ENTITIES (BP)
common_walk = {
    "minecraft:behavior.float": {"priority": 0},
    "minecraft:behavior.hurt_by_target": {"priority": 0},
    "minecraft:behavior.random_look_around": {"priority": 8},
    "minecraft:despawn": {"despawn_from_distance": {}},
    "minecraft:jump": {},
    "minecraft:nameable": {},
    "minecraft:physics": {},
    "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
}

wj("VoidHorror_BP/entities/stalker.json", {
    "format_version": "1.26.0",
    "minecraft:entity": {
        "description": {
            "identifier": "voidhorror:stalker",
            "is_spawnable": False,
            "is_summonable": True
        },
        "components": dict(common_walk, **{
            "minecraft:attack": {"damage": 5},
            "minecraft:behavior.look_at_player": {
                "look_time": {"min": 2, "max": 4},
                "look_distance": 40,
                "priority": 7
            },
            "minecraft:behavior.melee_attack": {"priority": 2, "speed_multiplier": 1.2},
            "minecraft:behavior.nearest_attackable_target": {
                "priority": 1,
                "within_radius": 40,
                "entity_types": [{
                    "filters": {"any_of": [{"test": "is_family", "subject": "other", "value": "player"}]},
                    "max_dist": 40
                }]
            },
            "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 0.6, "xz_dist": 4},
            "minecraft:collision_box": {"height": 2.5, "width": 0.6},
            "minecraft:health": {"value": 40, "max": 40},
            "minecraft:movement": {"value": 0.3},
            "minecraft:navigation.walk": {},
            "minecraft:type_family": {"family": ["monster", "vh_stalker"]}
        })
    }
})

wj("VoidHorror_BP/entities/crawler.json", {
    "format_version": "1.26.0",
    "minecraft:entity": {
        "description": {
            "identifier": "voidhorror:crawler",
            "is_spawnable": False,
            "is_summonable": True
        },
        "components": dict(common_walk, **{
            "minecraft:attack": {"damage": 3},
            "minecraft:behavior.look_at_player": {
                "look_time": {"min": 1, "max": 2},
                "look_distance": 16,
                "priority": 7
            },
            "minecraft:behavior.melee_attack": {"priority": 2, "speed_multiplier": 1.4},
            "minecraft:behavior.nearest_attackable_target": {
                "priority": 1,
                "within_radius": 26,
                "entity_types": [{
                    "filters": {"any_of": [{"test": "is_family", "subject": "other", "value": "player"}]},
                    "max_dist": 26
                }]
            },
            "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 0.8, "xz_dist": 3},
            "minecraft:collision_box": {"height": 0.65, "width": 1.1},
            "minecraft:health": {"value": 20, "max": 20},
            "minecraft:movement": {"value": 0.45},
            "minecraft:navigation.walk": {},
            "minecraft:type_family": {"family": ["monster", "vh_crawler"]}
        })
    }
})

wj("VoidHorror_BP/entities/hollow.json", {
    "format_version": "1.26.0",
    "minecraft:entity": {
        "description": {
            "identifier": "voidhorror:hollow",
            "is_spawnable": False,
            "is_summonable": True
        },
        "components": {
            "minecraft:behavior.look_at_player": {
                "look_time": {"min": 3, "max": 6},
                "look_distance": 64,
                "priority": 1
            },
            "minecraft:collision_box": {"height": 1.2, "width": 1.0},
            "minecraft:despawn": {"despawn_from_distance": {}},
            "minecraft:health": {"value": 30, "max": 30},
            "minecraft:nameable": {},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:type_family": {"family": ["vh_hollow"]}
        }
    }
})

wj("VoidHorror_BP/entities/face.json", {
    "format_version": "1.26.0",
    "minecraft:entity": {
        "description": {
            "identifier": "voidhorror:face",
            "is_spawnable": False,
            "is_summonable": True
        },
        "components": {
            "minecraft:behavior.look_at_player": {
                "look_time": {"min": 1, "max": 2},
                "look_distance": 32,
                "priority": 1
            },
            "minecraft:collision_box": {"height": 1.4, "width": 1.6},
            "minecraft:despawn": {"despawn_from_distance": {}},
            "minecraft:health": {"value": 10, "max": 10},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:type_family": {"family": ["vh_face"]}
        }
    }
})

wj("VoidHorror_BP/entities/watcher.json", {
    "format_version": "1.26.0",
    "minecraft:entity": {
        "description": {
            "identifier": "voidhorror:watcher",
            "is_spawnable": False,
            "is_summonable": True
        },
        "components": {
            "minecraft:behavior.look_at_player": {
                "look_time": {"min": 4, "max": 7},
                "look_distance": 64,
                "priority": 1
            },
            "minecraft:collision_box": {"height": 2.5, "width": 0.6},
            "minecraft:despawn": {"despawn_from_distance": {}},
            "minecraft:health": {"value": 60, "max": 60},
            "minecraft:nameable": {},
            "minecraft:physics": {},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:type_family": {"family": ["vh_watcher"]}
        }
    }
})

# ============================================================ SPAWN RULES
spawn_conditions = [{
    "minecraft:spawns_on_surface": {},
    "minecraft:spawns_underground": {},
    "minecraft:brightness_filter": {"min": 0, "max": 7, "adjust_for_weather": True},
    "minecraft:difficulty_filter": {"min": "easy", "max": "hard"},
    "minecraft:biome_filter": {"all_of": [{"test": "has_biome_tag", "value": "monster"}]},
}]

wj("VoidHorror_BP/spawn_rules/stalker.json", {
    "format_version": "1.8.0",
    "minecraft:spawn_rules": {
        "description": {"identifier": "voidhorror:stalker", "population_control": "monster"},
        "conditions": [dict(spawn_conditions[0], **{
            "minecraft:weight": {"default": 7},
            "minecraft:herd": {"min_size": 1, "max_size": 1}
        })]
    }
})

wj("VoidHorror_BP/spawn_rules/crawler.json", {
    "format_version": "1.8.0",
    "minecraft:spawn_rules": {
        "description": {"identifier": "voidhorror:crawler", "population_control": "monster"},
        "conditions": [dict(spawn_conditions[0], **{
            "minecraft:weight": {"default": 5},
            "minecraft:herd": {"min_size": 1, "max_size": 2}
        })]
    }
})

# ============================================================ GEOMETRY (RP)
def geo(name, identifier, tex_w, tex_h, bounds, bones):
    wj(f"VoidHorror_RP/models/entity/{name}.geo.json", {
        "format_version": "1.12.0",
        identifier: {
            "visible_bounds_width": bounds[0],
            "visible_bounds_height": bounds[1],
            "visible_bounds_offset": bounds[2],
            "texturewidth": tex_w,
            "textureheight": tex_h,
            "bones": bones
        }
    })

geo("stalker", "geometry.voidhorror.stalker", 64, 64, [2, 3, [0, 1.5, 0]], [
    {"name": "root", "pivot": [0, 0, 0]},
    {"name": "body", "parent": "root", "pivot": [0, 20, 0],
     "cubes": [{"origin": [-3, 20, -2], "size": [6, 12, 4], "uv": [0, 0]}]},
    {"name": "head", "parent": "body", "pivot": [0, 32, 0],
     "cubes": [{"origin": [-3.5, 32, -3.5], "size": [7, 8, 7], "uv": [22, 0]}]},
    {"name": "armL", "parent": "body", "pivot": [-3.5, 31, 0],
     "cubes": [{"origin": [-5, 10, -1.5], "size": [3, 22, 3], "uv": [0, 16]}]},
    {"name": "armR", "parent": "body", "pivot": [3.5, 31, 0],
     "cubes": [{"origin": [2, 10, -1.5], "size": [3, 22, 3], "uv": [14, 16]}]},
    {"name": "legL", "parent": "root", "pivot": [-2, 20, 0],
     "cubes": [{"origin": [-3.5, 0, -1.5], "size": [3, 20, 3], "uv": [0, 41]}]},
    {"name": "legR", "parent": "root", "pivot": [2, 20, 0],
     "cubes": [{"origin": [0.5, 0, -1.5], "size": [3, 20, 3], "uv": [14, 41]}]},
])

geo("crawler", "geometry.voidhorror.crawler", 64, 64, [2, 1, [0, 0.5, 0]], [
    {"name": "root", "pivot": [0, 0, 0]},
    {"name": "body", "parent": "root", "pivot": [0, 6, 0],
     "cubes": [{"origin": [-4, 4, -7], "size": [8, 5, 14], "uv": [0, 0]}]},
    {"name": "head", "parent": "body", "pivot": [0, 6, -7],
     "cubes": [{"origin": [-3, 4.5, -11], "size": [6, 5, 4], "uv": [40, 0]}]},
    {"name": "legFL", "parent": "body", "pivot": [-4, 5.5, -4],
     "cubes": [{"origin": [-10, 0.5, -5], "size": [6, 4, 2], "uv": [0, 24]}]},
    {"name": "legFR", "parent": "body", "pivot": [4, 5.5, -4],
     "cubes": [{"origin": [4, 0.5, -5], "size": [6, 4, 2], "uv": [16, 24]}]},
    {"name": "legBL", "parent": "body", "pivot": [-4, 5.5, 4],
     "cubes": [{"origin": [-10, 0.5, 3], "size": [6, 4, 2], "uv": [32, 24]}]},
    {"name": "legBR", "parent": "body", "pivot": [4, 5.5, 4],
     "cubes": [{"origin": [4, 0.5, 3], "size": [6, 4, 2], "uv": [48, 24]}]},
])

geo("hollow", "geometry.voidhorror.hollow", 64, 64, [2, 1.5, [0, 1, 0]], [
    {"name": "root", "pivot": [0, 0, 0]},
    {"name": "cloak", "parent": "root", "pivot": [0, 8, 0],
     "cubes": [{"origin": [-6, 0, -6], "size": [12, 8, 12], "uv": [0, 24]}]},
    {"name": "head", "parent": "root", "pivot": [0, 12, 0],
     "cubes": [{"origin": [-5, 8, -5], "size": [10, 10, 10], "uv": [0, 0]}]},
])

geo("face", "geometry.voidhorror.face", 64, 64, [2, 1.5, [0, 1, 0]], [
    {"name": "root", "pivot": [0, 0, 0]},
    {"name": "head", "parent": "root", "pivot": [0, 10, 0],
     "cubes": [{"origin": [-12, 6, -4], "size": [24, 14, 8], "uv": [0, 0]}]},
    {"name": "jaw", "parent": "head", "pivot": [0, 6, 0],
     "cubes": [{"origin": [-10, 0, -3.5], "size": [20, 6, 7], "uv": [0, 24]}]},
])

# ============================================================ ANIMATIONS
wj("VoidHorror_RP/animations/vh.animation.json", {
    "format_version": "1.8.0",
    "animations": {
        "animation.vh.look": {
            "loop": True,
            "bones": {
                "head": {
                    "relative_to": {"rotation": "entity"},
                    "rotation": ["query.target_x_rotation", "query.target_y_rotation", 0.0]
                }
            }
        },
        "animation.vh.stalker_idle": {
            "loop": True,
            "bones": {
                "body": {
                    "rotation": [0.0, 0.0, "math.sin(query.life_time * 1.6) * 1.8"],
                    "position": [0.0, "math.sin(query.life_time * 1.6) * 0.4", 0.0]
                },
                "armL": {"rotation": [0.0, 0.0, "math.sin(query.life_time * 1.6 + 1.0) * 2.0"]},
                "armR": {"rotation": [0.0, 0.0, "math.sin(query.life_time * 1.6) * -2.0"]}
            }
        },
        "animation.vh.stalker_walk": {
            "loop": True,
            "bones": {
                "legL": {"rotation": ["math.sin(query.modified_distance_moved * 38.17) * 42.0", 0.0, 0.0]},
                "legR": {"rotation": ["math.sin(query.modified_distance_moved * 38.17 + 3.1416) * 42.0", 0.0, 0.0]},
                "armL": {"rotation": ["math.sin(query.modified_distance_moved * 38.17 + 3.1416) * 26.0", 0.0, 0.0]},
                "armR": {"rotation": ["math.sin(query.modified_distance_moved * 38.17) * 26.0", 0.0, 0.0]},
                "body": {"rotation": ["math.sin(query.modified_distance_moved * 38.17) * 2.0", 0.0, 0.0]}
            }
        },
        "animation.vh.crawler_idle": {
            "loop": True,
            "bones": {
                "body": {"position": [0.0, "math.sin(query.life_time * 3.0) * 0.5", 0.0]}
            }
        },
        "animation.vh.crawler_walk": {
            "loop": True,
            "bones": {
                "legFL": {"rotation": ["math.sin(query.modified_distance_moved * 42.0) * 45.0", 0.0, 0.0]},
                "legFR": {"rotation": ["math.sin(query.modified_distance_moved * 42.0 + 3.1416) * 45.0", 0.0, 0.0]},
                "legBL": {"rotation": ["math.sin(query.modified_distance_moved * 42.0 + 3.1416) * 45.0", 0.0, 0.0]},
                "legBR": {"rotation": ["math.sin(query.modified_distance_moved * 42.0) * 45.0", 0.0, 0.0]},
                "body": {"rotation": [0.0, "math.sin(query.modified_distance_moved * 21.0) * 5.0", 0.0]}
            }
        },
        "animation.vh.hollow_idle": {
            "loop": True,
            "bones": {
                "cloak": {
                    "rotation": ["math.sin(query.life_time * 1.1) * 3.0", 0.0, "math.sin(query.life_time * 1.4) * 5.0"],
                    "position": [0.0, "math.sin(query.life_time * 2.2) * 1.2", 0.0]
                }
            }
        },
        "animation.vh.watcher_idle": {
            "loop": True,
            "bones": {
                "body": {"rotation": [0.0, 0.0, "math.sin(query.life_time * 0.8) * 1.2"]}
            }
        },
        "animation.vh.face_scream": {
            "loop": True,
            "bones": {
                "root": {
                    "rotation": [
                        "math.sin(query.life_time * 60.0) * 4.0",
                        "math.sin(query.life_time * 47.0) * 3.0",
                        "math.sin(query.life_time * 53.0) * 3.0"
                    ]
                },
                "jaw": {"position": [0.0, "math.min(query.life_time * 14.0, 1.0) * -3.5", 0.0]}
            }
        }
    }
})

wj("VoidHorror_RP/animation_controllers/vh.animation_controllers.json", {
    "format_version": "1.16.0",
    "animation_controllers": {
        "controller.vh.stalker_move": {
            "initial_state": "default",
            "states": {
                "default": {
                    "animations": ["idle"],
                    "transitions": [{"moving": "query.modified_move_speed > 0.01"}]
                },
                "moving": {
                    "animations": ["walk"],
                    "transitions": [{"default": "query.modified_move_speed <= 0.01"}]
                }
            }
        },
        "controller.vh.crawler_move": {
            "initial_state": "default",
            "states": {
                "default": {
                    "animations": ["idle"],
                    "transitions": [{"moving": "query.modified_move_speed > 0.01"}]
                },
                "moving": {
                    "animations": ["walk"],
                    "transitions": [{"default": "query.modified_move_speed <= 0.01"}]
                }
            }
        }
    }
})

# ============================================================ RENDER CONTROLLERS
wj("VoidHorror_RP/render_controllers/vh.render_controllers.json", {
    "format_version": "1.10.0",
    "render_controllers": {
        "controller.render.vh_body": {
            "geometry": "Geometry.default",
            "materials": [{"*": "Material.default"}],
            "textures": ["Texture.default"]
        },
        "controller.render.vh_glow_head": {
            "geometry": "Geometry.default",
            "materials": [{"*": "Material.default"}],
            "textures": ["Texture.default"],
            "ignore_lighting": True,
            "part_visibility": [{"*": False}, {"head": True}]
        },
        "controller.render.vh_full_glow": {
            "geometry": "Geometry.default",
            "materials": [{"*": "Material.default"}],
            "textures": ["Texture.default"],
            "ignore_lighting": True
        }
    }
})

# ============================================================ CLIENT ENTITIES
def client_entity(name, identifier, geo_id, tex, anims, animate, render):
    wj(f"VoidHorror_RP/entity/{name}.entity.json", {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": identifier,
                "materials": {"default": "entity_alphatest"},
                "textures": {"default": tex},
                "geometry": {"default": geo_id},
                "animations": anims,
                "scripts": {"animate": animate},
                "render_controllers": render
            }
        }
    })

client_entity("stalker", "voidhorror:stalker", "geometry.voidhorror.stalker",
    "textures/entity/vh/stalker",
    {"look": "animation.vh.look", "idle": "animation.vh.stalker_idle",
     "walk": "animation.vh.stalker_walk", "move": "controller.vh.stalker_move"},
    ["look", "move"],
    ["controller.render.vh_body", "controller.render.vh_glow_head"])

client_entity("watcher", "voidhorror:watcher", "geometry.voidhorror.stalker",
    "textures/entity/vh/watcher",
    {"look": "animation.vh.look", "idle": "animation.vh.watcher_idle"},
    ["look", "idle"],
    ["controller.render.vh_body", "controller.render.vh_glow_head"])

client_entity("crawler", "voidhorror:crawler", "geometry.voidhorror.crawler",
    "textures/entity/vh/crawler",
    {"look": "animation.vh.look", "idle": "animation.vh.crawler_idle",
     "walk": "animation.vh.crawler_walk", "move": "controller.vh.crawler_move"},
    ["look", "move"],
    ["controller.render.vh_body"])

client_entity("hollow", "voidhorror:hollow", "geometry.voidhorror.hollow",
    "textures/entity/vh/hollow",
    {"look": "animation.vh.look", "idle": "animation.vh.hollow_idle"},
    ["look", "idle"],
    ["controller.render.vh_full_glow"])

client_entity("face", "voidhorror:face", "geometry.voidhorror.face",
    "textures/entity/vh/face",
    {"look": "animation.vh.look", "scream": "animation.vh.face_scream"},
    ["look", "scream"],
    ["controller.render.vh_full_glow"])

# ============================================================ PARTICLES
def particle(identifier, tex, size, lifetime, accel, speed, tint, direction_up=1.0):
    w = identifier.split(":")[1]
    wj(f"VoidHorror_RP/particles/{w}.json", {
        "format_version": "1.26.10",
        "particle_effect": {
            "description": {
                "identifier": identifier,
                "basic_render_parameters": {"material": "particles_alpha", "texture": tex}
            },
            "components": {
                "minecraft:emitter_lifetime_expression": {},
                "minecraft:emitter_rate_manual": {"max_particles": 40},
                "minecraft:emitter_shape_custom": {
                    "direction": ["Math.random(-0.3, 0.3)", str(direction_up), "Math.random(-0.3, 0.3)"]
                },
                "minecraft:particle_appearance_billboard": {
                    "size": [size, size],
                    "facing_camera_mode": "lookat_xyz",
                    "direction": {"mode": "derive_from_velocity", "custom_direction": [0, 0, 0],
                                  "min_speed_threshold": 0.1},
                    "uv": {"texture_width": 16, "texture_height": 16, "uv": [0, 0], "uv_size": [16, 16]}
                },
                "minecraft:particle_appearance_tinting": {
                    "color": {"gradient": {"0.0": tint}, "interpolant": 0}
                },
                "minecraft:particle_initial_speed": speed,
                "minecraft:particle_lifetime_expression": {"max_lifetime": lifetime},
                "minecraft:particle_motion_dynamic": {"linear_acceleration": accel}
            }
        }
    })

particle("voidhorror:ash", "textures/particle/vh_ash", 0.12, "Math.random(0.6, 1.6)",
         [0, -0.2, 0], 0.4,
         ["variable.particle_random_1*0.6", "variable.particle_random_1*0.55", "variable.particle_random_1*0.5", 1.0])
particle("voidhorror:wisp", "textures/particle/vh_wisp", 0.18, "Math.random(0.5, 1.2)",
         [0, 0.4, 0], 0.3,
         ["0.7+variable.particle_random_1*0.3", "0.85+variable.particle_random_1*0.15", 1.0, 1.0])
particle("voidhorror:blood_mist", "textures/particle/vh_blood", 0.2, "Math.random(0.4, 1.1)",
         [0, -0.15, 0], 0.5,
         ["0.5+variable.particle_random_1*0.4", 0.08, 0.1, 1.0])
particle("voidhorror:frost", "textures/particle/vh_frost", 0.1, "Math.random(0.5, 1.3)",
         [0, -0.35, 0], 0.4,
         [0.9, "0.95+variable.particle_random_1*0.05", 1.0, 1.0])

# ============================================================ FOGS
def fog(identifier, color, start, end, density):
    fid = identifier.split(":")[1]
    wj(f"VoidHorror_RP/fogs/{fid}.json", {
        "format_version": "1.21.90",
        "minecraft:fog_settings": {
            "description": {"identifier": identifier},
            "distance": {
                "air": {"fog_start": start, "fog_end": end, "fog_color": color,
                        "render_distance_type": "render"},
                "weather": {"fog_start": max(start - 0.01, 0.0), "fog_end": max(end - 0.05, 0.05),
                            "fog_color": color, "render_distance_type": "render"},
                "water": {"fog_start": 0.0, "fog_end": 40.0, "fog_color": color,
                          "render_distance_type": "fixed"}
            },
            "volumetric": {
                "density": {"air": {"max_density": density,
                                    "zero_density_height": 320.0,
                                    "max_density_height": 320.0}},
                "media_coefficients": {"air": {"scattering": [0.02, 0.02, 0.02],
                                               "absorption": [0.0, 0.0, 0.0]}},
                "henyey_greenstein_g": {"air": {"henyey_greenstein_g": 0.3}}
            }
        }
    })

fog("voidhorror:abyss", "#0a0e18", 0.06, 0.42, 0.08)
fog("voidhorror:black", "#030304", 0.04, 0.30, 0.12)
fog("voidhorror:blood", "#20050a", 0.06, 0.40, 0.08)

# ============================================================ SOUNDS
sound_defs = {
    "voidhorror.scream1": ("hostile", "scream1", 1.0),
    "voidhorror.scream2": ("hostile", "scream2", 1.0),
    "voidhorror.whisper1": ("ambient", "whisper1", 0.9),
    "voidhorror.whisper2": ("ambient", "whisper2", 0.9),
    "voidhorror.whisper3": ("ambient", "whisper3", 0.9),
    "voidhorror.breath": ("ambient", "breath", 1.0),
    "voidhorror.heartbeat": ("neutral", "heartbeat", 1.0),
    "voidhorror.static": ("neutral", "static", 0.9),
    "voidhorror.roar": ("hostile", "roar", 1.0),
    "voidhorror.laugh1": ("hostile", "laugh1", 0.9),
    "voidhorror.laugh2": ("hostile", "laugh2", 0.9),
    "voidhorror.vanish": ("neutral", "vanish", 1.0),
    "voidhorror.appear": ("neutral", "appear", 1.0),
    "voidhorror.drone": ("ambient", "drone", 1.0),
    "voidhorror.cold": ("ambient", "cold", 1.0),
    "voidhorror.creak": ("ambient", "creak", 0.9),
    "voidhorror.footstep": ("neutral", "footstep", 1.0),
}
wj("VoidHorror_RP/sounds/sound_definitions.json", {
    "format_version": "1.26.70",
    "sound_definitions": {
        key: {"category": cat, "sounds": [{"name": f"sounds/vh/{f}", "volume": vol}]}
        for key, (cat, f, vol) in sound_defs.items()
    }
})

# ============================================================ TEXTS
w("VoidHorror_RP/texts/languages.json", json.dumps(["en_US", "ru_RU"], indent=2) + "\n")
w("VoidHorror_RP/texts/en_US.lang", "\n".join([
    "entity.voidhorror:stalker.name=The Stalker",
    "entity.voidhorror:crawler.name=Crawler",
    "entity.voidhorror:hollow.name=The Hollow",
    "entity.voidhorror:face.name=The Face",
    "entity.voidhorror:watcher.name=The Watcher",
    "entity.stalker.name=The Stalker",
    "entity.crawler.name=Crawler",
    "entity.hollow.name=The Hollow",
    "entity.face.name=The Face",
    "entity.watcher.name=The Watcher",
]) + "\n")
w("VoidHorror_RP/texts/ru_RU.lang", "\n".join([
    "entity.voidhorror:stalker.name=Странник",
    "entity.voidhorror:crawler.name=Ползун",
    "entity.voidhorror:hollow.name=Полый",
    "entity.voidhorror:face.name=Лицо",
    "entity.voidhorror:watcher.name=Смотритель",
    "entity.stalker.name=Странник",
    "entity.crawler.name=Ползун",
    "entity.hollow.name=Полый",
    "entity.face.name=Лицо",
    "entity.watcher.name=Смотритель",
]) + "\n")

# ============================================================ TEST COMMANDS
fn("vh/test.mcfunction", [
    'tellraw @s {"rawtext":[{"text":"§8[ПУСТОТА] §7Запуск теста модулей..."}]}',
    'execute if score #vh_load vh_aux matches 1 run tellraw @s {"rawtext":[{"text":"§a[✓] Движок событий запущен"}]}',
    'execute unless score #vh_load vh_aux matches 1 run tellraw @s {"rawtext":[{"text":"§c[✗] Движок не запущен — перезайди в мир"}]}',
    'execute if score @s vh_state matches 0.. run tellraw @s {"rawtext":[{"text":"§a[✓] Счётчики игрока готовы"}]}',
    "playsound voidhorror.scream1 @s ~ ~ ~ 0.7 1.4",
    'tellraw @s {"rawtext":[{"text":"§a[✓] Звуки (только что был крик)"}]}',
    "particle voidhorror:wisp ~ ~ ~",
    "particle voidhorror:ash ~ ~ ~1",
    'tellraw @s {"rawtext":[{"text":"§a[✓] Частицы"}]}',
    "camerashake add @s 1.0 0.5 rotational",
    'tellraw @s {"rawtext":[{"text":"§a[✓] Тряска камеры"}]}',
    "title @s title §5ПУСТОТА",
    'tellraw @s {"rawtext":[{"text":"§a[✓] Титулы"}]}',
    "function vh/fog_push_abyss",
    'tellraw @s {"rawtext":[{"text":"§a[✓] Туман — вокруг стало тёмно-синим"}]}',
    "summon voidhorror:stalker ~ ~ ~",
    "summon voidhorror:crawler ~ ~ ~",
    "summon voidhorror:watcher ~ ~ ~",
    "summon voidhorror:hollow ~ ~ ~",
    "tp @e[type=voidhorror:stalker,r=8,c=1] ^0 ^0 ^7",
    "tp @e[type=voidhorror:crawler,r=8,c=1] ^3 ^0 ^5",
    "tp @e[type=voidhorror:watcher,r=8,c=1] ^-3 ^0 ^5",
    "execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=8,c=1] ^0 ^3.5 ^6",
    'tellraw @s {"rawtext":[{"text":"§a[✓] Модели —4 фигуры стоят перед вами (не бойся, они тестовые)"}]}',
    'tellraw @s {"rawtext":[{"text":"§7Очистка: §e/function vh/test_cleanup §7| Статус: §e/function vh/status"}]}',
    'tellraw @s {"rawtext":[{"text":"§7Случайное событие: §e/function vh/pick §7| Каждое событие: §e/function vh/debug/e1 ... e15"}]}',
])

fn("vh/test_cleanup.mcfunction", [
    "kill @e[type=voidhorror:stalker,r=40]",
    "kill @e[type=voidhorror:crawler,r=40]",
    "kill @e[type=voidhorror:hollow,r=40]",
    "kill @e[type=voidhorror:watcher,r=40]",
    "kill @e[type=voidhorror:face,r=10]",
    "execute if score @s vh_fog matches 1 run function vh/fog_pop",
    "effect @s clear",
    "camerashake stop @s",
    "scoreboard players set @s vh_state 0",
    "scoreboard players set @s vh_state_t 0",
    "function vh/reset_timer",
    'tellraw @s {"rawtext":[{"text":"§a[ПУСТОТА] Очистка завершена: мобы убиты, туман снят, эффекты сняты, таймер сброшен"}]}',
    'tellraw @s {"rawtext":[{"text":"§7(команда снимает ВСЕ эффекты с игрока — в том числе зелья)"}]}',
])

fn("vh/status.mcfunction", [
    'execute if score @s vh_state matches 0 run tellraw @s {"rawtext":[{"text":"§7Статус: §aтишина§7 — ожидание следующего события"}]}',
    'execute if score @s vh_state matches 1..15 run tellraw @s {"rawtext":[{"text":"§7Статус: §cсобытие уже идёт§7 — дождись его конца или сделай очистку"}]}',
    'execute if score @s vh_fear matches ..14 run tellraw @s {"rawtext":[{"text":"§7Страх: §aранний§7 — откр события 1-6 (шёпот, статуи, рёв)"}]}',
    'execute if score @s vh_fear matches 15..34 run tellraw @s {"rawtext":[{"text":"§7Страх: §eсредний§7 — открыт скример, ползуны, заморозка"}]}',
    'execute if score @s vh_fear matches 35..54 run tellraw @s {"rawtext":[{"text":"§7Страх: §6тяжёлый§7 — охота Странника и фазовый Полый"}]}',
    'execute if score @s vh_fear matches 55.. run tellraw @s {"rawtext":[{"text":"§7Страх: §4КОШМАР§7 — трое, «свет погас», засада"}]}',
    'execute if score @s vh_fog matches 1 run tellraw @s {"rawtext":[{"text":"§7Туман: §bактивен"}]}',
    'execute if score @s vh_fog matches 0 run tellraw @s {"rawtext":[{"text":"§7Туман: §7нет"}]}',
])

DEBUG_EVENTS = [
    "Шёпот", "Дыхание", "Смотритель", "Помехи", "Рёв", "Смех",
    "СКРИМЕР: Лицо", "Ползуны", "За спиной", "Заморозка",
    "Охота Странника", "Полый", "Трое", "Свет погас", "Засада",
]
for i, name in enumerate(DEBUG_EVENTS, start=1):
    fn(f"vh/debug/e{i}.mcfunction", [
        f'tellraw @s {{"rawtext":[{{"text":"§8[ПУСТОТА] §7Тест события §e{i}§7/15 — §c{name}"}}]}}',
        f"function vh/events/e{i}",
    ])

print("BUILD PACK FILES DONE")
