-- =====================================================================
--  FALLS UI · F4 меню
--  Вкладки: Профессии / Оружие / Предметы / Поставки. Поиск с фильтрацией
--  видимости (без пересборки списка), 3D-превью профессии с кастомным
--  вращением модели мышью и зумом колесом. Покупки/смена работы — net
--  на сервер (sv_f4), серверная логика ничего не доверяет клиенту.
-- =====================================================================

local math = math
local string = string
local table = table
local ipairs = ipairs
local pairs = pairs

local FALLS_UI = FALLS_UI
local C = FALLS_UI.Colors
local S = FALLS_UI.Scale

local F4 = {
    Frame = nil,
    Tab = "jobs",
    Cards = {},
    JobRows = {},
    TabButtons = {},
    Preview = nil,
    ModelPanel = nil,
    PreviewJob = nil,
}

local TABS = {
    { id = "jobs", label = "Профессии" },
    { id = "weapons", label = "Оружие" },
    { id = "entities", label = "Предметы" },
    { id = "shipments", label = "Поставки" },
}

local function countTeam(teamIdx)
    local n = 0
    for _, ply in ipairs(player.GetAll()) do
        if ply:Team() == teamIdx then n = n + 1 end
    end
    return n
end

local function customCheckPass(checkFn, ply)
    if not isfunction(checkFn) then return true end
    local ok, v = pcall(checkFn, ply)
    if ok then return v == true end
    return true
end

local function jobButtonState(teamIdx, job)
    local lp = LocalPlayer()
    if lp:Team() == teamIdx then return "Текущая", true end
    if job.admin and job.admin > 0 then
        if job.admin == 1 and not lp:IsAdmin() then return "Админ-работа", true end
        if job.admin >= 2 and not lp:IsSuperAdmin() then return "Админ-работа", true end
    end
    if job.max and job.max > 0 and countTeam(teamIdx) >= job.max then
        return "Нет мест", true
    end
    if job.vote then return "Голосовать", false end
    return "Выбрать", false
end

-- ------------------------------------------------------------------ 3D превью
local function makeModelPanel(parent)
    local mp = vgui.Create("DModelPanel", parent)
    mp:SetFOV(38)
    local state = { yaw = 35, pitch = 4, dist = 118, lastX = nil, lastY = nil }

    mp.LayoutEntity = function(self, ent)
        if not IsValid(ent) then return end
        ent:SetAngles(Angle(state.pitch, state.yaw, 0))
        self:SetCamPos(Vector(state.dist, 0, 46))
        self:SetLookAt(Vector(0, 0, 42))
    end

    -- Кастомное вращение: перетаскивание мышью внутри панели
    mp.Think = function(self)
        if self:IsHovered() and input.IsMouseDown(MOUSE_LEFT) then
            local mx, my = input.GetCursorPos()
            if state.lastX then
                state.yaw = state.yaw + (mx - state.lastX) * 0.55
                state.pitch = math.Clamp(state.pitch + (my - state.lastY) * 0.25, -16, 28)
            end
            state.lastX, state.lastY = mx, my
        else
            state.lastX, state.lastY = nil, nil
        end
    end

    mp.OnMouseWheeled = function(self, delta)
        state.dist = math.Clamp(state.dist - delta * 9, 82, 185)
    end

    mp.FallsReset = function()
        state.yaw, state.pitch, state.dist = 35, 4, 118
    end

    return mp
end

local function selectJobPreview(preview, teamIdx, job)
    F4.PreviewJob = { idx = teamIdx, job = job }
    local mdl = istable(job.model) and job.model[1] or job.model
    if isstring(mdl) and mdl ~= "" then
        F4.ModelPanel:SetModel(mdl)
    end
    F4.ModelPanel.FallsReset()

    preview.FallsPName:SetText(job.name or "?")
    preview.FallsPName:SetTextColor(job.color or C.textHi)
    preview.FallsPDesc:SetText(job.description or "")
    preview.FallsPSalary:SetText("Зарплата: " .. FALLS_UI.FormatMoney(job.salary or 0))
    local seats = (job.max and job.max > 0) and (countTeam(teamIdx) .. " / " .. job.max) or "без лимита"
    preview.FallsPSeats:SetText("Мест занято: " .. seats)

    local weps = "—"
    if istable(job.weapons) and #job.weapons > 0 then
        weps = table.concat(job.weapons, ", ")
    end
    preview.FallsPWeapons:SetText("Снаряжение: " .. weps)

    local label, disabled = jobButtonState(teamIdx, job)
    preview.FallsPButton.FallsText = label
    preview.FallsPButton:SetDisabled(disabled)
    preview.FallsPButton.FallsTeam = teamIdx
end

-- ------------------------------------------------------------------ карточки
local function attachSearch(panel, name)
    panel.FallsSearch = string.lower(name or "")
end

local function buildShopCard(grid, opts)
    -- opts: {name, model, price, priceSep, amount, allowed, customCheck, onBuy, buyLabel, lockText}
    local lp = LocalPlayer()
    local allowed = FALLS_UI.IsAllowed(opts.allowed, lp:Team())
        and customCheckPass(opts.customCheck, lp)

    local card = vgui.Create("DPanel", grid)
    card:SetSize(272 * S, 148 * S)
    card.Paint = function(self, w, h)
        draw.RoundedBox(5, 0, 0, w, h, self:IsHovered() and C.bg3 or C.bg2)
        surface.SetDrawColor(C.lineSoft)
        surface.DrawOutlinedRect(0, 0, w, h)
    end

    local icon = vgui.Create("SpawnIcon", card)
    icon:SetSize(62 * S, 62 * S)
    icon:SetPos(10 * S, 10 * S)
    if isstring(opts.model) and opts.model ~= "" then
        icon:SetModel(opts.model)
    end

    local name = vgui.Create("DLabel", card)
    name:SetText(opts.name or "?")
    name:SetFont("Falls.BodyB")
    name:SetTextColor(C.textHi)
    name:SetPos(82 * S, 10 * S)
    name:SetWide(272 * S - 94 * S)
    name:SetTall(38 * S)
    name:SetWrap(true)

    local info = vgui.Create("DLabel", card)
    local lines = {}
    if opts.price then lines[#lines + 1] = "Ящик: " .. FALLS_UI.FormatMoney(opts.price) end
    if opts.priceSep then lines[#lines + 1] = "Поштучно: " .. FALLS_UI.FormatMoney(opts.priceSep) end
    if opts.amount then lines[#lines + 1] = "В ящике: " .. opts.amount .. " шт" end
    if opts.extra then lines[#lines + 1] = opts.extra end
    info:SetText(table.concat(lines, "\n"))
    info:SetFont("Falls.Small")
    info:SetTextColor(C.textMid)
    info:SetPos(82 * S, 50 * S)
    info:SetWide(272 * S - 94 * S)
    info:SetTall(54 * S)

    local btn = FALLS_UI.CreateButton(card, allowed and (opts.buyLabel or "Купить") or (opts.lockText or "Недоступно"))
    btn:SetSize(124 * S, 30 * S)
    btn:SetPos(272 * S - 136 * S, 148 * S - 42 * S)
    btn:SetDisabled(not allowed)
    btn.FallsOnClick = opts.onBuy

    attachSearch(card, opts.name)
    F4.Cards[#F4.Cards + 1] = card
    grid:AddItem(card)
    return card
end

local function buildJobs(scroll)
    F4.JobRows = {}
    local list = vgui.Create("DPanel", scroll)
    list:Dock(TOP)
    list:SetTall(600) -- высота пересчитается в Think родителя; DPanel-трекер ниже
    list.Paint = function() end
    list.Think = function(self)
        -- Высота списка = сумма строк (DPanel в скролле сам не растёт)
        local hgt = 0
        for _, row in ipairs(F4.JobRows) do
            if row:IsVisible() then
                hgt = hgt + row:GetTall() + 6 * S
            end
        end
        if self:GetTall() ~= hgt and hgt > 0 then self:SetTall(hgt) end
    end
    F4.JobListPanel = list

    local lp = LocalPlayer()
    for teamIdx, job in ipairs(RPExtraTeams or {}) do
        local row = vgui.Create("DPanel", list)
        row:Dock(TOP)
        row:SetTall(76 * S)
        row:DockMargin(0, 0, 0, 6 * S)
        local isCurrent = lp:Team() == teamIdx
        row.Paint = function(self, w, h)
            draw.RoundedBox(5, 0, 0, w, h, (self:IsHovered() or isCurrent) and C.bg3 or C.bg2)
            surface.SetDrawColor(job.color or C.line)
            surface.DrawRect(0, 0, 5, h)
            if isCurrent then
                surface.SetDrawColor(C.accent)
                surface.DrawOutlinedRect(0, 0, w, h)
            end
            local seats = (job.max and job.max > 0) and (countTeam(teamIdx) .. "/" .. job.max) or "∞"
            draw.SimpleText("мест: " .. seats, "Falls.Small", w - 150 * S, 10 * S,
                (job.max and job.max > 0 and countTeam(teamIdx) >= job.max) and C.danger or C.textLow,
                TEXT_ALIGN_RIGHT, TEXT_ALIGN_TOP)
        end
        row.OnMousePressed = function(self, mcode)
            if mcode == MOUSE_LEFT and F4.Preview then
                selectJobPreview(F4.Preview, teamIdx, job)
                FALLS_UI.HoverSound()
            end
        end

        local nm = vgui.Create("DLabel", row)
        nm:SetText(job.name or ("Команда " .. teamIdx))
        nm:SetFont("Falls.BodyB")
        nm:SetTextColor(C.textHi)
        nm:SetPos(14 * S, 6 * S)
        nm:SetWide(320 * S)
        nm:SetTall(22 * S)

        local sal = vgui.Create("DLabel", row)
        sal:SetText("Зарплата " .. FALLS_UI.FormatMoney(job.salary or 0))
        sal:SetFont("Falls.Small")
        sal:SetTextColor(C.textMid)
        sal:SetPos(14 * S, 28 * S)
        sal:SetTall(18 * S)

        local desc = vgui.Create("DLabel", row)
        desc:SetText(job.description or "")
        desc:SetFont("Falls.Small")
        desc:SetTextColor(C.textLow)
        desc:SetPos(14 * S, 46 * S)
        desc:SetWide(430 * S)
        desc:SetTall(26 * S)
        desc:SetWrap(true)

        local btnLabel, btnDisabled = jobButtonState(teamIdx, job)
        local btn = FALLS_UI.CreateButton(row, btnLabel)
        btn:SetSize(122 * S, 32 * S)
        btn:SetPos(0, 0)
        btn:SetDisabled(btnDisabled)
        btn.FallsOnClick = function()
            net.Start("falls_f4_changejob")
            net.WriteUInt(teamIdx, 16)
            net.SendToServer()
            F4.Close()
        end
        btn.Think = function(self)
            local x, y = row:GetWide() - 134 * S, (row:GetTall() - 32 * S) / 2
            if self:GetPos() ~= x or select(2, self:GetPos()) ~= y then
                self:SetPos(x, y)
            end
        end

        attachSearch(row, job.name)
        row.FallsJobIdx = teamIdx
        F4.JobRows[#F4.JobRows + 1] = row
    end

    -- По умолчанию превью — текущая профессия игрока
    if F4.Preview then
        local cur = lp:Team()
        local job = RPExtraTeams and RPExtraTeams[cur]
        if job then selectJobPreview(F4.Preview, cur, job) end
    end
end

local function makeGrid(scroll)
    local grid = vgui.Create("DGrid", scroll)
    grid:Dock(TOP)
    grid:SetCols(3)
    grid:SetColWide(280 * S)
    grid:SetRowHeight(156 * S)
    grid:SetHSpace(8 * S)
    grid:SetVSpace(8 * S)
    grid:DockMargin(2 * S, 2 * S, 0, 0)
    return grid
end

local function isWeaponShipment(ship)
    return isstring(ship.entity) and string.sub(ship.entity, 1, 7) == "weapon_"
end

local function buildTab(scroll, tab)
    F4.Cards = {}
    scroll:Clear()

    if tab == "jobs" then
        buildJobs(scroll)
    elseif tab == "weapons" or tab == "shipments" then
        local grid = makeGrid(scroll)
        for idx, ship in ipairs(CustomShipments or {}) do
            if tab == "shipments" or isWeaponShipment(ship) then
                buildShopCard(grid, {
                    name = ship.name,
                    model = ship.model,
                    price = ship.price,
                    priceSep = ship.separate and ship.pricesep or nil,
                    amount = ship.amount,
                    allowed = ship.allowed,
                    customCheck = ship.customCheck,
                    buyLabel = "Купить",
                    onBuy = function()
                        net.Start("falls_f4_buyshipment")
                        net.WriteUInt(idx, 16)
                        net.SendToServer()
                    end,
                })
            end
        end
    elseif tab == "entities" then
        local grid = makeGrid(scroll)
        for idx, ent in ipairs(DarkRPEntities or {}) do
            buildShopCard(grid, {
                name = ent.name,
                model = ent.model,
                price = ent.price,
                amount = nil,
                extra = (ent.max and ent.max > 0) and ("Лимит: " .. ent.max) or nil,
                allowed = ent.allowed,
                customCheck = ent.customCheck,
                buyLabel = "Купить",
                onBuy = function()
                    net.Start("falls_f4_buyentity")
                    net.WriteUInt(idx, 16)
                    net.SendToServer()
                end,
            })
        end
    end
end

local function applySearch(text)
    local needle = string.lower(text or "")
    local function match(panel)
        if needle == "" then return true end
        return string.find(panel.FallsSearch or "", needle, 1, true) ~= nil
    end
    if F4.Tab == "jobs" then
        for _, row in ipairs(F4.JobRows or {}) do
            row:SetVisible(match(row))
        end
    else
        for _, card in ipairs(F4.Cards or {}) do
            card:SetVisible(match(card))
        end
    end
end

local function setTab(tab)
    F4.Tab = tab
    for id, btn in pairs(F4.TabButtons) do
        btn.FallsActive = (id == tab)
    end
    if F4.Preview then
        F4.Preview:SetVisible(tab == "jobs")
    end
    if IsValid(F4.Scroll) then
        buildTab(F4.Scroll, tab)
    end
    if IsValid(F4.Search) then
        F4.Search:SetText("")
        applySearch("")
    end
end

-- ------------------------------------------------------------------ открытие
function F4.Close()
    if IsValid(F4.Frame) then F4.Frame:Remove() end
    F4.Frame = nil
end

local function openF4()
    if IsValid(F4.Frame) then F4.Frame:Remove() end

    local lp = LocalPlayer()
    local w = math.min(1180 * S, ScrW() - 48)
    local h = math.min(700 * S, ScrH() - 48)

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
    end
    F4.Frame = frame

    -- Левая колонка: игрок + навигация
    local side = vgui.Create("DPanel", frame)
    side:Dock(LEFT)
    side:SetWide(232 * S)
    side.Paint = function(self, pw, ph)
        draw.RoundedBox(6, 0, 0, pw, ph, C.bg0)
        surface.SetDrawColor(C.lineSoft)
        surface.DrawLine(pw - 1, 8, pw - 1, ph - 8)
    end

    local avatar = vgui.Create("AvatarImage", side)
    avatar:SetSize(84 * S, 84 * S)
    avatar:SetPos((232 * S - 84 * S) / 2, 16 * S)
    avatar:SetPlayer(lp, 184)

    local pname = vgui.Create("DLabel", side)
    pname:SetFont("Falls.BodyB")
    pname:SetTextColor(C.textHi)
    pname:SetTall(20 * S)
    pname:Dock(TOP)
    pname:DockMargin(10 * S, 108 * S, 10 * S, 0)
    pname:SetTextAlign(TEXT_ALIGN_CENTER)
    pname:SetText(lp:Nick())

    local pjob = vgui.Create("DLabel", side)
    pjob:SetFont("Falls.Small")
    pjob:SetTextColor(FALLS_UI.TeamColor(lp))
    pjob:SetTall(18 * S)
    pjob:Dock(TOP)
    pjob:DockMargin(10 * S, 0, 10 * S, 0)
    pjob:SetTextAlign(TEXT_ALIGN_CENTER)
    pjob:SetText(FALLS_UI.TeamName(lp))

    local pmoney = vgui.Create("DLabel", side)
    pmoney:SetFont("Falls.Num")
    pmoney:SetTextColor(C.accentHi)
    pmoney:SetTall(26 * S)
    pmoney:Dock(TOP)
    pmoney:DockMargin(10 * S, 8 * S, 10 * S, 0)
    pmoney:SetTextAlign(TEXT_ALIGN_CENTER)
    side.FallsMoney = pmoney

    local navTitle = FALLS_UI.SectionTitle(side, "Меню")
    navTitle:Dock(TOP)
    navTitle:SetTall(22 * S)
    navTitle:DockMargin(14 * S, 16 * S, 14 * S, 4 * S)

    F4.TabButtons = {}
    for _, t in ipairs(TABS) do
        local btn = FALLS_UI.CreateButton(side, t.label)
        btn:Dock(TOP)
        btn:SetTall(38 * S)
        btn:DockMargin(12 * S, 0, 12 * S, 6 * S)
        btn.FallsActive = false
        local basePaint = btn.Paint
        btn.Paint = function(self, bw, bh)
            basePaint(self, bw, bh)
            if self.FallsActive then
                surface.SetDrawColor(C.accent)
                surface.DrawRect(0, 0, 3, bh)
            end
        end
        btn.FallsOnClick = function() setTab(t.id) end
        F4.TabButtons[t.id] = btn
    end

    local hint = vgui.Create("DLabel", side)
    hint:SetText("F4 — закрыть меню")
    hint:SetFont("Falls.Tiny")
    hint:SetTextColor(C.textLow)
    hint:Dock(BOTTOM)
    hint:DockMargin(12 * S, 0, 12 * S, 12 * S)
    hint:SetTall(16 * S)

    -- Правая часть: заголовок + поиск + контент
    local main = vgui.Create("DPanel", frame)
    main:Dock(FILL)
    main.Paint = function() end

    local header = vgui.Create("DPanel", main)
    header:Dock(TOP)
    header:SetTall(46 * S)
    header.Paint = function() end

    local title = vgui.Create("DLabel", header)
    title:SetText("FALLS RP")
    title:SetFont("Falls.Heading")
    title:SetTextColor(C.textHi)
    title:Dock(LEFT)
    title:DockMargin(16 * S, 8 * S, 0, 0)
    title:SetWide(240 * S)
    title:SetTall(28 * S)

    local closeBtn = FALLS_UI.CreateButton(header, "Закрыть")
    closeBtn:SetSize(104 * S, 30 * S)
    closeBtn:SetPos(w - 232 * S - 14 * S, 8 * S)
    closeBtn.FallsOnClick = function() F4.Close() end

    local search = vgui.Create("DTextEntry", main)
    search:Dock(TOP)
    search:SetTall(34 * S)
    search:DockMargin(14 * S, 2 * S, 14 * S, 10 * S)
    search:SetFont("Falls.Body")
    search:SetTextColor(C.textHi)
    search:SetPlaceholderText("Поиск по названию…")
    search.Paint = function(self, pw, ph)
        draw.RoundedBox(4, 0, 0, pw, ph, C.bgInset)
        surface.SetDrawColor(self:IsEditing() and C.accent or C.lineSoft)
        surface.DrawOutlinedRect(0, 0, pw, ph)
        self:DrawTextEntryText(C.textHi, C.accentHi, C.textLow)
    end
    search.OnValueChange = function(self, txt)
        applySearch(txt)
    end
    F4.Search = search

    local content = vgui.Create("DPanel", main)
    content:Dock(FILL)
    content:DockMargin(14 * S, 0, 14 * S, 12 * S)
    content.Paint = function() end

    -- Превью профессии (только вкладка jobs), док слева от скролла
    local preview = vgui.Create("DPanel", content)
    preview:Dock(RIGHT)
    preview:SetWide(320 * S)
    preview:DockMargin(10 * S, 0, 0, 0)
    preview.Paint = function(self, pw, ph)
        draw.RoundedBox(5, 0, 0, pw, ph, C.bg0)
        surface.SetDrawColor(C.lineSoft)
        surface.DrawOutlinedRect(0, 0, pw, ph)
    end

    local pvName = vgui.Create("DLabel", preview)
    pvName:SetFont("Falls.Heading")
    pvName:Dock(TOP)
    pvName:DockMargin(12 * S, 10 * S, 12 * S, 0)
    pvName:SetTall(24 * S)
    preview.FallsPName = pvName

    local mp = makeModelPanel(preview)
    mp:Dock(TOP)
    mp:SetTall(258 * S)
    mp:DockMargin(6 * S, 6 * S, 6 * S, 0)
    F4.ModelPanel = mp

    local mpHint = vgui.Create("DLabel", preview)
    mpHint:SetText("Тяните мышью, чтобы вращать · колесо — зум")
    mpHint:SetFont("Falls.Tiny")
    mpHint:SetTextColor(C.textLow)
    mpHint:Dock(TOP)
    mpHint:DockMargin(12 * S, 2 * S, 12 * S, 6 * S)
    mpHint:SetTall(14 * S)

    local pvSal = vgui.Create("DLabel", preview)
    pvSal:SetFont("Falls.Body")
    pvSal:SetTextColor(C.textHi)
    pvSal:Dock(TOP)
    pvSal:DockMargin(12 * S, 0, 12 * S, 0)
    pvSal:SetTall(20 * S)
    preview.FallsPSalary = pvSal

    local pvSeats = vgui.Create("DLabel", preview)
    pvSeats:SetFont("Falls.Small")
    pvSeats:SetTextColor(C.textMid)
    pvSeats:Dock(TOP)
    pvSeats:DockMargin(12 * S, 0, 12 * S, 0)
    pvSeats:SetTall(18 * S)
    preview.FallsPSeats = pvSeats

    local pvWep = vgui.Create("DLabel", preview)
    pvWep:SetFont("Falls.Small")
    pvWep:SetTextColor(C.textMid)
    pvWep:Dock(TOP)
    pvWep:DockMargin(12 * S, 0, 12 * S, 0)
    pvWep:SetTall(36 * S)
    pvWep:SetWrap(true)
    preview.FallsPWeapons = pvWep

    local pvDesc = vgui.Create("DLabel", preview)
    pvDesc:SetFont("Falls.Small")
    pvDesc:SetTextColor(C.textLow)
    pvDesc:Dock(TOP)
    pvDesc:DockMargin(12 * S, 2 * S, 12 * S, 0)
    pvDesc:SetTall(64 * S)
    pvDesc:SetWrap(true)
    preview.FallsPDesc = pvDesc

    local pvBtn = FALLS_UI.CreateButton(preview, "Выбрать")
    pvBtn:Dock(BOTTOM)
    pvBtn:SetTall(38 * S)
    pvBtn:DockMargin(12 * S, 0, 12 * S, 12 * S)
    pvBtn.FallsOnClick = function(self)
        if self.FallsTeam then
            net.Start("falls_f4_changejob")
            net.WriteUInt(self.FallsTeam, 16)
            net.SendToServer()
            F4.Close()
        end
    end
    preview.FallsPButton = pvBtn
    F4.Preview = preview

    local scroll = vgui.Create("DScrollPanel", content)
    scroll:Dock(FILL)
    FALLS_UI.StyleScroll(scroll)
    F4.Scroll = scroll

    frame.Think = function(self)
        self.FallsOpenT = FALLS_UI.Approach(self.FallsOpenT or 0, 1, 5)
        local t = self.FallsOpenT or 0
        self:SetAlpha(190 + 65 * t)
        if side.FallsMoney then
            side.FallsMoney:SetText(FALLS_UI.FormatMoney(
                tonumber(FALLS_UI.DarkRPVar(LocalPlayer(), "money")) or 0))
        end
        if not LocalPlayer():Alive() then
            F4.Close()
        end
    end

    setTab("jobs")
end

local function toggleF4()
    if IsValid(F4.Frame) then
        F4.Close()
    else
        openF4()
    end
end

F4.Toggle = toggleF4

-- Интеграция с DarkRP: переопределяем точку входа F4, если она известна;
-- иначе открываемся по клавише F4 сами.
if DarkRP and isfunction(DarkRP.openF4Menu) then
    F4.DarkRPOrigOpenF4 = DarkRP.openF4Menu
    DarkRP.openF4Menu = function() toggleF4() end
else
    hook.Add("PlayerButtonDown", "FallsUI.F4Key", function(_, key)
        if key == KEY_F4 then toggleF4() end
    end)
end

hook.Add("PlayerButtonDown", "FallsUI.F4Esc", function(_, key)
    if key == KEY_ESCAPE and IsValid(F4.Frame) then
        F4.Close()
    end
end)
