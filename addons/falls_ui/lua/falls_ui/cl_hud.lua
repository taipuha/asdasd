-- =====================================================================
--  FALLS UI · HUD
--  Принцип: вся логика — в Think (кэш состояния), HUDPaint только рисует.
-- =====================================================================

local surface = surface
local draw = draw
local math = math
local string = string

local FALLS_UI = FALLS_UI
local C = FALLS_UI.Colors
local S = FALLS_UI.Scale

-- Кэш состояния игрока: обновляется в Think, читается в Paint.
local st = {
    alive = false,
    hp = 100, hpShow = 100,
    armor = 0, armorShow = 0,
    money = 0, salary = 0,
    energy = nil,
    name = "", job = "", jobColor = C.textMid,
    speaking = false,
    cuffed = false,
    arrested = false,
    arrestTime = 0,
    clip = -1, reserve = 0, ammo = nil, reloading = false,
}

local cvHud = nil

hook.Add("InitPostEntity", "FallsUI.HUDInit", function()
    cvHud = GetConVar("falls_ui_hud")
end)

hook.Add("Think", "FallsUI.HUDThink", function()
    local ply = LocalPlayer()
    if not IsValid(ply) then return end

    st.alive = ply:Alive()
    if not st.alive then
        st.hpShow = 0
        st.armorShow = 0
        return
    end

    st.hp = ply:Health()
    st.armor = ply:Armor()
    st.hpShow = FALLS_UI.Approach(st.hpShow, st.hp, 240)
    st.armorShow = FALLS_UI.Approach(st.armorShow, st.armor, 180)

    st.money = tonumber(FALLS_UI.DarkRPVar(ply, "money")) or 0
    st.salary = tonumber(FALLS_UI.DarkRPVar(ply, "salary")) or 0

    local energy = FALLS_UI.DarkRPVar(ply, "Energy")
    st.energy = isnumber(energy) and energy or nil

    st.name = ply:Nick()
    st.job = FALLS_UI.TeamName(ply)
    st.jobColor = FALLS_UI.TeamColor(ply)
    st.speaking = ply:IsSpeaking()
    st.cuffed = ply:GetNW2Bool("FallsCuffed", false)
    st.arrested = FALLS_UI.IsArrested(ply)
    st.arrestTime = tonumber(FALLS_UI.DarkRPVar(ply, "ArrestedTime")) or 0

    local wep = ply:GetActiveWeapon()
    st.clip = -1
    st.ammo = nil
    st.reloading = false
    if IsValid(wep) and wep.Primary and wep.Primary.Ammo and wep.Primary.Ammo ~= "" then
        local clip = wep:Clip1()
        if clip ~= nil and clip >= 0 then
            st.clip = clip
            st.ammo = wep.Primary.Ammo
            st.reserve = ply:GetAmmoCount(wep.Primary.Ammo)
            st.reloading = wep:GetNW2Bool("FallsReloading", false)
        end
    end
end)

-- Прячем дефолтные блоки DarkRP/Valve, которые заменяет наш HUD.
local HIDE = {
    CHudHealth = true,
    CHudBattery = true,
    CHudAmmo = true,
    CHudSecondaryAmmo = true,
    DarkRP_LocalPlayerHUD = true,
    DarkRP_MoneyDisplay = true,
    DarkRP_Agenda = true,
}

hook.Add("HUDShouldDraw", "FallsUI.HUDShouldDraw", function(name)
    if HIDE[name] then return false end
end)

local function alphaCol(c, a)
    return Color(c.r, c.g, c.b, math.Clamp(a, 0, 255))
end

hook.Add("HUDPaint", "FallsUI.HUDPaint", function()
    if cvHud and not cvHud:GetBool() then return end
    if not st.alive then return end

    local scrW, scrH = ScrW(), ScrH()

    -- Красная рамка при низком здоровье (пульс от кэшированного HP)
    if st.hp > 0 and st.hp < 35 then
        local frac = st.hp / 35
        local pulse = 46 + math.sin(CurTime() * 4.2) * 22
        local a = math.Clamp((1 - frac) * pulse + 26, 0, 110)
        surface.SetDrawColor(alphaCol(C.danger, a))
        surface.DrawOutlinedRect(2, 2, scrW - 4, scrH - 4)
        surface.SetDrawColor(alphaCol(C.danger, a * 0.45))
        surface.DrawOutlinedRect(7, 7, scrW - 14, scrH - 14)
    end

    -- Баннеры состояния над панелью
    local bannerY = scrH - 178 * S
    if st.cuffed then
        local bw = 270 * S
        FALLS_UI.Box(scrW / 2 - bw / 2, bannerY, bw, 42 * S, Color(74, 36, 32, 235), 5)
        FALLS_UI.Text("ВЫ В НАРУЧНИКАХ", "Falls.BodyB", scrW / 2, bannerY + 9 * S, C.textHi,
            TEXT_ALIGN_CENTER, TEXT_ALIGN_TOP)
        FALLS_UI.Text("Не сопротивляйтесь конвою", "Falls.Tiny", scrW / 2, bannerY + 27 * S, C.textMid,
            TEXT_ALIGN_CENTER, TEXT_ALIGN_TOP)
    elseif st.arrested then
        local bw = 270 * S
        FALLS_UI.Box(scrW / 2 - bw / 2, bannerY, bw, 42 * S, Color(52, 44, 24, 235), 5)
        local label = "ПОД АРЕСТОМ"
        if st.arrestTime > 0 then
            label = "ПОД АРЕСТОМ · " .. math.ceil(st.arrestTime) .. " СЕК"
        end
        FALLS_UI.Text(label, "Falls.BodyB", scrW / 2, bannerY + 9 * S, C.accentHi,
            TEXT_ALIGN_CENTER, TEXT_ALIGN_TOP)
        FALLS_UI.Text("Оставайтесь в камере", "Falls.Tiny", scrW / 2, bannerY + 27 * S, C.textMid,
            TEXT_ALIGN_CENTER, TEXT_ALIGN_TOP)
    end

    -- Главная панель: имя/профессия, деньги, здоровье, броня, голод
    local pw = 302 * S
    local ph = 100 * S
    if st.energy ~= nil then ph = ph + 26 * S end
    local px = 18 * S
    local py = scrH - ph - 18 * S

    FALLS_UI.Box(px, py, pw, ph, Color(C.bg1.r, C.bg1.g, C.bg1.b, 228), 6)
    surface.SetDrawColor(C.accent)
    surface.DrawRect(px, py + 8 * S, 3, ph - 16 * S)
    surface.SetDrawColor(C.lineSoft)
    surface.DrawOutlinedRect(px, py, pw, ph)

    -- Индикатор голосового чата
    if st.speaking then
        surface.SetDrawColor(C.accent)
        surface.DrawCircle(px + pw - 16 * S, py + 16 * S, 4 * S, C.accent)
        FALLS_UI.Text("МИК", "Falls.Tiny", px + pw - 26 * S, py + 16 * S, C.textMid,
            TEXT_ALIGN_RIGHT, TEXT_ALIGN_CENTER)
    end

    -- Имя и профессия
    FALLS_UI.Text(st.name, "Falls.BodyB", px + 14 * S, py + 7 * S, C.textHi,
        TEXT_ALIGN_LEFT, TEXT_ALIGN_TOP)
    surface.SetDrawColor(st.jobColor)
    surface.DrawCircle(px + 18 * S, py + 33 * S, 4 * S, st.jobColor)
    FALLS_UI.Text(st.job, "Falls.Small", px + 27 * S, py + 26 * S, st.jobColor,
        TEXT_ALIGN_LEFT, TEXT_ALIGN_TOP)

    -- Деньги и зарплата (правый блок)
    FALLS_UI.Text(FALLS_UI.FormatMoney(st.money), "Falls.Num", px + pw - 14 * S, py + 6 * S,
        C.accentHi, TEXT_ALIGN_RIGHT, TEXT_ALIGN_TOP)
    if st.salary > 0 then
        FALLS_UI.Text("+" .. FALLS_UI.FormatNumber(st.salary) .. " $ зарплата", "Falls.Tiny",
            px + pw - 14 * S, py + 33 * S, C.textMid, TEXT_ALIGN_RIGHT, TEXT_ALIGN_TOP)
    end

    local rowY = py + 48 * S
    local barW = pw - 28 * S
    local barH = 6 * S

    FALLS_UI.Text("ЗДОРОВЬЕ", "Falls.Tiny", px + 14 * S, rowY, C.textLow,
        TEXT_ALIGN_LEFT, TEXT_ALIGN_TOP)
    FALLS_UI.Text(string.format("%d", math.max(0, st.hp)), "Falls.Small", px + pw - 14 * S, rowY - 1 * S,
        C.textHi, TEXT_ALIGN_RIGHT, TEXT_ALIGN_TOP)
    FALLS_UI.Bar(px + 14 * S, rowY + 13 * S, barW, barH, st.hpShow / 100,
        FALLS_UI.HealthColor(st.hpShow / 100))

    rowY = rowY + 26 * S
    if st.armor > 0 or st.armorShow > 0.5 then
        FALLS_UI.Text("БРОНЯ", "Falls.Tiny", px + 14 * S, rowY, C.textLow,
            TEXT_ALIGN_LEFT, TEXT_ALIGN_TOP)
        FALLS_UI.Text(string.format("%d", math.max(0, st.armor)), "Falls.Small",
            px + pw - 14 * S, rowY - 1 * S, C.textHi, TEXT_ALIGN_RIGHT, TEXT_ALIGN_TOP)
        FALLS_UI.Bar(px + 14 * S, rowY + 13 * S, barW, barH, st.armorShow / 100, C.steel)
    end

    if st.energy ~= nil then
        local ey = py + ph - 30 * S
        FALLS_UI.Text("ЭНЕРГИЯ", "Falls.Tiny", px + 14 * S, ey, C.textLow,
            TEXT_ALIGN_LEFT, TEXT_ALIGN_TOP)
        FALLS_UI.Text(string.format("%d%%", math.Clamp(math.floor(st.energy), 0, 100)), "Falls.Small",
            px + pw - 14 * S, ey - 1 * S, C.textHi, TEXT_ALIGN_RIGHT, TEXT_ALIGN_TOP)
        FALLS_UI.Bar(px + 14 * S, ey + 13 * S, barW, barH, st.energy / 100, C.warn)
    end

    -- Патроны: общий блок для любого оружия (стволы FALLS рисуют только прицел)
    if st.clip >= 0 then
        local aw = 176 * S
        local ah = 52 * S
        local ax = scrW - aw - 18 * S
        local ay = scrH - ah - 18 * S
        FALLS_UI.Box(ax, ay, aw, ah, Color(C.bg1.r, C.bg1.g, C.bg1.b, 228), 6)
        surface.SetDrawColor(C.lineSoft)
        surface.DrawOutlinedRect(ax, ay, aw, ah)

        FALLS_UI.Text(string.upper(st.ammo or ""), "Falls.Tiny", ax + 12 * S, ay + 8 * S,
            C.textLow, TEXT_ALIGN_LEFT, TEXT_ALIGN_TOP)
        if st.reloading then
            FALLS_UI.Text("ПЕРЕЗАРЯДКА", "Falls.Tiny", ax + aw - 12 * S, ay + 8 * S,
                C.accentHi, TEXT_ALIGN_RIGHT, TEXT_ALIGN_TOP)
        end

        local clipTxt = string.format("%d", st.clip)
        local resTxt = " / " .. st.reserve
        surface.SetFont("Falls.Num")
        local clipW = surface.GetTextSize(clipTxt)
        surface.SetFont("Falls.Small")
        local resW = surface.GetTextSize(resTxt)
        local totalW = clipW + resW
        local bx = ax + aw - 12 * S - totalW
        FALLS_UI.Text(clipTxt, "Falls.Num", bx, ay + 20 * S,
            st.clip == 0 and C.danger or C.textHi, TEXT_ALIGN_LEFT, TEXT_ALIGN_TOP)
        FALLS_UI.Text(resTxt, "Falls.Small", bx + clipW, ay + 28 * S, C.textMid,
            TEXT_ALIGN_LEFT, TEXT_ALIGN_TOP)
    end
end)
