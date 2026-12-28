-- =====================================================================
--  FALLS UI · сервер покупок F4
--  Клиент шлёт только индексы. Проверка прав, денег и лимитов — вызовы
--  DarkRP API на сервере (слоёные фолбэки под разные версии DarkRP).
-- =====================================================================

net.AddNetworkString("falls_f4_changejob")
net.AddNetworkString("falls_f4_buyshipment")
net.AddNetworkString("falls_f4_buyentity")

local function notify(ply, text)
    if not IsValid(ply) then return end
    if DarkRP and DarkRP.notify then
        DarkRP.notify(ply, 0, 4, text)
    else
        ply:ChatPrint(text)
    end
end

local function rateOk(ply)
    local now = CurTime()
    if ply.FallsNextF4Action and now < ply.FallsNextF4Action then return false end
    ply.FallsNextF4Action = now + 0.35
    return true
end

local function isAllowed(allowed, teamIdx)
    if allowed == nil then return true end
    if isnumber(allowed) then return allowed == teamIdx end
    if istable(allowed) then
        for _, t in ipairs(allowed) do
            if t == teamIdx then return true end
        end
    end
    return false
end

local function customCheckPass(checkFn, ply)
    if not isfunction(checkFn) then return true end
    local ok, v = pcall(checkFn, ply)
    if ok then return v == true end
    return true
end

net.Receive("falls_f4_changejob", function(_, ply)
    if not IsValid(ply) or not rateOk(ply) then return end
    local idx = net.ReadUInt(16)
    if not RPExtraTeams or not RPExtraTeams[idx] then return end

    local done = false
    if isfunction(ply.changeTeam) then
        local ok = pcall(function() return ply:changeTeam(idx) end)
        done = ok
    end
    if not done and DarkRP and isfunction(DarkRP.changeTeam) then
        local ok = pcall(function() return DarkRP.changeTeam(ply, idx) end)
        done = ok
    end
    if not done then
        -- Старый DarkRP: консольная команда от имени игрока.
        ply:ConCommand("darkrp changejob " .. idx)
    end
end)

net.Receive("falls_f4_buyshipment", function(_, ply)
    if not IsValid(ply) or not rateOk(ply) then return end
    local idx = net.ReadUInt(16)
    local ship = CustomShipments and CustomShipments[idx]
    if not ship then return end

    if not isAllowed(ship.allowed, ply:Team()) then
        notify(ply, "Эта поставка недоступна вашей профессии.")
        return
    end
    if not customCheckPass(ship.customCheck, ply) then
        notify(ply, "Сейчас поставку купить нельзя.")
        return
    end

    local done = false
    if isfunction(ply.buyShipment) then
        local ok = pcall(function() return ply:buyShipment(ship) end)
        done = ok
    end
    if not done and DarkRP and isfunction(DarkRP.buyShipment) then
        local ok = pcall(function() return DarkRP.buyShipment(ply, ship) end)
        done = ok
    end
    if not done then
        ply:ConCommand("darkrp buyshipment " .. idx)
        done = true -- дальше разбирается сам DarkRP; своё «не сработало» не спамим
    end
    if not done then
        notify(ply, "Покупка не удалась. Сообщите администратору.")
    end
end)

net.Receive("falls_f4_buyentity", function(_, ply)
    if not IsValid(ply) or not rateOk(ply) then return end
    local idx = net.ReadUInt(16)
    local ent = DarkRPEntities and DarkRPEntities[idx]
    if not ent then return end

    if not isAllowed(ent.allowed, ply:Team()) then
        notify(ply, "Этот предмет недоступен вашей профессии.")
        return
    end
    if not customCheckPass(ent.customCheck, ply) then
        notify(ply, "Сейчас покупку сделать нельзя.")
        return
    end

    local done = false
    if isfunction(ply.buyCustomEntity) then
        local ok = pcall(function() return ply:buyCustomEntity(ent) end)
        done = ok
    end
    if not done and DarkRP and isfunction(DarkRP.buyCustomEntity) then
        local ok = pcall(function() return DarkRP.buyCustomEntity(ply, ent) end)
        done = ok
    end
    if not done then
        ply:ConCommand("darkrp buyentity " .. idx)
        done = true
    end
    if not done then
        notify(ply, "Покупка не удалась. Сообщите администратору.")
    end
end)
