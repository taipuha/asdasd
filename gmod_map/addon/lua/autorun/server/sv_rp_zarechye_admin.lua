-- Серверное управление админ-зоной карты rp_zarechye_v1.
-- Сама карта прав не проверяет: комнаты просто изолированы, а доступ даёт этот скрипт.
--   rp_adminroom <1-10>       телепорт админа в свою комнату
--   rp_banroom_go             админ заходит в Ban Room
--   rp_banroom <ник|steamid>  отправить игрока в Ban Room (сохраняется после перезахода)
--   rp_unban <ник|steamid>    выпустить
--   rp_return                 вернуться туда, откуда телепортировался
-- Права: ply:IsAdmin() (группы admin/superadmin, ULX/SAM и т.п. их выставляют).
if not game.GetMap():StartWith("rp_zarechye") then return end

local FILE = "rp_zarechye_jail.json"
local jailed = util.JSONToTable(file.Read(FILE, "DATA") or "") or {}

local function save() file.Write(FILE, util.TableToJSON(jailed)) end

local function dest(name) return ents.FindByName(name)[1] end

local function send(ply, name)
    local d = dest(name)
    if not IsValid(d) then return false end
    ply:ExitVehicle()
    ply:SetPos(d:GetPos())
    ply:SetEyeAngles(d:GetAngles())
    ply:SetLocalVelocity(vector_origin)
    return true
end

local function isJailed(ply) return jailed[ply:SteamID()] == true end

local function allowed(ply) return not IsValid(ply) or ply:IsAdmin() end

local function say(ply, msg)
    if IsValid(ply) then ply:ChatPrint(msg) else print(msg) end
end

local function findPlayer(q)
    if not q or q == "" then return end
    q = string.lower(q)
    local found
    for _, p in ipairs(player.GetAll()) do
        if string.lower(p:SteamID()) == q then return p end
        if string.find(string.lower(p:Nick()), q, 1, true) then
            if found then return nil end -- неоднозначно
            found = p
        end
    end
    return found
end

concommand.Add("rp_adminroom", function(ply, _, args)
    if not IsValid(ply) or not ply:IsAdmin() then return end
    local n = math.floor(tonumber(args[1]) or 0)
    if n < 1 or n > 10 then return say(ply, "rp_adminroom <1-10>") end
    ply.zReturn = ply.zReturn or ply:GetPos()
    send(ply, "admin_room_" .. n)
end)

concommand.Add("rp_banroom_go", function(ply)
    if not IsValid(ply) or not ply:IsAdmin() then return end
    ply.zReturn = ply.zReturn or ply:GetPos()
    send(ply, "ban_room")
end)

concommand.Add("rp_return", function(ply)
    if not IsValid(ply) or isJailed(ply) or not ply.zReturn then return end
    ply:SetPos(ply.zReturn)
    ply.zReturn = nil
end)

concommand.Add("rp_banroom", function(ply, _, args)
    if not allowed(ply) then return end
    local t = findPlayer(args[1])
    if not t then return say(ply, "Игрок не найден (или ник неоднозначен)") end
    if t:IsSuperAdmin() then return say(ply, "Нельзя отправить superadmin") end
    jailed[t:SteamID()] = true
    save()
    t:StripWeapons()
    t:SetMoveType(MOVETYPE_WALK)
    send(t, "ban_room")
    say(ply, t:Nick() .. " отправлен в Ban Room")
end)

concommand.Add("rp_unban", function(ply, _, args)
    if not allowed(ply) then return end
    local t = findPlayer(args[1])
    local id = t and t:SteamID() or args[1]
    if not id or not jailed[id] then return say(ply, "Нет такого в списке") end
    jailed[id] = nil
    save()
    if t then t:Spawn() end
    say(ply, "Выпущен: " .. id)
end)

hook.Add("PlayerSpawn", "zarechye_jail", function(ply)
    timer.Simple(0, function()
        if IsValid(ply) and isJailed(ply) then
            ply:StripWeapons()
            send(ply, "ban_room")
        end
    end)
end)

hook.Add("PlayerLoadout", "zarechye_jail", function(ply) if isJailed(ply) then return true end end)

local function deny(ply) if isJailed(ply) then return false end end
for _, h in ipairs({ "PlayerNoClip", "PlayerSpawnObject", "PlayerSpawnSENT", "PlayerSpawnSWEP",
    "PlayerGiveSWEP", "PlayerSpawnNPC", "PlayerSpawnVehicle", "CanTool", "CanProperty",
    "PlayerCanPickupWeapon" }) do
    hook.Add(h, "zarechye_jail", deny)
end

-- страховка: обычный игрок, оказавшийся в админ-зоне, возвращается на спавн
timer.Create("zarechye_adminzone", 1, 0, function()
    for _, p in ipairs(player.GetAll()) do
        local pos = p:GetPos()
        local inZone = pos.y > 2500
        if isJailed(p) then
            local d = dest("ban_room")
            if IsValid(d) and pos:DistToSqr(d:GetPos()) > 600 * 600 then send(p, "ban_room") end
        elseif inZone and not p:IsAdmin() and p:Alive() then
            p:Spawn()
        end
    end
end)
