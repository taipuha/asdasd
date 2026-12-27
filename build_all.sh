#!/usr/bin/env bash
# Полная пересборка всех паков FALLS RP из исходников (манифестов).
#   ./build_all.sh
# Требует: python3, numpy, Pillow. Опционально: pyvtflib (для сверки с VTFLib 1.3.2).
set -euo pipefail
cd "$(dirname "$0")"

PY=${PYTHON:-python3}
ADD=garrysmod/addons

echo "== 0. зависимости =="
$PY -c "import numpy, PIL" 2>/dev/null || pip install --break-system-packages -q numpy Pillow
$PY -c "import pyvtflib" 2>/dev/null || echo "   (pyvtflib не найден — эталонная сверка будет пропущена)"

echo "== 1. самопроверка конвейера =="
$PY -m reskin_tools.selftest

echo "== 2. сборка паков =="
$PY -m reskin_tools.build_pack reskin_tools/manifest.json           -o $ADD/falls_map_fps/materials     --report build/map_fps_report.json
$PY -m reskin_tools.build_pack reskin_tools/manifest_skins.json     -o $ADD/falls_skins/materials       --report build/skins_report.json
$PY -m reskin_tools.build_pack reskin_tools/manifest_transport.json -o $ADD/falls_transport/materials   --report build/transport_report.json

echo "== 3. приёмка =="
for a in falls_map_fps falls_skins falls_transport; do
  $PY -m reskin_tools.verify $ADD/$a/materials --json build/verify_$a.json
done

echo "== 4. архивы =="
mkdir -p dist
zip -qr dist/falls_fps_addons.zip $ADD/falls_map_fps $ADD/falls_skins $ADD/falls_transport
zip -qr dist/falls_fps_cfg.zip cfg

echo
echo "Готово. Аддоны: $ADD/falls_map_fps $ADD/falls_skins $ADD/falls_transport"
echo "Архивы: dist/falls_fps_addons.zip  dist/falls_fps_cfg.zip"
echo "Отчёты: build/*.json"
