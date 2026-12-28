-- =====================================================================
--  FALLS UI · 3D2D неймеи volumes над игроками
--  Данные о чужих игроках кэшируются таймером (0.25 c), рендер — только
--  отрисовка: имя, профессия цветом команды, полоса HP при ранении,
--  статусы «наручники / арест / розыск». Затухание по дистанции.
-- =====================================================================

local cam = cam
local math = math
local string = string

local FALLS_UI = FALLS_UI
local C = FALLS_UI.Colors

local MAX_DIST = 760
local FULL_DIST = 520

-- Кэш: [EntIndex] = {name, job, jobColor, cuffed, arrested, wanted}
local cache = {}

local function rebuildCache()
    table.Empty(cache)
    for _, ply in ipairs(player.GetAll()) do
        cache[ply:EntIndex()] = {
            name = ply:Nick(),
            job = FALLS_UI.TeamName(ply),
            jobColor = FALLS_UI.TeamColor(ply),
            cuffed = ply:GetNW2Bool("FallsCuffed", false),
            arrested = FALLS_UI.IsArrested(ply),
            wanted = FALLS_UI.IsWanted(ply),
        }
    end
end

timer.Create("FallsUI.NametagsCache", 0.25, 0, rebuildCache)
rebuildCache()

local function colA(c, a)
    return Color(c.r, c.g, c.b, math.Clamp(a * ((c.a or 255) / 255), 0, 255))
end

local cvTags = nil
hook.Add("InitPostEntity", "FallsUI.NametagsInit", function()
    cvTags = GetConVar("falls_ui_nametags")
end)

hook.Add("PostDrawTranslucentRenderables", "FallsUI.Nametags", function()
    if cvTags and not cvTags:GetBool() then return end

    local lp = LocalPlayer()
    if not IsValid(lp) or not lp:Alive() then return end

    local eyeAng = lp:EyeAngles()
    local camAng = Angle(0, eyeAng.yaw + 180, 0)
    local lpPos = lp:GetPos()

    for _, ply in ipairs(player.GetAll()) do
        if ply ~= lp and ply:Alive() then

        local info = cache[ply:EntIndex()]
        if info then

        local dist = lpPos:Distance(ply:GetPos())
        if dist <= MAX_DIST then

        local fade = math.Clamp(1 - (dist - FULL_DIST) / (MAX_DIST - FULL_DIST), 0, 1)
        local alpha = 255 * fade
        if alpha >= 8 then

        local pos = ply:EyePos() + Vector(0, 0, 30)
        local hp = ply:Health()
        local showHp = hp < 100

        cam.Start3D2D(pos, camAng, 0.16)

        local y = -58
        -- Профессия (цвет команды)
        draw.SimpleText(info.job, "Falls.TagJob", 0, y, colA(info.jobColor, alpha),
            TEXT_ALIGN_CENTER, TEXT_ALIGN_TOP)
        y = y + 36
        -- Имя с мягкой тенью для читаемости на светлом фоне
        draw.SimpleText(info.name, "Falls.TagName", 2, y + 2, colA(C.bg0, alpha * 0.65),
            TEXT_ALIGN_CENTER, TEXT_ALIGN_TOP)
        draw.SimpleText(info.name, "Falls.TagName", 0, y, colA(C.textHi, alpha),
            TEXT_ALIGN_CENTER, TEXT_ALIGN_TOP)
        y = y + 52

        -- Полоса здоровья только если ранен
        if showHp then
            local bw, bh = 190, 10
            surface.SetDrawColor(colA(C.bg0, alpha * 0.72))
            surface.DrawRect(-bw / 2, y, bw, bh)
            surface.SetDrawColor(colA(FALLS_UI.HealthColor(hp / 100), alpha))
            surface.DrawRect(-bw / 2, y, bw * math.Clamp(hp / 100, 0, 1), bh)
            y = y + bh + 8
        end

        -- Статус одной строкой, приоритет: наручники > арест > розыск
        local status, statusCol = nil, nil
        if info.cuffed then
            status, statusCol = "В НАРУЧНИКАХ", C.danger
        elseif info.arrested then
            status, statusCol = "ПОД АРЕСТОМ", C.warn
        elseif info.wanted then
            status, statusCol = "В РОЗЫСКЕ", C.warn
        end
        if status then
            draw.SimpleText(status, "Falls.TagSmall", 0, y, colA(statusCol, alpha),
                TEXT_ALIGN_CENTER, TEXT_ALIGN_TOP)
        end

        cam.End3D2D()
        end
        end
        end
        end
    end
end)
