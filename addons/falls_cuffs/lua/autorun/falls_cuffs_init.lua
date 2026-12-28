-- FALLS CUFFS — загрузчик. Сами SWEP лежат в lua/weapons/ и подключаются движком.
if SERVER then
    include("falls_cuffs/sv_cuffs.lua")
else
    include("falls_cuffs/cl_cuffpose.lua")
end
