#!/bin/bash
# Assemble /tmp/maprun runtime layout from built tools in /tmp/se/build.
# Usage: bash mkmaprun.sh [path-to-se-build]
set -e
B=${1:-/tmp/se/build}
R=/tmp/maprun
rm -rf "$R"
mkdir -p "$R/bin" "$R/maps" "$R/materials/tools" "$R/materials/skybox"
cp "$B/utils/vbsp/vbsp" "$B/utils/vvis/vvis" "$B/utils/vrad/vrad" "$R/"
cp "$B/tier0/libtier0.so" "$B/vstdlib/libvstdlib.so" "$B/filesystem/libfilesystem_stdio.so" \
   "$B/materialsystem/libmaterialsystem.so" "$B/materialsystem/shaderapiempty/libshaderapiempty.so" \
   "$B/materialsystem/stdshaders/libstdshader_dx9.so" "$R/"
cp "$B/materialsystem/libmaterialsystem.so" "$B/materialsystem/shaderapiempty/libshaderapiempty.so" \
   "$B/materialsystem/stdshaders/libstdshader_dx9.so" "$B/filesystem/libfilesystem_stdio.so" "$R/bin/"
SRC="$(dirname "$0")/.."   # darkrp_map/
cp "$SRC/fallsrp_diorama.vmf" "$R/maps/"
cp -r "$SRC/output/materials/fallsrp" "$R/materials/"
cat > "$R/gameinfo.txt" <<'EOF'
"GameInfo"
{
	"game"		"fallsrp_diorama"
	"title"		"fallsrp_diorama"
	"FileSystem"
	{
		"SteamAppId"	"240"
		"SearchPaths"
		{
			"game"	"|gameinfo_path|."
		}
	}
}
EOF
mkvmt() { printf '"LightmappedGeneric"\n{\n\t"$basetexture" "tools/%s"\n\t"%s" "1"\n}\n' "$1" "$2" > "$R/materials/tools/$1.vmt"; }
mkvmt toolsnodraw %compileNoDraw
mkvmt toolshint %compileHint
mkvmt toolsskip %compileSkip
mkvmt toolsskybox %compilesky
mkvmt toolsareaportal %compileNoDraw
printf '"Sky"\n{\n}\n' > "$R/materials/skybox/sky_day01_01.vmt"
mkdir -p "$R/materials/nature"
cat > "$R/materials/nature/water_coast01.vmt" <<'EOF'
"Water"
{
	"$abovewater" "1"
	"%compilewater" "1"
	"$bottommaterial" "nature/water_coast01_beneath"
	"$surfaceprop" "water"
}
EOF
cat > "$R/lights.rad" <<'EOF'
default 300
incandescent 200 255 190 0
fluorescent 180 220 255 0
fire 200 255 120 0
EOF
echo "maprun assembled at $R"
