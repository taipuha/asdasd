-- =====================================================================
--  FALLS RP · категории профессий DarkRP
--  Используются нашим F4 и TAB-scoreboard для группировки.
--  Копировать в gamemode/darkrp_config/categories.lua.
-- =====================================================================

local function everyone()
    return true
end

DarkRP.createCategory{
    name = "Государственные",
    categorises = "jobs",
    colour = Color(105, 135, 200),
    material = "icon16/shield.png",
    sortOrder = 1,
    canSee = everyone,
}

DarkRP.createCategory{
    name = "Криминал",
    categorises = "jobs",
    colour = Color(185, 85, 70),
    material = "icon16/user_delete.png",
    sortOrder = 2,
    canSee = everyone,
}

DarkRP.createCategory{
    name = "Бизнес",
    categorises = "jobs",
    colour = Color(200, 170, 90),
    material = "icon16/money.png",
    sortOrder = 3,
    canSee = everyone,
}

DarkRP.createCategory{
    name = "Гражданские",
    categorises = "jobs",
    colour = Color(150, 160, 140),
    material = "icon16/group.png",
    sortOrder = 4,
    canSee = everyone,
}
