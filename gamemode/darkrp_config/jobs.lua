-- =====================================================================
--  FALLS RP · профессии DarkRP
--  Копировать в gamemode/darkrp_config/jobs.lua (заменяет дефолтный).
--  Цепочки: государство (мэр -> полиция -> спецназ), криминал
--  (главарь мафии -> бандиты -> карманник / оружейник / варщик),
--  гражданские и бизнес. Категории совпадают со scoreboard/F4.
-- =====================================================================

-- ------------------------------------------------------------------ граждане
TEAM_CITIZEN = DarkRP.createJob("Гражданин", {
    color = Color(200, 200, 200),
    model = {
        "models/player/group01/male_01.mdl",
        "models/player/group01/male_02.mdl",
        "models/player/group01/male_03.mdl",
        "models/player/group01/male_04.mdl",
        "models/player/group01/male_05.mdl",
        "models/player/group01/male_06.mdl",
        "models/player/group01/male_07.mdl",
        "models/player/group01/male_08.mdl",
        "models/player/group01/male_09.mdl",
        "models/player/group03/female_01.mdl",
        "models/player/group03/female_02.mdl",
        "models/player/group03/female_03.mdl",
        "models/player/group03/female_04.mdl",
        "models/player/group03/female_05.mdl",
        "models/player/group03/female_06.mdl",
    },
    description = [[Обычный житель города. Работает, арендует жильё, строит бизнес и держится подальше от полиции.]],
    weapons = {},
    command = "citizen",
    max = 0,
    salary = 50,
    admin = 0,
    vote = false,
    hasLicense = false,
    candemote = false,
    category = "Гражданские",
    sortOrder = 1,
})

TEAM_HOBO = DarkRP.createJob("Бездомный", {
    color = Color(115, 95, 70),
    model = "models/player/monk.mdl",
    description = [[Человек без дома и документов. Питается объедками со свалок и спит, где придётся. Закон к нему почти не придирается — взятки брать не с кого.]],
    weapons = {},
    command = "hobo",
    max = 5,
    salary = 5,
    admin = 0,
    vote = false,
    hasLicense = false,
    candemote = true,
    category = "Гражданские",
    sortOrder = 2,
})

TEAM_DOCTOR = DarkRP.createJob("Врач", {
    color = Color(220, 160, 170),
    model = {
        "models/player/group01/male_06.mdl",
        "models/player/group03/female_03.mdl",
    },
    description = [[Лечит раненых в медпункте и на месте событий. Единственный, кого преступники не имеют права трогать при исполнении.]],
    -- Нужен класс медкита в сборке сервера (DarkRP-модуль medical либо свой SWEP).
    weapons = { "weapon_medkit" },
    command = "doctor",
    max = 3,
    salary = 80,
    admin = 0,
    vote = false,
    hasLicense = false,
    candemote = true,
    category = "Гражданские",
    sortOrder = 3,
})

TEAM_CHEF = DarkRP.createJob("Повар", {
    color = Color(230, 180, 110),
    model = {
        "models/player/group01/male_08.mdl",
        "models/player/group03/female_02.mdl",
    },
    description = [[Готовит еду и продаёт её горожанам. Для повара голод других — заработок. Работает через модуль голода DarkRP.]],
    weapons = {},
    command = "chef",
    max = 2,
    salary = 65,
    admin = 0,
    vote = false,
    hasLicense = false,
    candemote = true,
    category = "Гражданские",
    sortOrder = 4,
})

TEAM_TRASHMAN = DarkRP.createJob("Мусорщик", {
    color = Color(140, 150, 120),
    model = {
        "models/player/group01/male_04.mdl",
        "models/player/group01/male_09.mdl",
    },
    description = [[Убирает мусор с улиц города за зарплату. Честная скучная работа для тех, кто не хочет ни полиции, ни банд. Нужен аддон сбора мусора для полной механики.]],
    weapons = {},
    command = "trashman",
    max = 3,
    salary = 95,
    admin = 0,
    vote = false,
    hasLicense = false,
    candemote = true,
    category = "Гражданские",
    sortOrder = 5,
})

-- ------------------------------------------------------------------ бизнес
TEAM_BANKER = DarkRP.createJob("Банкир", {
    color = Color(170, 190, 150),
    model = {
        "models/player/group01/male_07.mdl",
        "models/player/group03/female_01.mdl",
    },
    description = [[Сотрудник банка: принимает вклады и выдаёт кредиты (нужен банковский аддон). Самая спокойная высокая зарплата в городе — пока кто-нибудь не ограбит банк.]],
    weapons = {},
    command = "banker",
    max = 2,
    salary = 130,
    admin = 0,
    vote = false,
    hasLicense = false,
    candemote = true,
    category = "Бизнес",
    sortOrder = 1,
})

TEAM_GUNDEALER = DarkRP.createJob("Оружейный дилер", {
    color = Color(205, 180, 90),
    model = {
        "models/player/group01/male_05.mdl",
        "models/player/group01/male_02.mdl",
    },
    description = [[Легальный продавец оружия. Покупает ящики поставок во F4 и продаёт стволы горожанам — по лицензии или без. Держать магазин под охраной обязан сам.]],
    weapons = { "weapon_falls_p92" },
    command = "gundealer",
    max = 2,
    salary = 95,
    admin = 0,
    vote = false,
    hasLicense = true,
    candemote = true,
    ammo = { ["pistol"] = 90 },
    category = "Бизнес",
    sortOrder = 2,
})

-- ------------------------------------------------------------------ государство
TEAM_MAYOR = DarkRP.createJob("Мэр", {
    color = Color(120, 140, 200),
    model = {
        "models/player/group01/male_07.mdl",
        "models/player/group03/female_01.mdl",
    },
    description = [[Глава города. Назначает законы, может увольнять чиновников и вводить локдаун. Избирается голосованием. Главная мишень всех банд города.]],
    weapons = { "weapon_falls_p92" },
    command = "mayor",
    max = 1,
    salary = 250,
    admin = 0,
    vote = true,
    hasLicense = true,
    candemote = false,
    ammo = { ["pistol"] = 60 },
    category = "Государственные",
    sortOrder = 1,
})

TEAM_CHIEF = DarkRP.createJob("Начальник полиции", {
    color = Color(90, 120, 205),
    model = {
        "models/player/group01/male_01.mdl",
        "models/player/group01/male_03.mdl",
    },
    description = [[Командует патрульными и спецназом, отвечает мэру за порядок. Выдаёт оружие подчинённым со складов участка и ведёт дела о крупных преступлениях.]],
    weapons = { "weapon_stunstick", "weapon_falls_cuffs", "weapon_falls_p92" },
    command = "chief",
    max = 1,
    salary = 185,
    admin = 0,
    vote = true,
    hasLicense = true,
    candemote = true,
    ammo = { ["pistol"] = 120 },
    category = "Государственные",
    sortOrder = 2,
})

TEAM_SWAT = DarkRP.createJob("Спецназ", {
    color = Color(70, 95, 160),
    model = {
        "models/player/group01/male_02.mdl",
        "models/player/group01/male_05.mdl",
        "models/player/group01/male_09.mdl",
    },
    description = [[Штурмовое подразделение: зачистка банд, освобождение заложников, охрана мэра. Полный автомат, наручники и право первым заходить в перестрелку.]],
    weapons = { "weapon_stunstick", "weapon_falls_cuffs", "weapon_falls_smg", "weapon_falls_p92" },
    command = "swat",
    max = 4,
    salary = 155,
    admin = 0,
    vote = false,
    hasLicense = true,
    candemote = true,
    ammo = { ["smg1"] = 150, ["pistol"] = 60 },
    category = "Государственные",
    sortOrder = 3,
})

TEAM_POLICE = DarkRP.createJob("Патрульный", {
    color = Color(105, 135, 210),
    model = {
        "models/player/group01/male_01.mdl",
        "models/player/group01/male_04.mdl",
        "models/player/group01/male_08.mdl",
        "models/player/group03/female_04.mdl",
    },
    description = [[Уличная полиция: патрули, проверка документов, доставление нарушителей в участок. Наручники — основной инструмент, дубинка — аргумент.]],
    weapons = { "weapon_stunstick", "weapon_falls_cuffs", "weapon_falls_p92" },
    command = "police",
    max = 6,
    salary = 120,
    admin = 0,
    vote = false,
    hasLicense = true,
    candemote = true,
    ammo = { ["pistol"] = 90 },
    category = "Государственные",
    sortOrder = 4,
})

-- ------------------------------------------------------------------ криминал
TEAM_MOBBOSS = DarkRP.createJob("Главарь мафии", {
    color = Color(175, 70, 60),
    model = {
        "models/player/group01/male_09.mdl",
        "models/player/group01/male_06.mdl",
    },
    description = [[Глава единственной настоящей банды города. Держит гангстеров, крышует бизнес и объявляет войны. Избирается голосованием бандитов.]],
    weapons = { "weapon_falls_lockpick", "weapon_falls_p92", "weapon_falls_smg" },
    command = "mobboss",
    max = 1,
    salary = 170,
    admin = 0,
    vote = true,
    hasLicense = false,
    candemote = true,
    ammo = { ["pistol"] = 90, ["smg1"] = 120 },
    category = "Криминал",
    sortOrder = 1,
})

TEAM_GANGSTER = DarkRP.createJob("Гангстер", {
    color = Color(185, 85, 70),
    model = {
        "models/player/group01/male_03.mdl",
        "models/player/group01/male_05.mdl",
        "models/player/group01/male_08.mdl",
        "models/player/group03/female_05.mdl",
    },
    description = [[Рядовой бандит: ограбления, рэкет, взлом дверей и запугивание конкурентов. Дробовик и отмычка — рабочий набор.]],
    weapons = { "weapon_falls_lockpick", "weapon_falls_shotgun", "weapon_falls_p92" },
    command = "gangster",
    max = 5,
    salary = 105,
    admin = 0,
    vote = false,
    hasLicense = false,
    candemote = true,
    ammo = { ["buckshot"] = 24, ["pistol"] = 60 },
    category = "Криминал",
    sortOrder = 2,
})

TEAM_PICKPOCKET = DarkRP.createJob("Вор-карманник", {
    color = Color(195, 130, 80),
    model = {
        "models/player/group01/male_04.mdl",
        "models/player/group03/female_06.mdl",
    },
    description = [[Тихий вор: вскрывает замки наручников и дверей, обчищает карманы прохожих. Оружия нет — только руки, отмычка и ноги.]],
    weapons = { "weapon_falls_lockpick" },
    command = "pickpocket",
    max = 4,
    salary = 45,
    admin = 0,
    vote = false,
    hasLicense = false,
    candemote = true,
    category = "Криминал",
    sortOrder = 3,
})

TEAM_GUNSMITH = DarkRP.createJob("Нелегальный оружейник", {
    color = Color(200, 140, 60),
    model = {
        "models/player/group01/male_08.mdl",
        "models/player/group01/male_02.mdl",
    },
    description = [[Теневая мастерская: собирает автоматы из поставок и продаёт их бандам без лицензии и следов. Рискует больше дилера — зарабатывает больше.]],
    weapons = { "weapon_falls_lockpick", "weapon_falls_rifle" },
    command = "gunsmith",
    max = 2,
    salary = 145,
    admin = 0,
    vote = false,
    hasLicense = false,
    candemote = true,
    ammo = { ["ar2"] = 120 },
    category = "Криминал",
    sortOrder = 4,
})

TEAM_METHCOOK = DarkRP.createJob("Варщик", {
    color = Color(150, 170, 95),
    model = {
        "models/player/group01/male_06.mdl",
        "models/player/group01/male_07.mdl",
    },
    description = [[Варит дурманящее зелье в подпольной лаборатории и продаёт продукт через посредников. Нужен аддон лабораторий для полного цикла; полиция выходит на след по запаху. Это запрещено законом.]],
    weapons = { "weapon_falls_lockpick", "weapon_falls_p92" },
    command = "methcook",
    max = 3,
    salary = 190,
    admin = 0,
    vote = false,
    hasLicense = false,
    candemote = true,
    ammo = { ["pistol"] = 60 },
    category = "Криминал",
    sortOrder = 5,
})
