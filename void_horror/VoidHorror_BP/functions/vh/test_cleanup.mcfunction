kill @e[type=voidhorror:stalker,r=40]
kill @e[type=voidhorror:crawler,r=40]
kill @e[type=voidhorror:hollow,r=40]
kill @e[type=voidhorror:watcher,r=40]
kill @e[type=voidhorror:face,r=10]
execute if score @s vh_fog matches 1 run function vh/fog_pop
effect @s clear
camerashake stop @s
scoreboard players set @s vh_state 0
scoreboard players set @s vh_state_t 0
function vh/reset_timer
tellraw @s {"rawtext":[{"text":"§a[ПУСТОТА] Очистка завершена: мобы убиты, туман снят, эффекты сняты, таймер сброшен"}]}
tellraw @s {"rawtext":[{"text":"§7(команда снимает ВСЕ эффекты с игрока — в том числе зелья)"}]}
