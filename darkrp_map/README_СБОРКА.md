# FALLS RP — diorama map (исходники)

Карта DarkRP для Garry's Mod, собранная процедурно из изометрического референса.
Поставляется в виде **исходника VMF + кастомных материалов**; компиляторы
Source (VBSP/VVIS/VRAD) в среде сборки недоступны, поэтому `.bsp` нужно
собрать локально — инструкция ниже.

## Состав архива

| Путь | Что это |
|---|---|
| `fallsrp_diorama.vmf` | карта (1466 world-кисть, 171 func_detail, 255 func_lod, 59 дверей, 59 areaportal, 119 light + light_environment, 24 спавна, 5 hint, 2 env_cubemap) |
| `materials/fallsrp/*.vmt, *.vtf` | 38 кастомных материалов (35 текстур, процедурные) |
| `bspzip_list.txt` | список файлов для упаковки материалов в BSP |
| `tools/*.py` | генераторы: geo, layout, props, parts_city, parts_rural, build_map, validate_map, gen_materials |
| `validate_map.py` | аудит: структура, двери/порты, материалы, z-fight, границы, админ-зона |

## Локальная компиляция (Windows, Source SDK 2013 / GMod)

```bat
vbsp  -game "C:\Program Files (x86)\Steam\steamapps\common\GarrysMod\garrysmod" fallsrp_diorama
vvis  -game "C:\Program Files (x86)\Steam\steamapps\common\GarrysMod\garrysmod" fallsrp_diorama
vrad  -game "C:\Program Files (x86)\Steam\steamapps\common\GarrysMod\garrysmod" -both fallsrp_diorama
```

Упаковка кастомных материалов в готовый BSP:

```bat
bspzip -game "...\garrysmod" -addlist bspzip_list.txt fallsrp_diorama.bsp
```

(в `bspzip_list.txt` пути к файлам абсолютные — поправьте под свой диск или
запускайте из папки `darkrp_map/`.)

## Модель двери

Все двери — `prop_door_rotating`, Starts Open = 0, Distance = 90, Speed = 100,
ось на петле дверной коробки, открывание строго внутрь (`opendir 0`),
OnOpen/OnClose → `func_areaportal` проёма. Модель указана как
`models/props_c17/Door01_left.mdl` (базовая модель Source; если у вашей
сборки другая — замените `model` у всех `prop_door_rotating`, настройки
не меняются).

## Правила оптимизации (что сделано)

- Невидимые грани не создаются вовсе (build-time `hide`) + `tools/toolsnodraw`
  на служебных гранях; `nodraw` ≈ 5% граней, остальные «спрятаны» геометрией.
- Сложная геометрия (лестницы, витрины, заборы, деревья, навесы, краны) вынесена
  в `func_detail` / `func_lod`; в world — только несущие стены и полы,
  блокирующие PVS.
- `func_areaportal` на **каждом** внутреннем дверном проёме (59/59), привязан
  к двери через OnOpen/OnClose.
- Hint/skip: 3 плоскости вдоль Y (y = −1792/0/1792) + 2 вдоль X (x = ±2688),
  z 0…300 — консервативные PVS-разделители на улицах и вдоль реки.
- Fade: фонари/урны/мусор/мелочь — 1500/2500 (по требованию); деревья —
  **6144/8192** (осознанное отклонение: при 1500/2500 хвоя исчезает на
  глазах, лес должен читаться издалека; в `layout.FADE_TREES`).
- Интерьеры (квартиры, избы) строго пустые: стены, окна, свет, дверь.
- Админ-зона вне skybox: ровно 1 бан-комната + 10 пустых закрытых комнат
  (11 areaportal, спавнов нет).

## Известные мелочи (документировано)

- Z-fight аудит (`validate_map.py`): **2 плоскости / 4 пары** — обе пары
  мелкие и принимаются: кромка навеса лесопилки (`metal_rust/wood_plank`)
  и один стык террасы у моста (`wood_plank/concrete_slab`). Видны только в
  упор; крона хвои исключена из аудита (микроперекрытия листвы допустимы).
- Нет компилятора Source в песочнице — `.bsp` не входит в архив.

## Пересборка генератора

```bash
.venv/bin/python tools/gen_materials.py   # текстуры → VTF/VMT
.venv/bin/python tools/build_map.py       # → fallsrp_diorama.vmf
.venv/bin/python tools/validate_map.py    # аудит
```
