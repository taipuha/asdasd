-- =====================================================================
--  FALLS RP · поставки оружия (DarkRP shipments)
--  Копировать в gamemode/darkrp_config/shipments.lua.
--  Ящики покупает дилер/оружейник (allowed), дальше — RP-торговля:
--  ящик ставится на землю, продаётся по одному стволу (pricesep).
--  Патроны в ящик не входят — см. ammo.lua и /buyammo.
-- =====================================================================

DarkRP.createShipment("Пистолет P92", {
    model = "models/weapons/w_pistol.mdl",
    entity = "weapon_falls_p92",
    price = 1500,
    amount = 5,
    separate = true,
    pricesep = 350,
    noship = false,
    allowed = { TEAM_GUNDEALER, TEAM_GUNSMITH },
    ammo = "pistol",
    ammoAmt = 60,
})

DarkRP.createShipment("ПП Вихрь", {
    model = "models/weapons/w_smg1.mdl",
    entity = "weapon_falls_smg",
    price = 2600,
    amount = 5,
    separate = true,
    pricesep = 600,
    noship = false,
    allowed = { TEAM_GUNDEALER, TEAM_GUNSMITH, TEAM_CHIEF, TEAM_SWAT },
    ammo = "smg1",
    ammoAmt = 120,
})

DarkRP.createShipment("Дробовик M590", {
    model = "models/weapons/w_shotgun.mdl",
    entity = "weapon_falls_shotgun",
    price = 2400,
    amount = 5,
    separate = true,
    pricesep = 550,
    noship = false,
    allowed = { TEAM_GUNDEALER, TEAM_GUNSMITH },
    ammo = "buckshot",
    ammoAmt = 24,
})

DarkRP.createShipment("Автомат Гроза", {
    model = "models/weapons/w_ar2.mdl",
    entity = "weapon_falls_rifle",
    price = 4000,
    amount = 5,
    separate = true,
    pricesep = 900,
    noship = false,
    allowed = { TEAM_GUNDEALER, TEAM_GUNSMITH },
    ammo = "ar2",
    ammoAmt = 120,
})
