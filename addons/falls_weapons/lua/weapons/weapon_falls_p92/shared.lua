-- Пистолет P92 — стартовый ствол патрульных и гражданских банд.
SWEP.Base = "weapon_falls_base"
SWEP.PrintName = "Пистолет P92"
SWEP.Slot = 1
SWEP.SlotPos = 1

SWEP.ViewModel = "models/weapons/v_pistol.mdl"
SWEP.WorldModel = "models/weapons/w_pistol.mdl"
SWEP.HoldType = "pistol"

SWEP.Damage = 11
SWEP.Pellets = 1
SWEP.RPM = 430
SWEP.Spread = 0.014
SWEP.RecoilUp = 0.7
SWEP.ReloadTime = 1.2
SWEP.PrimarySound = "Weapon_Pistol.Single"

SWEP.Primary = {
    ClipSize = 15,
    DefaultClip = 15,
    Automatic = false,
    Ammo = "pistol",
}
