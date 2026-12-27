# ODRP Clean FPS

Локальный клиентский пак оптимизации Garry's Mod для сервера ODRP (DarkRP).
Повышает FPS на слабом ПК за счёт отключения избыточных шейдерных эффектов и
снижения разрешения текстур.

**Не содержит:** X-Ray, прозрачных стен, Chams, `$selfillum`, удаления
пропов/дверей/заборов, правок хитбоксов и моделей (`.mdl/.vvd/.phy/.vtx`).
Только `.vmt`, `.vtf`, `.cfg`, `.lua`, `.json`.

## Установка

1. Скопировать `odrp_clean_fps/` в `garrysmod/addons/`.
2. Скопировать `cfg/autoexec_odrp_clean_fps.cfg` в `garrysmod/cfg/`.
3. Параметры запуска Garry's Mod:
   `+exec autoexec_odrp_clean_fps.cfg -novid -nojoy -console`
4. В игре: `odrp_clean_fps_status` (статус), `odrp_clean_fps_reload` (перечитать
   материалы), `net_graph 3` (замер FPS).

## Структура

| Путь | Назначение |
|---|---|
| `materials/odrp_clean/flat/` | 19 плоских цветов 64×64 (DXT1) + 4 hero-цвета 128×128 |
| `materials/odrp_clean/glass/` | матовое непрозрачное стекло 64/128 |
| `materials/odrp_clean/foliage/` | спрайт листвы DXT5 с бинарной альфой (`$alphatest`) |
| `materials/<ориг. путь>.vmt` | override материалов контент-пака и карты — **в комплекте отсутствуют**, генерируются по дампу (`mat_dumpmaterials`) |
| `cfg/autoexec_odrp_clean_fps.cfg` | клиентские квары рендера |
| `lua/autorun/client/cl_odrp_clean_fps.lua` | автоприменение кваров, перечитывание материалов |
| `tools/` | генераторы VTF/VMT (Python 3.11 + Pillow) |

## Генерация ассетов

```bash
python3 tools/make_flat_vtf.py            # полный набор flat/glass/foliage
python3 tools/make_overrides.py --list materials_dump.txt --out .
```

## Безопасность

Пак проходит чек-лист добросовестности (см. `docs` / основной документ):
нет `$selfillum`, нет `$envmap` на стенах, нет `$translucent` на несущих
поверхностях, нет `$ignorez`, нет правок моделей, нет бинарных файлов и
инжектов.
