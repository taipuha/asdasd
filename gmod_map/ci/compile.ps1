$ErrorActionPreference = 'Continue'
$ws = $env:GITHUB_WORKSPACE
$out = "$ws\gmod_map\ci_out\build"
New-Item -ItemType Directory -Force $out, C:\gm\maps | Out-Null
$sdk = 'C:\sdkds'; $gmod = 'C:\gmodds'
Copy-Item C:\srctools\* "$sdk\bin\x64\" -Force
Copy-Item -Recurse -Force "$ws\gmod_map\map\materials" C:\gm\materials
Copy-Item "$ws\gmod_map\map\rp_zarechye_v1.vmf" C:\gm\maps\
$vpks = Get-ChildItem $gmod -Recurse -Filter *_dir.vpk | ? { $_.Name -match 'garrysmod|content_hl2|content_cstrike|hl2_misc|hl2_textures|fallbacks|platform' } | % { "`t`t`tgame+mod `"$($_.FullName -replace '_dir\.vpk$','.vpk' -replace '\\','/')`"" }
@"
"GameInfo"
{
	game "gmmap compile"
	FileSystem
	{
		SteamAppId 243750
		SearchPaths
		{
			game+mod+mod_write+default_write_path "|gameinfo_path|."
$($vpks -join "`n")
			game+mod "$($gmod -replace '\\','/')/garrysmod"
			game "$($gmod -replace '\\','/')/sourceengine"
			platform "$($sdk -replace '\\','/')/platform"
		}
	}
}
"@ | Set-Content -Encoding ascii C:\gm\gameinfo.txt
Get-Content C:\gm\gameinfo.txt
$map = 'C:\gm\maps\rp_zarechye_v1'
function Step($name, $exe, $argsList) {
  $t = Get-Date
  & "$sdk\bin\x64\$exe" @argsList *>&1 | Tee-Object "$out\$name.log" | Out-Null
  $code = $LASTEXITCODE
  "$name exit=$code seconds=$([int]((Get-Date)-$t).TotalSeconds)" | Tee-Object -Append "$out\steps.txt"
  Write-Host "::notice::$name exit=$code%0A$((Get-Content "$out\$name.log" | Select-Object -Last 25) -join '%0A')"
  if ($code -ne 0) { exit 1 }
}
Remove-Item "$out\steps.txt" -ErrorAction SilentlyContinue
Step vbsp vbsp.exe @('-game', 'C:\gm', $map)
if (Test-Path "$map.lin") { Write-Host '::error::LEAK'; Copy-Item "$map.lin" $out; exit 1 }
Step vvis vvis.exe @('-game', 'C:\gm', $map)
Step vrad vrad.exe @('-both', '-StaticPropLighting', '-game', 'C:\gm', $map)
Copy-Item "$map.bsp" $out -Force
python "$ws\gmod_map\ci\pack.py" "$out\rp_zarechye_v1.bsp" "$ws\gmod_map\map\materials" $gmod "$out\pack.json"
if ($LASTEXITCODE -ne 0) { exit 1 }
