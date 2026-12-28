-- =====================================================================
--  weapon_falls_base — лёгкая база стволов FALLS RP
--  Без TFA/ArcCW: серверный ShootBullet, клиентский ViewPunch,
--  своя перезарядка через NW2 (FallsReloading/FallsReloadEnd),
--  звук из штатных HL2-ивентов. Дети переопределяют только цифры:
--  Damage/Pellets/RPM/Spread/RecoilUp/PrimarySound/ReloadTime.
--  ПКМ и R — перезарядка.
-- =====================================================================

SWEP.Base = "weapon_base"
SWEP.PrintName = "FALLS Base"
SWEP.Author = "FALLS RP"
SWEP.Category = "FALLS RP"
SWEP.Spawnable = false
SWEP.Slot = 1

SWEP.DrawAmmo = false -- патроны рисует falls_ui HUD (общий блок)
SWEP.DrawCrosshair = true

SWEP.HoldType = "pistol"
SWEP.ViewModelFOV = 62
SWEP.ViewModelFlip = false
SWEP.UseHands = false

-- Настройки ствола (переопределяются наследниками)
SWEP.Damage = 11
SWEP.Pellets = 1
SWEP.RPM = 450
SWEP.Spread = 0.015
SWEP.RecoilUp = 0.7
SWEP.ReloadTime = 1.4
SWEP.PrimarySound = "Weapon_Pistol.Single"

SWEP.Primary = {
    ClipSize = 15,
    DefaultClip = 15,
    Automatic = false,
    Ammo = "pistol",
}
SWEP.Secondary = {
    ClipSize = -1,
    DefaultClip = -1,
    Automatic = false,
    Ammo = "none",
}

function SWEP:Initialize()
    self:SetHoldType(self.HoldType)
    self.FallsReloading = false
    self.FallsReloadFinish = 0
end

function SWEP:Deploy()
    self:SetHoldType(self.HoldType)
    if SERVER then
        self.FallsReloading = false
        self:SetNW2Bool("FallsReloading", false)
    end
    return true
end

function SWEP:Holster()
    if SERVER then
        self.FallsReloading = false
        self:SetNW2Bool("FallsReloading", false)
    end
    return true
end

function SWEP:StartReload()
    if CLIENT then return end

    local owner = self:GetOwner()
    if not IsValid(owner) then return end
    if self.FallsReloading then return end
    if self:Clip1() >= self.Primary.ClipSize then return end

    local ammoType = self.Primary.Ammo
    if not ammoType or ammoType == "none" or owner:GetAmmoCount(ammoType) <= 0 then
        self:EmitSound("Weapon_Pistol.Empty", 68, 110)
        return
    end

    self.FallsReloading = true
    self.FallsReloadFinish = CurTime() + (self.ReloadTime or 1.4)
    self:SetNW2Bool("FallsReloading", true)
    self:SetNW2Float("FallsReloadEnd", self.FallsReloadFinish)
    self:EmitSound("weapons/shotgun/shotgun_reload_start.wav", 64, 100)
    self:SetNextPrimaryFire(self.FallsReloadFinish)
end

function SWEP:FinishReload()
    local owner = self:GetOwner()
    if IsValid(owner) then
        local need = self.Primary.ClipSize - self:Clip1()
        local take = math.min(need, owner:GetAmmoCount(self.Primary.Ammo))
        if take > 0 then
            owner:RemoveAmmo(take, self.Primary.Ammo)
            self:SetClip1(self:Clip1() + take)
        end
        self:EmitSound("weapons/shotgun/shotgun_reload_finish.wav", 64, 100)
    end
    self.FallsReloading = false
    self:SetNW2Bool("FallsReloading", false)
end

function SWEP:Think()
    if CLIENT then return end
    if self.FallsReloading and CurTime() >= (self.FallsReloadFinish or 0) then
        self:FinishReload()
    end
end

function SWEP:PrimaryAttack()
    local owner = self:GetOwner()
    if not IsValid(owner) then return end

    if self.FallsReloading then return end

    if not self:CanPrimaryAttack() then
        self:SetNextPrimaryFire(CurTime() + 0.25)
        if SERVER and self:Clip1() <= 0 then
            self:EmitSound("Weapon_Pistol.Empty", 66, 105)
            self:StartReload()
        end
        return
    end

    self:SetNextPrimaryFire(CurTime() + 60 / (self.RPM or 450))

    if CLIENT then
        -- Клиент предсказывает только отдачу; баллистика — на сервере.
        local up = self.RecoilUp or 0.7
        owner:ViewPunch(Angle(up, (math.random() - 0.5) * up * 0.35, 0))
        return
    end

    local spread = Vector(self.Spread or 0.015, self.Spread or 0.015, self.Spread or 0.015)
    self:ShootBullet(self.Damage or 10, self.Pellets or 1, spread, nil, 1)

    local att = self:GetAttachment(1)
    local fx = EffectData()
    if att then
        fx:SetOrigin(att.Pos)
        fx:SetAngles(att.Ang)
    else
        fx:SetOrigin(owner:EyePos() + owner:GetAimVector() * 24)
        fx:SetAngles(owner:EyeAngles())
    end
    fx:SetEntity(self)
    util.Effect("MuzzleFlash", fx, true, true)

    self:EmitSound(self.PrimarySound or "Weapon_Pistol.Single", 80, 100)
    self:TakePrimaryAmmo(1)

    if self:Clip1() <= 0 then
        self:SetNextPrimaryFire(CurTime() + 0.35)
        self:StartReload()
    end
end

function SWEP:SecondaryAttack()
    self:SetNextSecondaryFire(CurTime() + 0.2)
    self:StartReload()
end

function SWEP:Reload()
    self:StartReload()
end
