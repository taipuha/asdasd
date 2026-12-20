scoreboard players set @s vh_state 3
scoreboard players set @s vh_state_t 200
summon voidhorror:watcher ~ ~ ~
scoreboard players random @s vh_aux 1 6
execute if score @s vh_aux matches1 run tp @e[type=voidhorror:watcher,r=6,c=1] ^0 ^0 ^16
execute if score @s vh_aux matches2 run tp @e[type=voidhorror:watcher,r=6,c=1] ^11 ^0 ^11
execute if score @s vh_aux matches3 run tp @e[type=voidhorror:watcher,r=6,c=1] ^-11 ^0 ^11
execute if score @s vh_aux matches4 run tp @e[type=voidhorror:watcher,r=6,c=1] ^15 ^0 ^0
execute if score @s vh_aux matches5 run tp @e[type=voidhorror:watcher,r=6,c=1] ^-15 ^0 ^0
execute if score @s vh_aux matches6 run tp @e[type=voidhorror:watcher,r=6,c=1] ^0 ^0 ^-14
playsound voidhorror.appear @s ~ ~ ~ 0.8 0.8
titleraw @s subtitle {"rawtext":[{"text":"§8он смотрит на тебя..."}]}
