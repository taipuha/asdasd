-- =====================================================================
--  FALLS UI · тема и базовые хелперы
--  Единый дизайн-код всех клиентских модулей: тёмный индустриальный
--  минимализм, графит + приглушённый янтарь, Montserrat, радиусы 4-6px.
--  Никакого неона и кислотных градиентов.
-- =====================================================================

FALLS_UI = FALLS_UI or {}

local surface = surface
local draw = draw
local math = math
local string = string
local vgui = vgui

local S = math.Clamp(ScrH() / 1080, 0.8, 1.35)
FALLS_UI.Scale = S

-- ------------------------------------------------------------------ цвета
local C = {
    bg0        = Color(17, 18, 21, 255),    -- #111215 глубокий фон
    bg1        = Color(24, 26, 31, 242),    -- #181a1f панели
    bg1Solid   = Color(24, 26, 31, 255),
    bg2        = Color(33, 36, 43, 255),    -- #21242b карточки/кнопки
    bg3        = Color(43, 47, 57, 255),    -- hover
    bgInset    = Color(19, 20, 24, 255),    -- поля ввода, углубления
    line       = Color(58, 63, 74, 255),    -- тонкие разделители/обводка
    lineSoft   = Color(255, 255, 255, 16),
    textHi     = Color(232, 234, 240),
    textMid    = Color(154, 160, 173),
    textLow    = Color(98, 104, 117),
    accent     = Color(201, 151, 63),       -- приглушённый янтарь
    accentHi   = Color(216, 178, 106),
    accentDim  = Color(201, 151, 63, 38),
    ok         = Color(124, 152, 104),
    warn       = Color(201, 161, 63),
    danger     = Color(183, 84, 74),
    steel      = Color(120, 140, 160),
}
FALLS_UI.Colors = C

-- ------------------------------------------------------------------ шрифты
-- Файлы лежат в resource/fonts/ аддона и докачиваются сервером.
-- Если Montserrat у клиента нет — GMod подставит системный гротеск.
surface.CreateFont("Falls.Title",  { font = "Montserrat SemiBold", size = math.floor(27 * S), weight = 600, antialias = true })
surface.CreateFont("Falls.Heading", { font = "Montserrat SemiBold", size = math.floor(19 * S), weight = 600, antialias = true })
surface.CreateFont("Falls.BodyB",  { font = "Montserrat SemiBold", size = math.floor(15 * S), weight = 600, antialias = true })
surface.CreateFont("Falls.Body",   { font = "Montserrat Medium",   size = math.floor(15 * S), weight = 500, antialias = true })
surface.CreateFont("Falls.Small",  { font = "Montserrat Medium",   size = math.floor(13 * S), weight = 500, antialias = true })
surface.CreateFont("Falls.Tiny",   { font = "Montserrat Medium",   size = math.floor(11 * S), weight = 500, antialias = true })
surface.CreateFont("Falls.Num",    { font = "Montserrat SemiBold", size = math.floor(21 * S), weight = 600, antialias = true })
surface.CreateFont("Falls.Mono",   { font = "Consolas",            size = math.floor(14 * S), weight = 500, antialias = true })

-- Шрифты для 3D2D (рендер в увеличенном пространстве с малым scale)
surface.CreateFont("Falls.TagName",  { font = "Montserrat SemiBold", size = 46, weight = 600, antialias = true })
surface.CreateFont("Falls.TagJob",   { font = "Montserrat Medium",   size = 32, weight = 500, antialias = true })
surface.CreateFont("Falls.TagSmall", { font = "Montserrat Medium",   size = 30, weight = 500, antialias = true })

-- ------------------------------------------------------------------ графика
function FALLS_UI.Box(x, y, w, h, col, radius)
    draw.RoundedBox(radius or 4, x, y, w, h, col)
end

function FALLS_UI.BoxOutline(x, y, w, h, col)
    surface.SetDrawColor(col)
    surface.DrawOutlinedRect(x, y, w, h)
end

function FALLS_UI.Text(text, font, x, y, col, alignX, alignY)
    draw.SimpleText(text, font, x, y, col, alignX or TEXT_ALIGN_LEFT, alignY or TEXT_ALIGN_TOP)
end

-- Плавное приближение значения (вызывать из Think, не из Paint)
function FALLS_UI.Approach(cur, target, speed, dt)
    return math.Approach(cur, target, speed * (dt or FrameTime()))
end

function FALLS_UI.LerpColor(c1, c2, t)
    t = math.Clamp(t, 0, 1)
    return Color(
        c1.r + (c2.r - c1.r) * t,
        c1.g + (c2.g - c1.g) * t,
        c1.b + (c2.b - c1.b) * t,
        (c1.a or 255) + ((c2.a or 255) - (c1.a or 255)) * t)
end

function FALLS_UI.HealthColor(frac)
    frac = math.Clamp(frac, 0, 1)
    if frac < 0.35 then
        return FALLS_UI.LerpColor(C.danger, C.warn, frac / 0.35)
    end
    return FALLS_UI.LerpColor(C.warn, C.ok, (frac - 0.35) / 0.65)
end

-- Полоса значения: фон + заливка + тонкая рамка
function FALLS_UI.Bar(x, y, w, h, frac, col)
    frac = math.Clamp(frac, 0, 1)
    draw.RoundedBox(2, x, y, w, h, C.bgInset)
    if frac > 0.005 then
        draw.RoundedBox(2, x, y, math.max(3, w * frac), h, col)
    end
    surface.SetDrawColor(C.lineSoft)
    surface.DrawOutlinedRect(x, y, w, h)
end

-- ------------------------------------------------------------------ звук
local lastClick = 0
function FALLS_UI.ClickSound()
    local t = CurTime()
    if t - lastClick < 0.05 then return end
    lastClick = t
    surface.PlaySound("ui/buttonclickrelease.wav")
end

function FALLS_UI.HoverSound()
    local t = CurTime()
    if t - lastClick < 0.12 then return end
    lastClick = t
    surface.PlaySound("ui/buttonrollover.wav")
end

-- ------------------------------------------------------------------ данные
function FALLS_UI.DarkRPVar(ply, key)
    if not IsValid(ply) or not ply.getDarkRPVar then return nil end
    local ok, v = pcall(function() return ply:getDarkRPVar(key) end)
    if ok then return v end
    return nil
end

function FALLS_UI.TeamInfo(ply)
    if not IsValid(ply) or not RPExtraTeams then return nil end
    return RPExtraTeams[ply:Team()]
end

function FALLS_UI.TeamName(ply)
    local info = FALLS_UI.TeamInfo(ply)
    if info and info.name then return info.name end
    if RPExtraTeamNames and RPExtraTeamNames[ply:Team()] then
        return RPExtraTeamNames[ply:Team()]
    end
    return "—"
end

function FALLS_UI.TeamColor(ply)
    local info = FALLS_UI.TeamInfo(ply)
    if info and info.color then return info.color end
    return C.textMid
end

function FALLS_UI.IsAllowed(allowed, teamIdx)
    if allowed == nil then return true end
    if isnumber(allowed) then return allowed == teamIdx end
    if istable(allowed) then
        for _, t in ipairs(allowed) do
            if t == teamIdx then return true end
        end
    end
    return false
end

function FALLS_UI.IsWanted(ply)
    if ply.isWanted then
        local ok, v = pcall(function() return ply:isWanted() end)
        if ok then return v end
    end
    return ply:GetNWBool("DarkRP_Wanted", false)
end

function FALLS_UI.IsArrested(ply)
    if ply.isArrested then
        local ok, v = pcall(function() return ply:isArrested() end)
        if ok then return v end
    end
    return ply:GetNW2Bool("FallsArrested", false)
end

function FALLS_UI.FormatMoney(n)
    n = math.floor(tonumber(n) or 0)
    local sign = ""
    if n < 0 then
        sign = "-"
        n = -n
    end
    local s = string.format("%d", n)
    local out = ""
    while #s > 3 do
        out = " " .. string.sub(s, -3) .. out
        s = string.sub(s, 1, #s - 3)
    end
    return sign .. s .. out .. " $"
end

function FALLS_UI.FormatNumber(n)
    n = math.floor(tonumber(n) or 0)
    local s = string.format("%d", n)
    local out = ""
    while #s > 3 do
        out = " " .. string.sub(s, -3) .. out
        s = string.sub(s, 1, #s - 3)
    end
    return s .. out
end

-- ------------------------------------------------------------------ виджеты
-- Кнопка в фирменном стиле. Обработчик вешается так:
--   local btn = FALLS_UI.CreateButton(parent, "Купить")
--   btn.FallsOnClick = function(self) ... end
function FALLS_UI.CreateButton(parent, text)
    local btn = vgui.Create("DButton", parent)
    btn:SetText("")
    btn.FallsText = text
    btn.FallsDanger = false

    btn.Paint = function(self, w, h)
        local disabled = self:GetDisabled()
        local hovered = self:IsHovered() and not disabled
        local col = C.bg2
        if self.FallsDanger then
            col = hovered and Color(120, 54, 48, 255) or Color(88, 44, 40, 255)
        elseif hovered then
            col = C.bg3
        end
        draw.RoundedBox(4, 0, 0, w, h, col)
        if hovered and not self.FallsDanger then
            surface.SetDrawColor(C.accent)
            surface.DrawRect(0, h - 2, w, 2)
        end
        local tcol = C.textHi
        if disabled then tcol = C.textLow end
        draw.SimpleText(self.FallsText or "", "Falls.BodyB", w / 2, h / 2, tcol,
            TEXT_ALIGN_CENTER, TEXT_ALIGN_CENTER)
    end

    btn.DoClick = function(self)
        FALLS_UI.ClickSound()
        if self.FallsOnClick then self.FallsOnClick(self) end
    end

    return btn
end

-- Тонкий фирменный скроллбар для DScrollPanel
function FALLS_UI.StyleScroll(panel)
    local vbar = panel.VBar
    if not vbar then return end
    vbar:SetWide(8)
    vbar.Paint = function(self, w, h)
        draw.RoundedBox(2, 2, 0, w - 4, h, C.bgInset)
    end
    vbar.btnUp:SetVisible(false)
    vbar.btnDown:SetVisible(false)
    vbar.btnGrip.Paint = function(self, w, h)
        local col = self:IsHovered() and C.accent or C.line
        draw.RoundedBox(2, 0, 0, w, h, col)
    end
end

-- Горизонтальная строка-разделитель с подписью (заголовки секций)
function FALLS_UI.SectionTitle(parent, text)
    local p = vgui.Create("DPanel", parent)
    p.Paint = function(self, w, h)
        draw.SimpleText(string.upper(text), "Falls.Tiny", 2, h / 2, C.textLow,
            TEXT_ALIGN_LEFT, TEXT_ALIGN_CENTER)
        local tw = surface.GetTextSize(string.upper(text))
        surface.SetDrawColor(C.lineSoft)
        surface.DrawLine(tw + 12, h / 2, w, h / 2)
    end
    return p
end
