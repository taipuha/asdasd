-- =====================================================================
--  FALLS UI · сервер дверей
--  Раз в 1.5 c сверяет состояние дверей DarkRP и рассылает только
--  изменившиеся записи (falls_doors_sync). Действия F2-меню:
--  buy / sell / add_co / remove_co / transfer — проверка владельца
--  только на сервере, клиентские данные не доверяются.
-- =====================================================================

net.AddNetworkString("falls_doors_sync")
net.AddNetworkString("falls_doors_action")
net.AddNetworkString("falls_doors_request")

local cachedDoors = nil
local signatures = {}

local function notify(ply, text)
    if not IsValid(ply) then return end
    if DarkRP and DarkRP.notify then
        DarkRP.notify(ply, 0, 4, text)
    else
        ply:ChatPrint(text)
    end
end

local function callDoorMethod(ent, names)
    for _, name in ipairs(names) do
        local f = ent[name]
        if isfunction(f) then
            local ok, v = pcall(f, ent)
            if ok and v ~= nil then return v end
        end
    end
    return nil
end

local function doorDisplayName(ent)
    local title = callDoorMethod(ent, { "getKeysTitle", "getDoorTitle", "getTitle", "GetTitle" })
    if isstring(title) and title ~= "" then return title end
    if isstring(ent.DoorTitle) and ent.DoorTitle ~= "" then return ent.DoorTitle end
    local n = ent:GetName()
    if n and n ~= "" then return n end
    return "Дверь"
end

local function doorPrice(ent)
    local p = tonumber(callDoorMethod(ent, { "getKeysPrice", "getDoorPrice", "DoorPrice" }))
    if p and p > 0 then return p end
    local cfg = GAMEMODE and GAMEMODE.Config or {}
    return tonumber(cfg.doorsPrice) or tonumber(cfg.doorPrice) or 200
end

local function findDoors()
    if cachedDoors then return cachedDoors end
    local out = {}
    for _, ent in ipairs(ents.FindByClass("prop_door_rotating")) do
        out[#out + 1] = ent
    end
    for _, ent in ipairs(ents.FindByClass("func_door")) do
        out[#out + 1] = ent
    end
    cachedDoors = out
    return out
end

local function doorInfo(ent)
    local owner = callDoorMethod(ent, { "getDoorOwner", "DoorOwner" })
    if owner ~= nil and not IsValid(owner) then owner = nil end

    local coowners = {}
    local coTable = callDoorMethod(ent, { "getDoorOwners", "getKeysCoOwners" })
    if istable(coTable) then
        for ply in pairs(coTable) do
            if IsValid(ply) and isfunction(ply.SteamID64) then
                coowners[#coowners + 1] = { sid = ply:SteamID64(), name = ply:Nick() }
            end
        end
    end
    table.sort(coowners, function(a, b) return a.name < b.name end)

    local info = {
        idx = ent:EntIndex(),
        owned = IsValid(owner),
        name = doorDisplayName(ent),
        ownerName = owner and owner:Nick() or "",
        ownerSID = owner and owner:SteamID64() or "",
        price = doorPrice(ent),
        coowners = coowners,
    }

    local sids = {}
    for _, co in ipairs(coowners) do sids[#sids + 1] = co.sid end
    info.signature = table.concat({
        info.owned and "1" or "0", info.name, info.ownerSID,
        tostring(info.price), table.concat(sids, ","),
    }, "|")
    return info
end

local function writeDoor(info)
    net.WriteUInt(info.idx, 16)
    net.WriteBool(info.owned)
    net.WriteString(info.name)
    net.WriteString(info.ownerName)
    net.WriteString(info.ownerSID)
    net.WriteUInt(info.price, 32)
    net.WriteUInt(math.min(#info.coowners, 255), 8)
    for _, co in ipairs(info.coowners) do
        net.WriteString(co.sid)
        net.WriteString(co.name)
    end
end

local function broadcastInfos(list)
    if #list == 0 then return end
    net.Start("falls_doors_sync")
    net.WriteUInt(#list, 16)
    for _, info in ipairs(list) do
        writeDoor(info)
    end
    net.Broadcast()
end

local function syncDoorNow(ent)
    local info = doorInfo(ent)
    signatures[info.idx] = info.signature
    broadcastInfos({ info })
end

local function syncAllTo(ply)
    local list = {}
    for _, ent in ipairs(findDoors()) do
        if IsValid(ent) then
            local info = doorInfo(ent)
            signatures[info.idx] = info.signature
            list[#list + 1] = info
        end
    end
    if #list == 0 then return end
    net.Start("falls_doors_sync")
    net.WriteUInt(#list, 16)
    for _, info in ipairs(list) do
        writeDoor(info)
    end
    if IsValid(ply) then net.Send(ply) else net.Broadcast() end
end

-- Периодическая сверка: рассылаем только изменения.
timer.Create("FallsDoors.Sync", 1.5, 0, function()
    local changed = {}
    for _, ent in ipairs(findDoors()) do
        if IsValid(ent) then
            local info = doorInfo(ent)
            if signatures[info.idx] ~= info.signature then
                signatures[info.idx] = info.signature
                changed[#changed + 1] = info
            end
        end
    end
    broadcastInfos(changed)
end)

hook.Add("PlayerInitialSpawn", "FallsDoors.Welcome", function(ply)
    timer.Simple(3, function()
        if IsValid(ply) then syncAllTo(ply) end
    end)
end)

net.Receive("falls_doors_request", function(_, ply)
    syncAllTo(ply)
end)

-- ------------------------------------------------------------------ действия
net.Receive("falls_doors_action", function(_, ply)
    local idx = net.ReadUInt(16)
    local action = net.ReadString()
    local targetSID = net.ReadString()

    if not IsValid(ply) or not ply:IsPlayer() then return end
    local now = CurTime()
    if ply.FallsNextDoorAction and now < ply.FallsNextDoorAction then return end
    ply.FallsNextDoorAction = now + 0.4

    local ent = Entity(idx)
    if not IsValid(ent) then return end
    local cls = ent:GetClass()
    if cls ~= "prop_door_rotating" and cls ~= "func_door" then return end

    local PLYRANGE = 220
    if ply:GetPos():Distance(ent:GetPos()) > PLYRANGE then
        notify(ply, "Дверь слишком далеко.")
        return
    end

    local owner = callDoorMethod(ent, { "getDoorOwner", "DoorOwner" })
    if owner ~= nil and not IsValid(owner) then owner = nil end
    local isOwner = owner == ply

    if action == "buy" then
        if owner then
            notify(ply, "У двери уже есть владелец.")
            return
        end
        local money = tonumber(FALLS_UI and FALLS_UI.DarkRPVar and FALLS_UI.DarkRPVar(ply, "money")) or 0
        -- DarkRPVar — клиентская обёртка; на сервере берём напрямую.
        if ply.getDarkRPVar then
            local ok, v = pcall(function() return ply:getDarkRPVar("money") end)
            if ok then money = tonumber(v) or 0 end
        end
        if money < doorPrice(ent) then
            notify(ply, "Не хватает денег на дверь: " .. doorPrice(ent) .. " $.")
            return
        end
        if isfunction(ply.buyDoor) then
            ply:buyDoor(ent)
        else
            notify(ply, "Покупка дверей недоступна на этом сервере.")
            return
        end
        syncDoorNow(ent)

    elseif action == "sell" then
        if not isOwner then
            notify(ply, "Продать дверь может только владелец.")
            return
        end
        if isfunction(ply.sellDoor) then
            ply:sellDoor(ent)
        else
            notify(ply, "Продажа дверей недоступна на этом сервере.")
            return
        end
        syncDoorNow(ent)

    elseif action == "add_co" then
        if not isOwner then
            notify(ply, "Совладельцев добавляет только владелец.")
            return
        end
        local target = player.GetBySteamID64(targetSID)
        if not IsValid(target) or target == ply then
            notify(ply, "Игрок не в сети.")
            return
        end
        local f = ent.addDoorOwner
        if isfunction(f) then
            local ok = pcall(f, ent, target)
            if ok then
                notify(target, ply:Nick() .. " добавил вас совладельцем двери.")
                syncDoorNow(ent)
                return
            end
        end
        notify(ply, "DarkRP не поддержал добавление совладельца.")

    elseif action == "remove_co" then
        if not isOwner then
            notify(ply, "Совладельцев убирает только владелец.")
            return
        end
        local target = player.GetBySteamID64(targetSID)
        if not IsValid(target) then
            notify(ply, "Игрок не в сети — совладение снимется при его входе через DarkRP.")
            return
        end
        local f = ent.removeDoorOwner
        if isfunction(f) then
            local ok = pcall(f, ent, target)
            if ok then
                notify(target, ply:Nick() .. " убрал вас из совладельцев двери.")
                syncDoorNow(ent)
                return
            end
        end
        notify(ply, "DarkRP не поддержал удаление совладельца.")

    elseif action == "transfer" then
        if not isOwner then
            notify(ply, "Передать дверь может только владелец.")
            return
        end
        local target = player.GetBySteamID64(targetSID)
        if not IsValid(target) or target == ply then
            notify(ply, "Игрок не в сети.")
            return
        end
        local removeF = ent.removeDoorOwner
        local setF = ent.setDoorOwner
        if isfunction(setF) then
            if isfunction(removeF) then pcall(removeF, ent, ply) end
            local ok = pcall(setF, ent, target)
            if ok then
                notify(target, ply:Nick() .. " передал вам владение дверью.")
                syncDoorNow(ent)
                return
            end
        end
        notify(ply, "DarkRP не поддержал передачу двери.")
    end
end)
