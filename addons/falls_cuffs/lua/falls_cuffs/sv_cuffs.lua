-- =====================================================================
--  FALLS CUFFS · серверная логика наручников
--  Состояние: NW2Bool "FallsCuffed" + NW2Entity "FallsCuffer".
--  Оружие цели на время ареста убирается в хранилище и возвращается
--  при снятии (классы + магазин + резерв). Конвой: цель плавно следует
--  за конвоиром на дистанции ~1.5 м, если путь свободен.
-- =====================================================================

FALLS_CUFFS = FALLS_CUFFS or {}

local function notify(ply, text, isError)
    if not IsValid(ply) then return end
    if DarkRP and DarkRP.notify then
        DarkRP.notify(ply, isError and 1 or 0, 4, text)
    else
        ply:ChatPrint(text)
    end
end

local function isArrested(ply)
    if ply.isArrested then
        local ok, v = pcall(function() return ply:isArrested() end)
        if ok then return v end
    end
    return false
end

function FALLS_CUFFS.IsCuffed(ply)
    return IsValid(ply) and ply:GetNW2Bool("FallsCuffed", false)
end

local function playAt(ent, sound, pitch, level)
    ent:EmitSound(sound, level or 62, pitch or 100)
end

local function captureWeapons(ply)
    local stored = { list = {}, active = nil }
    local active = ply:GetActiveWeapon()
    if IsValid(active) then stored.active = active:GetClass() end

    for _, wep in ipairs(ply:GetWeapons()) do
        local rec = {
            class = wep:GetClass(),
            clip1 = wep:Clip1(),
            clip2 = wep:Clip2(),
        }
        local t1 = wep:GetPrimaryAmmoType()
        if t1 and t1 > 0 then
            rec.ammo1Type = game.GetAmmoName(t1)
            rec.ammo1Count = ply:GetAmmoCount(rec.ammo1Type)
        end
        local t2 = wep:GetSecondaryAmmoType()
        if t2 and t2 > 0 then
            rec.ammo2Type = game.GetAmmoName(t2)
            rec.ammo2Count = ply:GetAmmoCount(rec.ammo2Type)
        end
        stored.list[#stored.list + 1] = rec
    end
    return stored
end

local function restoreWeapons(ply, stored)
    if not stored then return end
    for _, rec in ipairs(stored.list) do
        local wep = ply:Give(rec.class)
        if IsValid(wep) then
            if rec.clip1 ~= nil then wep:SetClip1(rec.clip1) end
            if rec.clip2 ~= nil then wep:SetClip2(rec.clip2) end
        end
        if rec.ammo1Type and rec.ammo1Count and rec.ammo1Count > 0 then
            ply:GiveAmmo(rec.ammo1Count, rec.ammo1Type, true)
        end
        if rec.ammo2Type and rec.ammo2Count and rec.ammo2Count > 0 then
            ply:GiveAmmo(rec.ammo2Count, rec.ammo2Type, true)
        end
    end
    if stored.active then
        local w = ply:GetWeapon(stored.active)
        if IsValid(w) then ply:SelectWeapon(w:GetClass()) end
    end
end

local function clearState(ply, restore)
    if not ply:GetNW2Bool("FallsCuffed", false) then
        ply.FallsCuffer = nil
        ply.FallsStoredWeapons = nil
        return
    end
    local stored = ply.FallsStoredWeapons
    ply.FallsStoredWeapons = nil
    ply.FallsCuffer = nil
    ply:SetNW2Bool("FallsCuffed", false)
    ply:SetNW2Entity("FallsCuffer", NULL)
    ply:SetNW2Float("FallsCuffProgress", 0)
    if restore then restoreWeapons(ply, stored) end
    -- При смерти запас не возвращаем: DarkRP выдаст рабочее снаряжение на спавне.
end

function FALLS_CUFFS.Cuff(officer, target)
    if not IsValid(officer) or not IsValid(target) then return false end
    if not target:IsPlayer() or not target:Alive() then return false end
    if target == officer then return false end
    if FALLS_CUFFS.IsCuffed(target) then return false end
    if isArrested(target) then
        notify(officer, "Игрок уже под арестом.", true)
        return false
    end
    if officer:GetPos():Distance(target:GetPos()) > 160 then return false end

    target.FallsStoredWeapons = captureWeapons(target)
    target:StripWeapons()
    if scripted_ents.Get("weapon_hands") then
        target:Give("weapon_hands")
    end

    target.FallsCuffer = officer
    target:SetNW2Bool("FallsCuffed", true)
    target:SetNW2Entity("FallsCuffer", officer)

    playAt(target, "doors/door_latch3.wav", 92)
    notify(officer, "Наручники надеты: " .. target:Nick())
    notify(target, "На вас надеты наручники. Не сопротивляйтесь конвою.")
    hook.Call("FallsCuffsCuffed", nil, officer, target)
    return true
end

function FALLS_CUFFS.Uncuff(officer, target, silent)
    if not IsValid(target) or not FALLS_CUFFS.IsCuffed(target) then return false end

    clearState(target, true)
    if IsValid(target) then
        playAt(target, "doors/door_latch3.wav", 138)
    end
    if not silent then
        if IsValid(officer) and officer ~= target then
            notify(officer, "Наручники сняты: " .. target:Nick())
        end
        notify(target, "Наручники сняты.")
    end
    hook.Call("FallsCuffsUncuffed", nil, officer, target)
    return true
end

-- Смерть/спавн сбрасывают наручники без возврата запаса (см. clearState).
hook.Add("PlayerDeath", "FallsCuffs.Death", function(ply)
    clearState(ply, false)
end)

hook.Add("PlayerSpawn", "FallsCuffs.Spawn", function(ply)
    clearState(ply, false)
end)

-- Скованный не может переключать оружие вовсе.
hook.Add("PlayerSwitchWeapon", "FallsCuffs.Switch", function(ply)
    if ply:GetNW2Bool("FallsCuffed", false) then
        return true
    end
end)

-- Скорость скованного ограничена (серверный SetupMove).
hook.Add("SetupMove", "FallsCuffs.Move", function(ply, mv)
    if ply:GetNW2Bool("FallsCuffed", false) then
        mv:SetMaxSpeed(88)
        mv:SetMaxClientSpeed(88)
    end
end)

-- Конвой: цель плавно тянется за конвоиром, пока путь свободен.
hook.Add("Think", "FallsCuffs.Drag", function()
    local ft = FrameTime()
    for _, ply in ipairs(player.GetAll()) do
        if ply:GetNW2Bool("FallsCuffed", false) and ply:Alive() then
            local cuffer = ply.FallsCuffer
            if IsValid(cuffer) and cuffer:Alive() and cuffer ~= ply then
                local fwd = cuffer:GetForward()
                fwd.z = 0
                if fwd:LengthSqr() > 0.001 then fwd:Normalize() end

                local ideal = cuffer:GetPos() - fwd * 74
                local ppos = ply:GetPos()
                local delta = Vector(ideal.x - ppos.x, ideal.y - ppos.y, 0)
                local dist = delta:Length()

                if dist > 98 then
                    local step = delta:GetNormal() * math.min(320 * ft, dist - 84)
                    local from = ply:EyePos()
                    local tr = util.TraceLine({
                        start = from,
                        endpos = from + step,
                        filter = ply,
                    })
                    if not tr.Hit then
                        ply:SetPos(ppos + step)
                    end
                end
            end
        end
    end
end)
