execute if score @s vh_state matches 0 run tellraw @s {"rawtext":[{"text":"§7Статус: §aтишина§7 — ожидание следующего события"}]}
execute if score @s vh_state matches 1..15 run tellraw @s {"rawtext":[{"text":"§7Статус: §cсобытие уже идёт§7 — дождись его конца или сделай очистку"}]}
execute if score @s vh_fear matches ..14 run tellraw @s {"rawtext":[{"text":"§7Страх: §aранний§7 — откр события 1-6 (шёпот, статуи, рёв)"}]}
execute if score @s vh_fear matches 15..34 run tellraw @s {"rawtext":[{"text":"§7Страх: §eсредний§7 — открыт скример, ползуны, заморозка"}]}
execute if score @s vh_fear matches 35..54 run tellraw @s {"rawtext":[{"text":"§7Страх: §6тяжёлый§7 — охота Странника и фазовый Полый"}]}
execute if score @s vh_fear matches 55.. run tellraw @s {"rawtext":[{"text":"§7Страх: §4КОШМАР§7 — трое, «свет погас», засада"}]}
execute if score @s vh_fog matches 1 run tellraw @s {"rawtext":[{"text":"§7Туман: §bактивен"}]}
execute if score @s vh_fog matches 0 run tellraw @s {"rawtext":[{"text":"§7Туман: §7нет"}]}
