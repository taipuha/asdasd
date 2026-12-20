tellraw @s {"rawtext":[{"text":"§8[ПУСТОТА] §7Запуск теста модулей..."}]}
execute if score #vh_load vh_aux matches 1 run tellraw @s {"rawtext":[{"text":"§a[✓] Движок событий запущен"}]}
execute unless score #vh_load vh_aux matches 1 run tellraw @s {"rawtext":[{"text":"§c[✗] Движок не запущен — перезайди в мир"}]}
execute if score @s vh_state matches 0.. run tellraw @s {"rawtext":[{"text":"§a[✓] Счётчики игрока готовы"}]}
playsound voidhorror.scream1 @s ~ ~ ~ 0.7 1.4
tellraw @s {"rawtext":[{"text":"§a[✓] Звуки (только что был крик)"}]}
particle voidhorror:wisp ~ ~ ~
particle voidhorror:ash ~ ~ ~1
tellraw @s {"rawtext":[{"text":"§a[✓] Частицы"}]}
camerashake add @s 1.0 0.5 rotational
tellraw @s {"rawtext":[{"text":"§a[✓] Тряска камеры"}]}
title @s title §5ПУСТОТА
tellraw @s {"rawtext":[{"text":"§a[✓] Титулы"}]}
function vh/fog_push_abyss
tellraw @s {"rawtext":[{"text":"§a[✓] Туман — вокруг стало тёмно-синим"}]}
summon voidhorror:stalker ~ ~ ~
summon voidhorror:crawler ~ ~ ~
summon voidhorror:watcher ~ ~ ~
summon voidhorror:hollow ~ ~ ~
tp @e[type=voidhorror:stalker,r=8,c=1] ^0 ^0 ^7
tp @e[type=voidhorror:crawler,r=8,c=1] ^3 ^0 ^5
tp @e[type=voidhorror:watcher,r=8,c=1] ^-3 ^0 ^5
execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=8,c=1] ^0 ^3.5 ^6
tellraw @s {"rawtext":[{"text":"§a[✓] Модели —4 фигуры стоят перед вами (не бойся, они тестовые)"}]}
tellraw @s {"rawtext":[{"text":"§7Очистка: §e/function vh/test_cleanup §7| Статус: §e/function vh/status"}]}
tellraw @s {"rawtext":[{"text":"§7Случайное событие: §e/function vh/pick §7| Каждое событие: §e/function vh/debug/e1 ... e15"}]}
