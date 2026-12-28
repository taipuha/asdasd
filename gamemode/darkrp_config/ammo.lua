-- =====================================================================
--  FALLS RP · типы боеприпасов DarkRP
--  Копировать в gamemode/darkrp_config/ammo.lua.
--  Имена типов совпадают с Primary.Ammo наших SWEP.
--  Покупка в игре: /buyammo <тип> (команда DarkRP), напр. /buyammo pistol.
--  cost — цена одного патрона при штучной покупке, price не используется
--  старым DarkRP, но поддерживается большинством сборок.
-- =====================================================================

if not DarkRP.createAmmoType then return end

DarkRP.createAmmoType("pistol", {
    name = "Патроны 9mm",
    cost = 4,
    damage = 6,
    model = "models/Items/BoxSRounds.mdl",
    price = 240,
})

DarkRP.createAmmoType("smg1", {
    name = "Патроны 9mm (ПП)",
    cost = 4,
    damage = 6,
    model = "models/Items/BoxSRounds.mdl",
    price = 320,
})

DarkRP.createAmmoType("ar2", {
    name = "Патроны 5.56",
    cost = 7,
    damage = 8,
    model = "models/Items/BoxMRounds.mdl",
    price = 420,
})

DarkRP.createAmmoType("buckshot", {
    name = "Дробь 12 калибра",
    cost = 9,
    damage = 5,
    model = "models/Items/BoxBuckshot.mdl",
    price = 216,
})
