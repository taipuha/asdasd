-- ============================================================================
--  ODRP Clean FPS -- клиентский автозапуск
--  Делает три вещи:
--    1) применяет набор ConVar из autoexec (на случай, если конфиг не подхватился);
--    2) после загрузки карты перечитывает материалы, чтобы override-ы из
--       garrysmod/addons/odrp_clean_fps/materials/ вступили в силу;
--    3) печатает в чат краткий отчёт.
--
--  Это обычный clientside-файл. Он не выполняется на сервере, не читает память
--  процесса, не перехватывает сетевой трафик и не взаимодействует с античитом.
-- ============================================================================

if SERVER then return end

local TAG = "[ODRP Clean FPS]"

local CVARS = {
    -- многопоточность
    { "mat_queue_mode", "2" },
    { "gmod_mcore_test", "1" },
    -- текстуры
    { "mat_picmip", "2" },
    { "mat_specular", "0" },
    { "mat_bumpmap", "0" },
    { "mat_parallaxmap", "0" },
    { "mat_reducefillrate", "1" },
    { "mat_hdr_level", "0" },
    { "mat_filtertextures", "0" },
    { "mat_filterlightmaps", "0" },
    { "mat_trilinear", "0" },
    { "mat_mipmaptextures", "1" },
    -- тени
    { "mat_shadowstate", "0" },
    { "r_shadowmaxrendered", "0" },
    { "r_shadowrendertotexture", "0" },
    { "r_shadows", "0" },
    { "nb_shadow_dist", "0" },
    { "r_flashlightmodels", "0" },
    { "r_dynamic", "0" },
    { "r_3dsky", "0" },
    { "r_radiosity", "0" },
    -- детализация
    { "r_drawdetailprops", "0" },
    { "cl_detaildist", "0" },
    { "cl_detailfade", "0" },
    { "cl_phys_props_enable", "0" },
    { "cl_phys_props_max", "0" },
    { "props_break_max_pieces", "0" },
    { "r_drawmodeldecals", "0" },
    { "r_decals", "1" },
    { "mp_decals", "1" },
    -- верёвки
    { "r_drawropes", "0" },
    { "rope_wind_dist", "0" },
    { "rope_shake", "0" },
    { "rope_collide", "0" },
    { "rope_subdiv", "0" },
    { "rope_smooth", "0" },
    -- модели
    { "r_lod", "2" },
    { "r_rootlod", "2" },
    { "r_maxdlight", "0" },
    { "r_maxmodeldecal", "0" },
    { "r_flex", "0" },
    { "r_teeth", "0" },
    { "r_eyes", "0" },
    -- постобработка
    { "mat_motion_blur_enabled", "0" },
    { "mat_bloomscale", "0" },
    { "mat_colorcorrection", "0" },
    { "mat_depth_of_field", "0" },
    -- служебное
    { "fps_max", "0" },
    { "host_framerate", "0" },
    { "cl_showhelp", "0" },
    { "cl_disablehtmlmotd", "1" },
}

local function ApplyCvars()
    for _, c in ipairs(CVARS) do
        local cur = GetConVarString(c[1])
        if cur ~= c[2] then
            RunConsoleCommand(c[1], c[2])
        end
    end
end

local function ReloadMaterials()
    -- перечитываем только VMT/VTF с диска, кэш движка обновится
    RunConsoleCommand("mat_reloadallmaterials")
end

hook.Add("Initialize", "ODRPCleanFPS_Init", function()
    timer.Simple(2, function()
        ApplyCvars()
        chat.AddText(Color(120, 200, 140), TAG,
            Color(255, 255, 255), " настройки применены (только клиент).")
    end)
end)

hook.Add("InitPostEntity", "ODRPCleanFPS_Mats", function()
    timer.Simple(1, function()
        ReloadMaterials()
        chat.AddText(Color(120, 200, 140), TAG,
            Color(255, 255, 255), " материалы перечитаны, override активен.")
    end)
end)

-- Ручное переключение override без перезахода (для сравнения "до/после")
concommand.Add("odrp_clean_fps_reload", function()
    ReloadMaterials()
    chat.AddText(Color(120, 200, 140), TAG, Color(255, 255, 255), " mat_reloadallmaterials")
end, nil, "Перечитать материалы и применить override ODRP Clean FPS")

concommand.Add("odrp_clean_fps_status", function()
    local parts = {
        "mat_queue_mode=" .. GetConVarString("mat_queue_mode"),
        "mat_picmip=" .. GetConVarString("mat_picmip"),
        "mat_specular=" .. GetConVarString("mat_specular"),
        "r_drawdetailprops=" .. GetConVarString("r_drawdetailprops"),
        "mat_shadowstate=" .. GetConVarString("mat_shadowstate"),
    }
    chat.AddText(Color(120, 200, 140), TAG, Color(255, 255, 255), " " .. table.concat(parts, "  "))
end, nil, "Показать текущие настройки ODRP Clean FPS")
