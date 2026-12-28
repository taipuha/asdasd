-- =====================================================================
--  FALLS UI · двери: 3D2D таблички + меню управления (F2)
--  Состояние дверей приходит с сервера (falls_doors_sync): владелец,
--  заголовок, цена, совладельцы. Меню позиций не зависит от DarkRP F2.
-- =====================================================================

local cam = cam
local math = math
local string = string
local table = table

local FALLS_UI = FALLS_UI
local C = FALLS_UI.Colors
local S = FALLS_UI.Scale

FALLS_DOORS = FALLS_DOORS or {
    Data = {},
    Version = 0,
    Panel = nil,
    TargetIdx = nil,
    SeenVersion = -1,
}
local Doors = FALLS_DOORS

-- ------------------------------------------------------------------ сеть
net.Receive("falls_doors_sync", function()
    local count = net.ReadUInt(16)
    for _ = 1, count do
        local idx = net.ReadUInt(16)
        local owned = net.ReadBool()
        local displayName = net.ReadString()
        local ownerName = net.ReadString()
        local ownerSID = net.ReadString()
        local price = net.ReadUInt(32)
        local coCount = net.ReadUInt(8)
        local coowners = {}
        for _ = 1, coCount do
            coowners[#coowners + 1] = { sid = net.ReadString(), name = net.ReadString() }
        end
        Doors.Data[idx] = {
            owned = owned,
            name = displayName,
            ownerName = ownerName,
            ownerSID = ownerSID,
            price = price,
            coowners = coowners,
        }
    end
    Doors.Version = Doors.Version + 1
end)

hook.Add("InitPostEntity", "FallsDoors.RequestSync", function()
    net.Start("falls_doors_request")
    net.SendToServer()
end)

local function sendAction(action, targetSID)
    if not Doors.TargetIdx then return end
    net.Start("falls_doors_action")
    net.WriteUInt(Doors.TargetIdx, 16)
    net.WriteString(action or "")
    net.WriteString(targetSID or "")
    net.SendToServer()
end

local function doorLocked(ent)
    if ent.IsLocked then
        local ok, v = pcall(function() return ent:IsLocked() end)
        if ok then return v end
    end
    return false
end

local function isDoorEnt(ent)
    if not IsValid(ent) then return false end
    local cls = ent:GetClass()
    if cls == "prop_door_rotating" or cls == "func_door" then return true end
    if ent.IsDoor then
        local ok, v = pcall(function() return ent:IsDoor() end)
        if ok then return v end
    end
    return false
end

-- ------------------------------------------------------------------ 3D2D
local cvDoors = nil
hook.Add("InitPostEntity", "FallsDoors.Init", function()
    cvDoors = GetConVar("falls_ui_doors")
end)

local function colA(c, a)
    return Color(c.r, c.g, c.b, math.Clamp(a * ((c.a or 255) / 255), 0, 255))
end

hook.Add("PostDrawTranslucentRenderables", "FallsDoors.Render", function()
    if cvDoors and not cvDoors:GetBool() then return end

    local lp = LocalPlayer()
    if not IsValid(lp) or not lp:Alive() then return end

    local eyeAng = lp:EyeAngles()
    local camAng = Angle(0, eyeAng.yaw + 180, 0)
    local camFwd = eyeAng:Forward()
    local lpPos = lp:GetPos()

    for idx, info in pairs(Doors.Data) do
        local ent = Entity(idx)
        if isDoorEnt(ent) then

        local center = ent:WorldSpaceCenter()
        local toDoor = center - lp:EyePos()
        local dist = toDoor:Length()
        if dist <= 560 then
        if dist >= 1 then
        -- отсекаем двери за спиной и те, что почти не видны
        if camFwd:Dot(toDoor / dist) >= 0.30 then

        local fade = math.Clamp(1 - (dist - 380) / 180, 0, 1)
        local alpha = 255 * fade
        if alpha >= 10 then

        local pos = center + Vector(0, 0, 38)
        cam.Start3D2D(pos, camAng, 0.20)

        local w, h = 320, 124
        surface.SetDrawColor(colA(C.bg1Solid, alpha * 0.88))
        draw.RoundedBox(10, -w / 2, -h / 2, w, h, colA(C.bg1Solid, alpha * 0.88))
        surface.SetDrawColor(colA(C.line, alpha))
        surface.DrawOutlinedRect(-w / 2, -h / 2, w, h)

        -- замок: точка-индикатор в углу
        local lockCol = doorLocked(ent) and C.accent or C.textLow
        surface.DrawCircle(w / 2 - 18, -h / 2 + 18, 6, colA(lockCol, alpha))

        draw.SimpleText(info.name, "Falls.TagJob", 0, -h / 2 + 10, colA(C.textHi, alpha),
            TEXT_ALIGN_CENTER, TEXT_ALIGN_TOP)

        if info.owned then
            draw.SimpleText(info.ownerName, "Falls.TagName", 0, -h / 2 + 44, colA(C.accentHi, alpha),
                TEXT_ALIGN_CENTER, TEXT_ALIGN_TOP)
            local sub = ""
            if #info.coowners > 0 then
                sub = "совладельцы: " .. #info.coowners
            else
                sub = FALLS_UI.FormatMoney(info.price)
            end
            draw.SimpleText(sub, "Falls.TagSmall", 0, -h / 2 + 92, colA(C.textMid, alpha),
                TEXT_ALIGN_CENTER, TEXT_ALIGN_TOP)
        else
            draw.SimpleText("СВОБОДНО", "Falls.TagName", 0, -h / 2 + 44, colA(C.ok, alpha),
                TEXT_ALIGN_CENTER, TEXT_ALIGN_TOP)
            draw.SimpleText(FALLS_UI.FormatMoney(info.price), "Falls.TagSmall", 0, -h / 2 + 92,
                colA(C.textMid, alpha), TEXT_ALIGN_CENTER, TEXT_ALIGN_TOP)
        end

        cam.End3D2D()
        end
        end
        end
        end
        end
    end
end)

-- ------------------------------------------------------------------ F2 меню
local function closeMenu()
    if IsValid(Doors.Panel) then Doors.Panel:Remove() end
    Doors.Panel = nil
    Doors.TargetIdx = nil
end

local function refreshMenu()
    local frame = Doors.Panel
    if not IsValid(frame) then return end
    local info = Doors.Data[Doors.TargetIdx]
    if not info then return end

    local lp = LocalPlayer()
    local mySID = lp:SteamID64()
    local isOwner = info.owned and info.ownerSID == mySID
    local isCo = false
    for _, co in ipairs(info.coowners) do
        if co.sid == mySID then isCo = true break end
    end

    frame.FallsTitle:SetText(info.name or "Дверь")

    local statusTxt
    if info.owned then
        statusTxt = "Владелец: " .. (info.ownerName ~= "" and info.ownerName or "—")
    else
        statusTxt = "Свободна · " .. FALLS_UI.FormatMoney(info.price)
    end
    frame.FallsStatus:SetText(statusTxt)

    -- Права на действия: владелец и совладелец видят разное
    frame.FallsBuyBtn:SetVisible(not info.owned)
    frame.FallsSellBtn:SetVisible(isOwner)
    frame.FallsAddRow:SetVisible(isOwner)
    frame.FallsHint:SetVisible(not isOwner and not isCo)
    frame.FallsHint:SetText(isCo and "Вы совладелец этой двери."
                                 or "Вы не владелец. Купить дверь можно кнопкой ниже.")

    -- Список совладельцев (пересобираем при каждом обновлении данных)
    frame.FallsCoList:Clear()
    if #info.coowners == 0 then
        local lbl = vgui.Create("DLabel", frame.FallsCoList)
        lbl:SetText("Совладельцев нет")
        lbl:SetFont("Falls.Small")
        lbl:SetTextColor(C.textLow)
        lbl:Dock(TOP)
        lbl:DockMargin(2, 2, 2, 2)
    else
        for _, co in ipairs(info.coowners) do
            local row = vgui.Create("DPanel", frame.FallsCoList)
            row:SetTall(28 * S)
            row:Dock(TOP)
            row:DockMargin(0, 0, 0, 4)
            row.Paint = function(self, w, h)
                draw.RoundedBox(4, 0, 0, w, h, C.bg2)
            end
            local nameLbl = vgui.Create("DLabel", row)
            nameLbl:SetText(co.name)
            nameLbl:SetFont("Falls.Body")
            nameLbl:SetTextColor(C.textHi)
            nameLbl:Dock(LEFT)
            nameLbl:DockMargin(10, 4, 0, 0)
            if isOwner then
                local rm = FALLS_UI.CreateButton(row, "Убрать")
                rm:SetWide(86 * S)
                rm:Dock(RIGHT)
                rm:DockMargin(0, 3, 3, 3)
                local sid = co.sid
                rm.FallsOnClick = function()
                    sendAction("remove_co", sid)
                end
            end
        end
    end

    -- Комбобокс онлайн-игроков для добавления совладельца
    frame.FallsCombo:Clear()
    for _, ply in ipairs(player.GetAll()) do
        if ply ~= lp then
            frame.FallsCombo:AddChoice(ply:Nick(), ply:SteamID64())
        end
    end
    frame.FallsCombo:SetValue("Выберите игрока…")
end

local function openMenu(ent)
    closeMenu()
    Doors.TargetIdx = ent:EntIndex()

    local frame = vgui.Create("DFrame")
    frame:SetSize(460 * S, 430 * S)
    frame:Center()
    frame:SetTitle("")
    frame:SetDraggable(false)
    frame:MakePopup()
    frame.Paint = function(self, w, h)
        draw.RoundedBox(6, 0, 0, w, h, C.bg1)
        surface.SetDrawColor(C.lineSoft)
        surface.DrawOutlinedRect(0, 0, w, h)
        surface.SetDrawColor(C.accent)
        surface.DrawRect(0, 0, w, 3)
        surface.DrawLine(0, 54 * S, w, 54 * S)
    end
    Doors.Panel = frame

    local title = vgui.Create("DLabel", frame)
    title:SetFont("Falls.Heading")
    title:SetTextColor(C.textHi)
    title:SetPos(16 * S, 10 * S)
    title:SetTall(24 * S)
    title:Dock(TOP)
    title:DockMargin(16 * S, 10 * S, 50 * S, 0)
    frame.FallsTitle = title

    local status = vgui.Create("DLabel", frame)
    status:SetFont("Falls.Small")
    status:SetTextColor(C.textMid)
    status:Dock(TOP)
    status:DockMargin(16 * S, 0, 16 * S, 0)
    status:SetTall(18 * S)
    frame.FallsStatus = status

    local closeBtn = FALLS_UI.CreateButton(frame, "X")
    closeBtn:SetSize(34 * S, 26 * S)
    closeBtn:SetPos(frame:GetWide() - 42 * S, 12 * S)
    closeBtn.FallsOnClick = function() closeMenu() end

    local body = vgui.Create("DPanel", frame)
    body:Dock(FILL)
    body:DockMargin(14 * S, 8 * S, 14 * S, 14 * S)
    body.Paint = function() end

    local hint = vgui.Create("DLabel", body)
    hint:SetFont("Falls.Small")
    hint:SetTextColor(C.textLow)
    hint:Dock(TOP)
    hint:SetTall(20 * S)
    hint:SetWrap(true)
    frame.FallsHint = hint

    local coTitle = FALLS_UI.SectionTitle(body, "Совладельцы")
    coTitle:Dock(TOP)
    coTitle:SetTall(22 * S)
    coTitle:DockMargin(0, 6 * S, 0, 4 * S)

    local coList = vgui.Create("DPanel", body)
    coList:Dock(TOP)
    coList:SetTall(96 * S)
    coList.Paint = function() end
    frame.FallsCoList = coList

    local addRow = vgui.Create("DPanel", body)
    addRow:Dock(TOP)
    addRow:SetTall(32 * S)
    addRow:DockMargin(0, 4 * S, 0, 0)
    addRow.Paint = function() end
    frame.FallsAddRow = addRow

    local combo = vgui.Create("DComboBox", addRow)
    combo:Dock(FILL)
    combo:SetFont("Falls.Body")
    combo:SetTextColor(C.textHi)
    combo.Paint = function(self, w, h)
        draw.RoundedBox(4, 0, 0, w, h, C.bgInset)
        surface.SetDrawColor(C.lineSoft)
        surface.DrawOutlinedRect(0, 0, w, h)
    end
    frame.FallsCombo = combo

    local addBtn = FALLS_UI.CreateButton(addRow, "Добавить")
    addBtn:SetWide(118 * S)
    addBtn:Dock(RIGHT)
    addBtn:DockMargin(8 * S, 0, 0, 0)
    addBtn.FallsOnClick = function()
        local _, sid = combo:GetSelected()
        if sid then
            sendAction("add_co", sid)
        end
    end

    local spacer = vgui.Create("DPanel", body)
    spacer:Dock(TOP)
    spacer:SetTall(10 * S)
    spacer.Paint = function() end

    local buyBtn = FALLS_UI.CreateButton(body, "Купить дверь")
    buyBtn:Dock(TOP)
    buyBtn:SetTall(36 * S)
    buyBtn.FallsOnClick = function() sendAction("buy", "") end
    frame.FallsBuyBtn = buyBtn

    local sellBtn = FALLS_UI.CreateButton(body, "Продать государству")
    sellBtn:Dock(TOP)
    sellBtn:SetTall(36 * S)
    sellBtn:DockMargin(0, 6 * S, 0, 0)
    sellBtn.FallsDanger = true
    sellBtn.FallsArmedAt = 0
    sellBtn.FallsOnClick = function(self)
        local now = CurTime()
        if now - (self.FallsArmedAt or 0) < 3 then
            self.FallsText = "Продать государству"
            self.FallsArmedAt = 0
            sendAction("sell", "")
        else
            self.FallsArmedAt = now
            self.FallsText = "Вы уверены? Повторный клик — продать"
        end
    end
    frame.FallsSellBtn = sellBtn

    frame.Think = function(self)
        -- Закрываем, если отошли от двери
        local door = Entity(Doors.TargetIdx or 0)
        if not isDoorEnt(door) then
            closeMenu()
            return
        end
        if LocalPlayer():GetPos():Distance(door:GetPos()) > 260 then
            closeMenu()
            return
        end
        if Doors.Version ~= Doors.SeenVersion then
            Doors.SeenVersion = Doors.Version
            refreshMenu()
        end
    end

    Doors.SeenVersion = Doors.Version
    refreshMenu()
end

-- Стандартное меню дверей DarkRP глушим: у нас своё (F2), конфликтовать не должны.
hook.Remove("PlayerButtonDown", "DarkRP_doormenu")
hook.Remove("PlayerButtonDown", "DarkRP_doorMenu")
hook.Remove("PlayerButtonDown", "DarkRP_Doormenu")

hook.Add("PlayerButtonDown", "FallsDoors.F2", function(ply, key)
    if key ~= KEY_F2 then return end
    if Doors.Panel and IsValid(Doors.Panel) then
        closeMenu()
        return
    end

    local tr = util.TraceLine({
        start = ply:EyePos(),
        endpos = ply:EyePos() + ply:GetAimVector() * 140,
        filter = ply,
    })
    if isDoorEnt(tr.Entity) then
        openMenu(tr.Entity)
    end
end)
