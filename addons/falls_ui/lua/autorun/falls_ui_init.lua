-- =====================================================================
--  FALLS UI — загрузчик аддона
--  Порядок: сервер раздаёт файлы и шрифты, серверная логика дверей
--  и покупок F4; клиент подключает только свои модули.
-- =====================================================================

local CLIENT_FILES = {
    "cl_theme.lua",
    "cl_hud.lua",
    "cl_nametags.lua",
    "cl_doors.lua",
    "cl_scoreboard.lua",
    "cl_f4.lua",
}

local FONTS = {
    "Montserrat-Regular.ttf",
    "Montserrat-Medium.ttf",
    "Montserrat-SemiBold.ttf",
    "Montserrat-Bold.ttf",
}

if SERVER then
    for _, name in ipairs(CLIENT_FILES) do
        AddCSLuaFile("falls_ui/" .. name)
    end
    for _, font in ipairs(FONTS) do
        resource.AddFile("resource/fonts/" .. font)
    end

    include("falls_ui/sv_doors.lua")
    include("falls_ui/sv_f4.lua")
else
    CreateConVar("falls_ui_hud", "1", { FCVAR_ARCHIVE }, "HUD FALLS UI (1 — вкл)")
    CreateConVar("falls_ui_nametags", "1", { FCVAR_ARCHIVE }, "Неймтеги над игроками (1 — вкл)")
    CreateConVar("falls_ui_doors", "1", { FCVAR_ARCHIVE }, "3D2D таблички дверей (1 — вкл)")

    for _, name in ipairs(CLIENT_FILES) do
        include("falls_ui/" .. name)
    end
end
