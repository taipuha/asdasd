-- =====================================================================
--  FALLS UI · TAB Scoreboard
--  Группировка по категориям профессий, пинг/группа/статусы, действия
--  по ПКМ. Заменяет GM:ScoreboardShow/Hide (стандартный оверрайд GMod).
-- =====================================================================

local math = math
local string = string
local table = table

local FALLS_UI = FALLS_UI
local C = FALLS_UI.Colors
local S = FALLS_UI.Scale

local SB = { Panel = nil, LastBuild = 0 }

local GROUP_ORDER = { "Государственные", "Криминал", "Бизнес", "Гражданские" }

local function groupOf(ply)
    local info = FALLS_UI.TeamInfo(ply)
    local cat = info and info.category or nil
    for _, g in ipairs(GROUP_ORDER) do
        if cat == g then return g end
    end
    return "Гражданские"
end

local function statusOf(ply)
    if ply:GetNW2Bool("FallsCuffed", false) then return "НАРУЧНИКИ", C.danger end
    if FALLS_UI.IsArrested(ply) then return "АРЕСТ", C.warn end
    if FALLS_UI.IsWanted(ply) then return "РОЗЫСК", C.warn end
    if ply:IsMuted() then return "ЗАГЛУШЁН", C.textLow end
    return "", nil
end

local function menuItem(menu, text, fn)
    local opt = menu:AddOption(text, fn)
    opt:SetFont("Falls.Body")
    opt.Paint = function(self, w, h)
        if self:IsHovered() then
            draw.RoundedBox(3, 2, 1, w - 4, h - 2, C.bg3)
        end
        draw.SimpleText(text, "Falls.Body", 26, h / 2,
            self:IsHovered() and C.textHi or C.textMid,
            TEXT_ALIGN_LEFT, TEXT_ALIGN_CENTER)
    end
    return opt
end

local function openPlayerMenu(ply)
    if not IsValid(ply) then return end

    local menu = DermaMenu()
    menu.Paint = function(self, w, h)
        draw.RoundedBox(5, 0, 0, w, h, Color(C.bg1.r, C.bg1.g, C.bg1.b, 248))
        surface.SetDrawColor(C.lineSoft)
        surface.DrawOutlinedRect(0, 0, w, h)
    end

    menuItem(menu, "Профиль Steam", function()
        gui.OpenURL("https://steamcommunity.com/profiles/" .. ply:SteamID64())
    end)
    menuItem(menu, "Копировать SteamID", function()
        SetClipboardText(ply:SteamID())
        FALLS_UI.ClickSound()
    end)
    menuItem(menu, "Копировать SteamID64", function()
        SetClipboardText(ply:SteamID64())
        FALLS_UI.ClickSound()
    end)
    menu:AddSpacer()

    local muteText = ply:IsMuted() and "Снять заглушку" or "Заглушить"
    menuItem(menu, muteText, function()
        ply:SetMuted(not ply:IsMuted())
        FALLS_UI.ClickSound()
    end)

    menu:Open()
end

local function buildRow(parent, ply)
    local row = vgui.Create("DPanel", parent)
    row:Dock(TOP)
    row:SetTall(36 * S)
    row:DockMargin(0, 0, 0, 3 * S)
    row.Paint = function(self, w, h)
        draw.RoundedBox(4, 0, 0, w, h, self:IsHovered() and C.bg3 or C.bg2)
    end
    row.OnMousePressed = function(self, mcode)
        if mcode == MOUSE_RIGHT then
            openPlayerMenu(ply)
        end
    end

    local avatar = vgui.Create("AvatarImage", row)
    avatar:SetSize(28 * S, 28 * S)
    avatar:SetPos(4 * S, 4 * S)
    avatar:SetPlayer(ply, 32)

    local name = vgui.Create("DLabel", row)
    name:SetText(ply:Nick())
    name:SetFont("Falls.BodyB")
    name:SetTextColor(C.textHi)
    name:SetPos(40 * S, 0)
    name:SetTall(36 * S)
    name:SetWide(280 * S)
    name.PerformLayout = function(self)
        self:SetTall(36 * S)
    end

    local job = vgui.Create("DLabel", row)
    job:SetText(FALLS_UI.TeamName(ply))
    job:SetFont("Falls.Body")
    job:SetTextColor(FALLS_UI.TeamColor(ply))
    job:SetPos(330 * S, 0)
    job:SetTall(36 * S)
    job:SetWide(200 * S)

    local group = vgui.Create("DLabel", row)
    group:SetText(string.sub(ply:GetUserGroup() or "", 1, 18))
    group:SetFont("Falls.Small")
    group:SetTextColor(C.textLow)
    group:SetPos(540 * S, 0)
    group:SetTall(36 * S)
    group:SetWide(120 * S)

    local ping = vgui.Create("DLabel", row)
    ping:Dock(RIGHT)
    ping:DockMargin(0, 0, 12 * S, 0)
    ping:SetWide(90 * S)
    ping:SetTall(36 * S)
    ping:SetFont("Falls.Mono")
    ping:SetTextAlign(TEXT_ALIGN_RIGHT)
    local p = ply:Ping()
    ping:SetText(p >= 0 and (p .. " ms") or "—")
    ping:SetTextColor(p > 150 and C.danger or (p > 80 and C.warn or C.textMid))

    local statusTxt, statusCol = statusOf(ply)
    if statusTxt ~= "" then
        local st = vgui.Create("DLabel", row)
        st:Dock(RIGHT)
        st:DockMargin(0, 0, 14 * S, 0)
        st:SetWide(120 * S)
        st:SetTall(36 * S)
        st:SetFont("Falls.Tiny")
        st:SetTextAlign(TEXT_ALIGN_RIGHT)
        st:SetText(statusTxt)
        st:SetTextColor(statusCol)
    end

    return row
end

function SB.Build()
    if not IsValid(SB.Panel) then return end
    SB.LastBuild = CurTime()

    local body = SB.Panel.FallsBody
    body:Clear()
    SB.Panel.FallsCount:SetText("Игроков на сервере: " .. #player.GetAll())

    local buckets = {}
    for _, g in ipairs(GROUP_ORDER) do buckets[g] = {} end
    for _, ply in ipairs(player.GetAll()) do
        local g = groupOf(ply)
        buckets[g][#buckets[g] + 1] = ply
    end
    for _, g in ipairs(GROUP_ORDER) do
        table.sort(buckets[g], function(a, b)
            return string.lower(a:Nick()) < string.lower(b:Nick())
        end)
    end

    for _, g in ipairs(GROUP_ORDER) do
        local list = buckets[g]
        if #list > 0 then
            local title = FALLS_UI.SectionTitle(body, g .. " · " .. #list)
            title:Dock(TOP)
            title:SetTall(24 * S)
            title:DockMargin(2 * S, 8 * S, 2 * S, 4 * S)
            for _, ply in ipairs(list) do
                buildRow(body, ply)
            end
        end
    end
end

local function closeScoreboard()
    if IsValid(SB.Panel) then SB.Panel:Remove() end
    SB.Panel = nil
end

local function openScoreboard()
    closeScoreboard()

    local w = math.min(1020 * S, ScrW() - 40)
    local h = math.min(620 * S, ScrH() - 40)

    local frame = vgui.Create("DFrame")
    frame:SetSize(w, h)
    frame:Center()
    frame:SetTitle("")
    frame:SetDraggable(false)
    frame:MakePopup()
    frame.FallsOpenT = 0
    frame.Paint = function(self, pw, ph)
        draw.RoundedBox(6, 0, 0, pw, ph, C.bg1)
        surface.SetDrawColor(C.lineSoft)
        surface.DrawOutlinedRect(0, 0, pw, ph)
        surface.SetDrawColor(C.accent)
        surface.DrawRect(0, 0, pw, 3)
        surface.DrawLine(0, 52 * S, pw, 52 * S)
    end
    SB.Panel = frame

    local title = vgui.Create("DLabel", frame)
    title:SetText("Игроки")
    title:SetFont("Falls.Heading")
    title:SetTextColor(C.textHi)
    title:Dock(TOP)
    title:DockMargin(16 * S, 10 * S, 0, 0)
    title:SetTall(24 * S)

    local count = vgui.Create("DLabel", frame)
    count:SetFont("Falls.Small")
    count:SetTextColor(C.textLow)
    count:Dock(TOP)
    count:DockMargin(16 * S, 0, 0, 6 * S)
    count:SetTall(18 * S)
    frame.FallsCount = count

    local body = vgui.Create("DScrollPanel", frame)
    body:Dock(FILL)
    body:DockMargin(14 * S, 2 * S, 14 * S, 10 * S)
    FALLS_UI.StyleScroll(body)
    frame.FallsBody = body

    -- Анимация появления: альфа + лёгкий сдвиг (позиция считается от центра)
    local cx, cy = ScrW() / 2, ScrH() / 2
    frame.Think = function(self)
        if not IsValid(LocalPlayer()) then return end
        self.FallsOpenT = FALLS_UI.Approach(self.FallsOpenT or 0, 1, 5)
        local t = self.FallsOpenT or 0
        self:SetAlpha(180 + 75 * t)
        self:SetPos(cx - w / 2, cy - h / 2 + (1 - t) * 14)
        if CurTime() - SB.LastBuild > 2 then
            SB.Build()
        end
    end

    SB.Build()
end

-- Стандартный перехват TAB в GMod: Show вызывается нажатием, Hide — отпусканием.
GM.ScoreboardShow = function()
    openScoreboard()
    return true
end

GM.ScoreboardHide = function()
    closeScoreboard()
end
