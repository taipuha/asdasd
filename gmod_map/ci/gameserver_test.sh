#!/bin/bash
# Запускает BSP в настоящем выделенном сервере Garry's Mod и прогоняет Lua-тесты.
set -u
WS="$GITHUB_WORKSPACE"; G="$HOME/gmod"; OUT="$WS/gmod_map/ci_out/test"
mkdir -p "$OUT" "$G/garrysmod/maps" "$G/garrysmod/addons/zarechye_test/lua/autorun/server" "$G/garrysmod/data"
cp "$WS/gmod_map/ci_out/build/rp_zarechye_v1.bsp" "$G/garrysmod/maps/"
cp "$WS/gmod_map/test/lua/autorun/server/"*.lua "$G/garrysmod/addons/zarechye_test/lua/autorun/server/"
cp "$WS/gmod_map/addon/lua/autorun/server/"*.lua "$G/garrysmod/addons/zarechye_test/lua/autorun/server/"
cp "$WS/gmod_map/map/mapdata.json" "$G/garrysmod/data/zarechye_mapdata.json"
rm -f "$G/garrysmod/data/zarechye_test.json"
cd "$G"
export LD_LIBRARY_PATH="$G:$G/bin"
./srcds_linux -game garrysmod -console -insecure -nomaster +sv_lan 1 +sv_hibernate_think 1 -tickrate 33 +maxplayers 16 +gamemode sandbox +map rp_zarechye_v1 > "$OUT/server.log" 2>&1 < /dev/null &
PID=$!
for i in $(seq 1 150); do
  [ -f garrysmod/data/zarechye_test.json ] && break
  kill -0 $PID 2>/dev/null || break
  sleep 4
done
sleep 2; kill $PID 2>/dev/null
cp garrysmod/data/zarechye_test.json "$OUT/result.json" 2>/dev/null || echo "NO RESULT" > "$OUT/result.json"
echo "::notice::$(head -c 3000 "$OUT/result.json")"
echo "::notice::$(tail -n 40 "$OUT/server.log" | sed ':a;N;$!ba;s/\n/%0A/g')"
