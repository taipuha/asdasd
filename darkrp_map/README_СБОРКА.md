# FALLS RP — diorama map (исходники)

Карта DarkRP для Garry's Mod, собранная процедурно из изометрического референса.

**Готовый `fallsrp_diorama.bsp` уже в архиве** (VMF скомпилирован Linux-инструментами
Source Engine: vbsp → vvis -fast → vrad -bounce 0). Материалы — стоковые
HL2/GMod (см. STOCK_MATS в geo.py), в BSP ничего паковать не нужно.
Достаточно скопировать `.bsp` в `garrysmod/maps/`.

Ограничения этой сборки (важно знать):

- **Vis — быстрый (`vvis -fast`)**: PVS консервативная (почти все кластеры видны
  почти отовсюду) — карта работает, но FPS ниже, чем при полном vis.
- **Свет без bounce (`vrad -bounce 0`)**: только прямое освещение, без
  непрямого отражения — углы темнее, картинка «плоше».
- **Areaportal почти все отброшены vbsp** («doesn't touch two areas» на наших
  дверных кистях): двери работают, но порталы в BSP — синтетические заглушки
  (патч в `apply_se_patches.py`, round-4), области не разделяются. На
  геймплей не влияет, только на оптимальность PVS.
- Полная пересборка на обычном ПК (Windows + SDK 2013/GMod инструменты) даёт
  максимальный визуал: выполните команды из раздела «Локальная компиляция» —
  VMF и материалы полностью к этому готовы. **Но:** стоковый vbsp отбрасывает
  те же areaportal-кисти («doesn't touch two areas») и может вернуть ошибку
  `portalnum > numareaportals` (синтетические порталы есть только в нашем
  пропатченном vbsp, round-4 в `apply_se_patches.py`).
- **Оконные рамы упрощены** (только стекло, без средников/подоконников) и
  сосны — в 2 яруса: вершины и примитивные индексы BSP адресуются 16 битами,
  движок жёстко держит ≤65536 (ранняя сборка превышала: 93k вершин — игра
  вылетала при рендере). Сейчас: ~42,8k вершин, ~37k примитивных индексов.
- **Материалы стоковые** (HL2/GMod): процедурные `fallsrp/*` больше не
  используются. Сопоставление — `STOCK_MATS` в `geo.py` (стены —
  brick/brickwall01a и т.п., вода — nature/water_coast01, стекло —
  glass/glasswindow070c).
- Linux-инструменты (nillerusr, ветка CS:GO) пишут **BSP v21**; движок GMod
  ждёт **v20**, а `dworldlight_t` там на 12 байт короче (нет
  `shadow_cast_offset`) — со второй записи поля worldlights читаются со
  сдвигом. Готовый BSP конвертируется `tools/convert_bsp_v21_to_v20.py`
  (перепаковка lump 15/54 + версия заголовка 20).

## Состав архива

| Путь | Что это |
|---|---|
| `fallsrp_diorama.bsp` | готовая карта (v20, стоковые материалы HL2) |
| `fallsrp_diorama.vmf` | исходник карты (1467 world-кистей, 1350 detail-кистей в 171 func_detail, 1137 lod-кистей в 255 func_lod, 59 дверей, 59 areaportal, 119 light + light_environment, 24 спавна, 5 hint, 2 env_cubemap) |
| (нет) | кастомные материалы не нужны: все текстуры стоковые HL2/GMod |
| `bspzip_list.txt` | список файлов для упаковки материалов в BSP |
| `tools/*.py` | генераторы: geo, layout, props, parts_city, parts_rural, build_map, validate_map, gen_materials |
| `validate_map.py` | аудит: структура, двери/порты, материалы, z-fight, границы, админ-зона |

## Локальная компиляция (Windows, Source SDK 2013 / GMod)

```bat
vbsp  -game "C:\Program Files (x86)\Steam\steamapps\common\GarrysMod\garrysmod" fallsrp_diorama
vvis  -game "C:\Program Files (x86)\Steam\steamapps\common\GarrysMod\garrysmod" fallsrp_diorama
vrad  -game "C:\Program Files (x86)\Steam\steamapps\common\GarrysMod\garrysmod" -both fallsrp_diorama
```

Упаковка материалов не требуется: карта полностью на стоковых текстурах
HL2/GMod (`bspzip_list.txt` и папка `output/materials/` — легаси от ранней
процедурной версии, в поставку не входят).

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
- Оконные проёмы без рамок-средников (см. ограничения выше) — сознательная
  жертва ради лимитов вершин/примитивов.

## Пересборка генератора

```bash
.venv/bin/python tools/gen_materials.py   # текстуры → VTF/VMT
.venv/bin/python tools/build_map.py       # → fallsrp_diorama.vmf
.venv/bin/python tools/validate_map.py    # аудит
```

## Заметки о сборке Linux-инструментов (для воспроизведения)

В архиве лежит `tools/apply_se_patches.py` — патчсет, который одним запуском
превращает чистый клон `nillerusr/source-engine` (+ submodule thirdparty) в
сборку Linux vbsp/vvis/vrad/filesystem/materialsystem:

```bash
git clone --depth 1 https://github.com/nillerusr/source-engine /tmp/se
cd /tmp/se && git submodule update --init --depth 1 thirdparty
python3 tools/apply_se_patches.py /tmp/se
./waf configure -T release --disable-warns --use-sdl 0 --use-togl 0
./waf build --targets=vbsp,vvis,vrad,filesystem_stdio,materialsystem,shaderapiempty,stdshader_dx9 -j2
bash tools/mkmaprun.sh   # соберёт /tmp/maprun с рантаймом
/tmp/venv/bin/python tools/mk_stock_stubs.py /tmp/maprun output/materials/fallsrp/concrete_wall.vtf  # стабы стоковых VMT для vbsp/vrad
```

Ключевые правки внутри: фикс `PlaneFromPoints` (nillerusr перевёрнутые нормали),
движковые лимиты BSP (НЕ поднятые — вершины/примитивы адресуются 16 битами, выше 65536 движок крашится), кламп вместо фатала «Bad surface extents», pthread-порты,
VMPI-off стабы, фикс переполнения буфера сэмплов в vrad (фейсы 127×127),
толерантность vrad к отсутствию vphysics DLL.

Упаковка материалов в готовый BSP без bspzip: `python3 tools/pack_bsp.py maps/fallsrp_diorama.bsp bspzip_list.txt .`
(создаёт stored-ZIP и записывает его в LUMP_PAKFILE = 40; сжатые записи движок отклоняет).

После vrad BSP от nillerusr-инструментов — версии 21 (CS:GO); перед отдачей
конвертировать в «родной» для GMod формат v20:
`python3 tools/convert_bsp_v21_to_v20.py maps/fallsrp_diorama.bsp`.
