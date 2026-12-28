# RP Falls — работа с картой (`mapsrc/rp_falls.vmf`)

Исходник карты взят из архива `rp_falls.zip` (Google Drive) и доработан скриптом
`map/tools/vmf_patch.py`. Готовый `.bsp` в этом окружении **не собирается**: здесь нет
Windows-бинарников Garry's Mod / Source SDK (`vbsp.exe`, `vvis.exe`, `vrad.exe`), а сам
sandbox — Linux. Сборка выполняется одной командой на вашей машине (см. ниже).

## Что внутри

| Файл | Назначение |
| --- | --- |
| `mapsrc/rp_falls.vmf` | исходник карты (пропатченный пресетом `golden`) |
| `mapsrc/lights_extra.rad` | кастомные тени листвы для VRAD (`forcetextureshadow`) |
| `mapsrc/frp_detail.vbsp` | правила detail-травы; перед компиляцией кладётся в корень `garrysmod/` |
| `mapsrc/README_ORIGINAL.txt` | оригинальный README автора карты (районы, двери, спавны) |
| `map/tools/vmf_patch.py` | анализатор + патчер освещения/фонарей/тумана |
| `map/compile_map.bat` | полная компиляция VBSP → VVIS → VRAD |

> ⚠️ Для открытия VMF в Hammer нужны папки `materials/` и `models/` из оригинального
> `rp_falls.zip` (свои текстуры `frp/*` и модели `models/frp/*`). В репозитории их нет
> из-за размера — распакуйте их в `garrysmod/` рядом с картой перед редактированием.
> В финальный `.bsp` они уже упакованы автором, отдельной упаковки не требуется.

## Что изменено патчером

| Параметр | Было | Стало (пресет `golden`) |
| --- | --- | --- |
| `light_environment` yaw / pitch | 163 / −47 | 146 / −39 (солнце ниже, тени длиннее) |
| `_light` | `255 243 214 420` | `255 224 172 395` (теплее, чуть мягче) |
| `_ambient` | `158 184 222 130` | `146 170 208 100` (спокойнее, без «синего подвала») |
| `SunSpreadAngle` | 0.6 | 1.1 (мягче край тени) |
| `shadow_control` angles | `47 163 0` | `39 146 0` (синхронизировано с солнцем) |
| Уличные фонари (28× lamppost03a) | модель `_off`, света нет | модель `lamppost03a.mdl` + `light_spot` вниз с тёплым светом `255 190 120` над каждой лампой |
| `env_fog_controller` | отсутствовал | добавлен: старт 2500, конец 11000, дымка `168 180 196` |

Целостность после правки проверена: баланс скобок, число сущностей 8319 → 8348
(28 спотов + туман), ID новых сущностей без коллизий. Геометрия брашей не менялась —
VBSP такую правку переживает гарантированно.

Другие пресеты одной командой:

```bat
python map\tools\vmf_patch.py mapsrc\rp_falls.vmf --preset overcast --in-place
python map\tools\vmf_patch.py mapsrc\rp_falls.vmf --report-only
```

## Отчёт анализа исходника

- Сущностей: **8319** (5803 `func_detail`, 1538 `prop_static`, 345 `light`, 245 `info_overlay`, 190 дверей + 3 `func_door`).
- Граней: **44356**. Из них `TOOLS/TOOLSNODRAW` — 7266, `TOOLS/TOOLSPLAYERCLIP` — 228, `TOOLS/TOOLSCLIP` — 48, `TOOLS/TOOLSSKYBOX` — 30.
- **Нет ни одного** `hint`, `skip`, `func_areaportal`, `func_viscluster` — это главный резерв оптимизации (см. ниже).
- Дверей: 193, все именованы (`apt_*`, `police_*`, `ghetto_*`, `izba_*`…) — наши 3D2D таблички на дверях покажут эти имена, пока владелец не задаст свой заголовок.
- Спавнов: 16 `info_player_start` (`spawn_city_01..16`).
- Уличных фонарей `lamppost03a_off` — 28, **без единого источника света** (ближайший point light — в сотнях юнитов). Исправлено патчером.
- `env_cubemap` нет — карта собрана в LDR, `buildcubemaps` не нужен (как и писал автор).

## Оптимизация в Hammer (руками — геометрию автоматически не трогаем)

Автоматически расставлять hint-браши нельзя безопасно: их плоскости зависят от реальной
геометрии. Вот нормальный воркфлоу под эту карту:

1. **Hint-браши** (`tools/toolshint`) — разрезать крупные визуальные зоны так, чтобы
   отсекались невидимые из текущей точки области:
   - концы кольцевой дороги и въезды в гетто (запад кольца);
   - мост через канал с обеих сторон;
   - дверные проёмы подъездов (`apt_entrance_*`, `ghetto_*_entrance`, `police_entrance_*`);
   - граница леса деревни (правый берег) — отсекает дальний бор от деревни.
   Правило: hint должен стоять там, где игрок физически не может увидеть обе стороны одновременно.
2. **Areaportal** (`func_areaportal`) — в проёмах подъездов и камер (`police_cells_door`, `cell_door_*`):
   интерьер участка/подъезда перестанет рендериться снаружи и наоборот. Для дверей с окном — `func_areaportalwindow`.
3. **Skip** (`tools/toolsskip`) — на наклонных крышах и скошенных гранях, где грани не нужны для VIS.
4. **Nodraw** — оставшиеся ~36 тысяч граней в основном видимые; вручную проходим Hammer'ом:
   выделите браш здания → «Apply Nodraw to Selected Faces» для граней, обращённых внутрь соседних брашей/под землю.
   Горячие точки: underside крыш, внутренние стены многоэтажки, задние стены гетто-рядов.
5. **Viscluster** (`func_viscluster`) — опционально в лестничных пролётах многоэтажки при большом онлайне.

После расстановки hint/areaportal полная компиляция (без `-fast`) обязательна:
`map\compile_map.bat`.

## Компиляция

```bat
rem полный релиз (медленный VVIS, верно для продакшена):
map\compile_map.bat

rem быстрый превью-прогон:
map\compile_map.bat "D:\Steam\steamapps\common\GarrysMod" fast
```

Скрипт сам кладёт `frp_detail.vbsp` в `garrysmod/` и `lights_extra.rad` как `rp_falls.rad`
рядом с картой, гоняет три стадии и копирует результат в `map/out/rp_falls.bsp`
(плюс он остаётся в `garrysmod/maps/`).

Ручной эквивалент:

```bat
cd "C:\Program Files (x86)\Steam\steamapps\common\GarrysMod\bin"
vbsp.exe -both    -game "..\garrysmod" "..\..\..\mapsrc\rp_falls.vmf"
vvis.exe          -game "..\garrysmod" rp_falls
vrad.exe -both -final -game "..\garrysmod" rp_falls
```

Проверка утечки — строка `Leak` в логе VBSP; Hammer покажет `pointfile` (.lin) с местом утечки.

После сборки в игре: `changelevel rp_falls`. Если позже добавите `env_cubemap` —
один раз `buildcubemaps` в консоли (и перезапуск карты).
