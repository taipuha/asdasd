-- =====================================================================
--  weapon_falls_cuffs — наручники офицера
--  ПКМ (держать): круговой прогресс на цели -> защёлкнуть.
--  ЛКМ по скованному: снять. Авторитетная логика — сервер
--  (falls_cuffs/sv_cuffs.lua), здесь только ввод и отрисовка HUD.
--  Цель для HUD кэшируется в Think — в DrawHUD логики нет.
-- =====================================================================

SWEP.PrintName = "Наручники"
SWEP.Author = "FALLS RP"
SWEP.Category = "FALLS RP"
SWEP.Slot = 2
SWEP.SlotPos = 1
SWEP.Spawnable = true
SWEP.AdminOnly = false

-- TODO: заменить на кастомную модель наручников (models/falls/cuffs.*),
-- пока используются стоковые виды HL2.
SWEP.ViewModel = "models/weapons/v_pistol.mdl"
SWEP.WorldModel = "models/weapons/w_pistol.mdl"
SWEP.UseHands = false
SWEP.HoldType = "normal"
SWEP.ViewModelFOV = 62

SWEP.DrawAmmo = false
SWEP.DrawCrosshair = true

SWEP.Primary = { ClipSize = -1, DefaultClip = -1, Automatic = true, Ammo = "none" }
SWEP.Secondary = { ClipSize = -1, DefaultClip = -1, Automatic = true, Ammo = "none" }

SWEP.CuffTime = 1.4     -- секунд удержания ПКМ
SWEP.CuffRange = 112    -- юнитов

-- Профессии (command из jobs.lua), которым доступно оружие.
local ALLOWED_CMDS = {
    police = true,
    chief = true,
    swat = true,
}

local C_HI = Color(232, 234, 240)
local C_DIM = Color(154, 160, 173)

local function jobAllowed(ply)
    if not IsValid(ply) or not ply:IsPlayer() then return false end
    if ply:IsAdmin() then return true end
    local team = RPExtraTeams and RPExtraTeams[ply:Team()]
    return team ~= nil and ALLOWED_CMDS[team.command] == true
end

local function traceTarget(owner, range)
    local eye = owner:EyePos()
    local tr = util.TraceLine({
        start = eye,
        endpos = eye + owner:GetAimVector() * range,
        filter = owner,
    })
    local ent = tr.Entity
    if IsValid(ent) and ent:IsPlayer() and ent:Alive() and ent ~= owner then
        return ent
    end
    return nil
end

local function ringColor()
    if FALLS_UI and FALLS_UI.Colors then return FALLS_UI.Colors.accent end
    return Color(201, 151, 63)
end

function SWEP:Initialize()
    self:SetHoldType(self.HoldType)
    self.FallsAimTarget = nil
    self.FallsProgressTarget = nil
    self.CuffProgress = 0
    self.NextTick = 0
end

function SWEP:Deploy()
    local owner = self:GetOwner()
    if SERVER and not jobAllowed(owner) then
        if DarkRP and DarkRP.notify then
            DarkRP.notify(owner, 1, 4, "Наручники доступны патрульному, спецназу и начальнику полиции.")
        end
        return false
    end
    return true
end

function SWEP:Holster()
    self:ResetProgress()
    return true
end

function SWEP:OnRemove()
    self:ResetProgress()
end

function SWEP:ResetProgress()
    self.CuffProgress = 0
    if SERVER then
        self:SetNW2Float("FallsCuffProgress", 0)
        if IsValid(self.FallsProgressTarget) then
            self.FallsProgressTarget:SetNW2Float("FallsCuffProgress", 0)
        end
    end
    self.FallsProgressTarget = nil
end

function SWEP:Think()
    local owner = self:GetOwner()
    if not IsValid(owner) or not owner:IsPlayer() then return end

    local target = traceTarget(owner, self.CuffRange)
    self.FallsAimTarget = target

    if CLIENT then return end

    -- Цель сменилась посреди надевания — сбрасываем прогресс молча.
    if IsValid(self.FallsProgressTarget) and self.FallsProgressTarget ~= target then
        self:ResetProgress()
    end

    local inProgress = IsValid(target)
        and not target:GetNW2Bool("FallsCuffed", false)
        and owner:Alive()
        and owner:KeyDown(IN_ATTACK2)

    if inProgress then
        self.FallsProgressTarget = target
        self.CuffProgress = (self.CuffProgress or 0) + FrameTime() / self.CuffTime

        local p = math.Clamp(self.CuffProgress, 0, 1)
        target:SetNW2Float("FallsCuffProgress", p)
        self:SetNW2Float("FallsCuffProgress", p)

        local now = CurTime()
        if now >= (self.NextTick or 0) then
            self.NextTick = now + 0.22
            target:EmitSound("doors/door_latch3.wav", 58, math.random(92, 108))
        end

        if self.CuffProgress >= 1 then
            target:SetNW2Float("FallsCuffProgress", 0)
            self.CuffProgress = 0
            self.FallsProgressTarget = nil
            FALLS_CUFFS.Cuff(owner, target)
        end
    elseif (self.CuffProgress or 0) > 0 then
        self:ResetProgress()
    end
end

function SWEP:PrimaryAttack()
    self:SetNextPrimaryFire(CurTime() + 0.35)
    if CLIENT then return end

    local owner = self:GetOwner()
    if not IsValid(owner) then return end

    local target = self.FallsAimTarget
    if IsValid(target) and target:GetNW2Bool("FallsCuffed", false) then
        FALLS_CUFFS.Uncuff(owner, target)
    else
        owner:EmitSound("weapons/knife/knife_hitwall1.wav", 55, 120)
    end
end

function SWEP:SecondaryAttack()
    -- Удержание ПКМ обрабатывает Think(); здесь только глушим дефолт.
    self:SetNextSecondaryFire(CurTime() + 0.15)
end

function SWEP:DrawHUD()
    local target = self.FallsAimTarget
    if not IsValid(target) then return end

    local cx, cy = ScrW() / 2, ScrH() / 2 + 34
    local cuffed = target:GetNW2Bool("FallsCuffed", false)

    if cuffed then
        draw.SimpleText("[ЛКМ] Снять наручники", "Falls.Small", cx, cy, C_HI,
            TEXT_ALIGN_CENTER, TEXT_ALIGN_TOP)
        return
    end

    local p = target:GetNW2Float("FallsCuffProgress", 0)
    if p > 0 then
        local r = 22
        local segs = 28
        local a0 = -math.pi / 2
        local step = (math.pi * 2) / segs

        surface.SetDrawColor(255, 255, 255, 46)
        for i = 0, segs - 1 do
            local aa = a0 + step * i
            local ab = aa + step
            surface.DrawLine(cx + math.cos(aa) * r, cy - 4 + math.sin(aa) * r,
                cx + math.cos(ab) * r, cy - 4 + math.sin(ab) * r)
        end

        local acc = ringColor()
        surface.SetDrawColor(acc.r, acc.g, acc.b, 255)
        local filled = math.floor(segs * p)
        for i = 0, filled - 1 do
            local aa = a0 + step * i
            local ab = aa + step
            surface.DrawLine(cx + math.cos(aa) * r, cy - 4 + math.sin(aa) * r,
                cx + math.cos(ab) * r, cy - 4 + math.sin(ab) * r)
        end

        draw.SimpleText(math.floor(p * 100) .. "%", "Falls.Small", cx, cy + 16, C_HI,
            TEXT_ALIGN_CENTER, TEXT_ALIGN_TOP)
    else
        draw.SimpleText("Зажмите ПКМ — надеть наручники", "Falls.Small", cx, cy, C_DIM,
            TEXT_ALIGN_CENTER, TEXT_ALIGN_TOP)
    end
end

