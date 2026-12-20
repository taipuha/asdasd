scoreboard players set @s vh_state 8
scoreboard players set @s vh_state_t 260
summon voidhorror:crawler ~ ~ ~
summon voidhorror:crawler ~ ~ ~
summon voidhorror:crawler ~ ~ ~
scoreboard players random @s vh_aux 1 6
execute if score @s vh_aux matches1 run tp @e[type=voidhorror:crawler,r=8] ^0 ^0 ^11
execute if score @s vh_aux matches2 run tp @e[type=voidhorror:crawler,r=8] ^10 ^0 ^9
execute if score @s vh_aux matches3 run tp @e[type=voidhorror:crawler,r=8] ^-10 ^0 ^9
execute if score @s vh_aux matches4 run tp @e[type=voidhorror:crawler,r=8] ^13 ^0 ^-2
execute if score @s vh_aux matches5 run tp @e[type=voidhorror:crawler,r=8] ^-13 ^0 ^-2
execute if score @s vh_aux matches6 run tp @e[type=voidhorror:crawler,r=8] ^0 ^0 ^-13
playsound voidhorror.scream2 @s ~ ~ ~ 1 0.7
effect @s darkness 6 0 true
particle voidhorror:ash ~ ~ ~
titleraw @s subtitle {"rawtext":[{"text":"§4что-то ползёт к тебе..."}]}
