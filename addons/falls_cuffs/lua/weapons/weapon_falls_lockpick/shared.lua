-- =====================================================================
--  weapon_falls_lockpick — отмычка для наручников
--  Держать ЛКМ по скованному: прогресс ~3.4 c, каждые 0.75 c — шанс
--  30% сломать отмычку (звук, сброс прогресса, короткая заминка).
--  Двери отмычкой не открываются — для этого штатный DarkRP lockpick.
-- =====================================================================

SWEP.PrintName = "Отмычка"
SWEP.Author = "FALLS RP"
SWEP.Category = "FALLS RP"
SWEP.Slot = 2
SWEP.SlotPos = 2
SWEP.Spawnable = true
SWEP.AdminOnly = false

SWEP.ViewModel = "models/weapons/v_pistol.mdl"
SWEP.WorldModel = "models/weapons/w_pistol.mdl"
SWEP.UseHands = false
SWEP.HoldType = "normal"
SWEP.ViewModelFOV = 62

SWEP.DrawAmmo = false
SWEP.DrawCrosshair = true

SWEP.Primary = { ClipSize = -1, DefaultClip = -1, Automatic = true, Ammo = "none" }
SWEP.Secondary = { ClipSize = -1, DefaultClip = -1, Automatic = true, Ammo = "none" }

SWEP.PickTime = 3.4
SWEP.PickRange = 104
SWEP.SnapCheckEvery = 0.75
SWEP.SnapChance = 0.30

local ALLOWED_CMDS = {
    pickpocket = true,
    gangster = true,
    mobboss = true,
    gunsmith = true,
    methcook = true,
}

local C_HI = Color(232, 234, 240)
local C_DIM = Color(154, 160, 173)
local C_AMBER = Color(201, 151, 63)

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

function SWEP:Initialize()
    self:SetHoldType(self.HoldType)
    self.FallsAimTarget = nil
    self.FallsProgressTarget = nil
    self.PickProgress = 0
    self.NextCheck = 0
    self.JamUntil = 0
end

function SWEP:Deploy()
    local owner = self:GetOwner()
    if SERVER and not jobAllowed(owner) then
        if DarkRP and DarkRP.notify then
            DarkRP.notify(owner, 1, 4, "Отмычка доступна только криминальным профессиям.")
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
    self.PickProgress = 0
    self.NextCheck = 0
    if SERVER then
        self:SetNW2Float("FallsPickProgress", 0)
        if IsValid(self.FallsProgressTarget) then
            self.FallsProgressTarget:SetNW2Float("FallsPickProgress", 0)
        end
    end
    self.FallsProgressTarget = nil
end

function SWEP:Think()
    local owner = self:GetOwner()
    if not IsValid(owner) or not owner:IsPlayer() then return end

    local target = traceTarget(owner, self.PickRange)
    self.FallsAimTarget = target

    if CLIENT then return end

    if IsValid(self.FallsProgressTarget) and self.FallsProgressTarget ~= target then
        self:ResetProgress()
    end

    local now = CurTime()
    local jammed = now < (self.JamUntil or 0)
    self:SetNW2Float("FallsLockpickJamUntil", self.JamUntil or 0)

    local inProgress = IsValid(target)
        and target:GetNW2Bool("FallsCuffed", false)
        and owner:Alive()
        and owner:KeyDown(IN_ATTACK)
        and not jammed

    if inProgress then
        self.FallsProgressTarget = target
        self.PickProgress = (self.PickProgress or 0) + FrameTime() / self.PickTime

        local p = math.Clamp(self.PickProgress, 0, 1)
        target:SetNW2Float("FallsPickProgress", p)
        self:SetNW2Float("FallsPickProgress", p)

        if now >= (self.NextCheck or 0) then
            self.NextCheck = now + self.SnapCheckEvery
            target:EmitSound("doors/door_latch3.wav", 52, math.random(150, 190))
            if math.random() < self.SnapChance then
                -- Сломали отмычку: металл, сброс, заминка.
                target:EmitSound("weapons/knife/knife_hitwall1.wav", 62, 70)
                if DarkRP and DarkRP.notify then
                    DarkRP.notify(owner, 1, 3, "Отмычка сломалась!")
                end
                self.JamUntil = now + 0.9
                self:SetNW2Float("FallsLockpickJamUntil", self.JamUntil)
                self:ResetProgress()
                return
            end
        end

        if self.PickProgress >= 1 then
            local victim = target
            victim:SetNW2Float("FallsPickProgress", 0)
            self.PickProgress = 0
            self.FallsProgressTarget = nil
            if FALLS_CUFFS.Uncuff(owner, victim, true) then
                if DarkRP and DarkRP.notify then
                    DarkRP.notify(owner, 0, 3, "Наручники вскрыты: " .. victim:Nick())
                    DarkRP.notify(victim, 0, 3, "Ваши наручники вскрыли!")
                end
            end
        end
    elseif (self.PickProgress or 0) > 0 then
        self:ResetProgress()
    end
end

function SWEP:PrimaryAttack()
    self:SetNextPrimaryFire(CurTime() + 0.15)
end

function SWEP:SecondaryAttack()
    self:SetNextSecondaryFire(CurTime() + 0.15)
end

function SWEP:DrawHUD()
    local target = self.FallsAimTarget
    if not IsValid(target) then return end
    if not target:GetNW2Bool("FallsCuffed", false) then return end

    local cx, cy = ScrW() / 2, ScrH() / 2 + 34

    if CurTime() < self:GetNW2Float("FallsLockpickJamUntil", 0) then
        draw.SimpleText("Отмычка заклинила…", "Falls.Small", cx, cy, C_AMBER,
            TEXT_ALIGN_CENTER, TEXT_ALIGN_TOP)
        return
    end

    local p = target:GetNW2Float("FallsPickProgress", 0)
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

        surface.SetDrawColor(C_AMBER.r, C_AMBER.g, C_AMBER.b, 255)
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
        draw.SimpleText("Зажмите ЛКМ — вскрыть наручники", "Falls.Small", cx, cy, C_DIM,
            TEXT_ALIGN_CENTER, TEXT_ALIGN_TOP)
    end
end
