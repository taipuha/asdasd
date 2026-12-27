FALLS RP — FPS-рескин карты (GMod DarkRP / ОДРП)
================================================

Что внутри
  materials/falls/*.vtf      17 процедурных текстур: 256 px (мелочь 128 px),
                             DXT1, alpha-only сетка — DXT5. Полная mip-цепочка
                             (256->1) + thumbnail 16x16. VTF 7.3.
  materials/<ориг. путь>.vmt 46 переопределений: LightmappedGeneric с
                             $basetexture на наш .vtf и сохранённым $surfaceprop.
  lua/autorun/client/falls_fps.lua
                             только диагностика: falls_fps_scan, falls_fps_stats.
                             Ничего не меняет сама.

Установка
  папку falls_map_fps -> garrysmod/addons/, затем в консоли:
      exec falls_fps_performance          (опционально, но именно она добивает FPS)
      falls_fps_scan
  Удаление папки возвращает оригинальные материалы карты — ничего не перезаписано.

Проверка
  python -m reskin_tools.verify garrysmod/addons/falls_map_fps/materials
  (17/17 .vtf и 46/46 .vmt, сверка с VTFLib 1.3.2 — ok)

Правила сервера
  Никакой прозрачности, никаких правок геометрии/скайбокса/вывесок.
  Подробно: docs/PRAVILA.md в репозитории сборки.

Точное покрытие своей карты
  python -m reskin_tools.scan_bsp  <твоя_карта>.bsp --json build/bsp_report.json
  python -m reskin_tools.autoname  build/bsp_report.json -o reskin_tools/manifest_map.json
  python -m reskin_tools.build_pack reskin_tools/manifest_map.json \
          -o garrysmod/addons/falls_map_fps/materials
