scoreboard players set @s vh_state 15
scoreboard players set @s vh_state_t 240
function vh/fog_push_blood
time set midnight
weather thunder 60
summon voidhorror:crawler ~ ~ ~
summon voidhorror:crawler ~ ~ ~
summon voidhorror:stalker ~ ~ ~
scoreboard players random @s vh_aux 1 6
execute if score @s vh_aux matches1 run tp @e[type=voidhorror:crawler,r=8] ^0 ^0 ^10
execute if score @s vh_aux matches2 run tp @e[type=voidhorror:crawler,r=8] ^9 ^0 ^8
execute if score @s vh_aux matches3 run tp @e[type=voidhorror:crawler,r=8] ^-9 ^0 ^8
execute if score @s vh_aux matches4 run tp @e[type=voidhorror:crawler,r=8] ^12 ^0 ^-3
execute if score @s vh_aux matches5 run tp @e[type=voidhorror:crawler,r=8] ^-12 ^0 ^-3
execute if score @s vh_aux matches6 run tp @e[type=voidhorror:crawler,r=8] ^0 ^0 ^-12
scoreboard players random @s vh_aux 1 6
execute if score @s vh_aux matches1 run tp @e[type=voidhorror:stalker,r=8,c=1] ^0 ^0 ^16
execute if score @s vh_aux matches2 run tp @e[type=voidhorror:stalker,r=8,c=1] ^13 ^0 ^11
execute if score @s vh_aux matches3 run tp @e[type=voidhorror:stalker,r=8,c=1] ^-13 ^0 ^11
execute if score @s vh_aux matches4 run tp @e[type=voidhorror:stalker,r=8,c=1] ^15 ^0 ^-5
execute if score @s vh_aux matches5 run tp @e[type=voidhorror:stalker,r=8,c=1] ^-15 ^0 ^-5
execute if score @s vh_aux matches6 run tp @e[type=voidhorror:stalker,r=8,c=1] ^0 ^0 ^-14
playsound voidhorror.roar @s ~ ~ ~ 1 1
playsound voidhorror.scream2 @s ~ ~ ~ 0.8 0.7
effect @s darkness 5 0 true
title @s title §4§lТЕБЯ НАШЛИ
camerashake add @s 1.5 0.5 rotational
