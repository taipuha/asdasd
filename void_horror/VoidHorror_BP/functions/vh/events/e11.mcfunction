scoreboard players set @s vh_state 11
scoreboard players set @s vh_state_t 500
function vh/fog_push_abyss
summon voidhorror:stalker ~ ~ ~
scoreboard players random @s vh_aux 1 6
execute if score @s vh_aux matches1 run tp @e[type=voidhorror:stalker,r=6,c=1] ^0 ^0 ^17
execute if score @s vh_aux matches2 run tp @e[type=voidhorror:stalker,r=6,c=1] ^12 ^0 ^12
execute if score @s vh_aux matches3 run tp @e[type=voidhorror:stalker,r=6,c=1] ^-12 ^0 ^12
execute if score @s vh_aux matches4 run tp @e[type=voidhorror:stalker,r=6,c=1] ^16 ^0 ^-4
execute if score @s vh_aux matches5 run tp @e[type=voidhorror:stalker,r=6,c=1] ^-16 ^0 ^-4
execute if score @s vh_aux matches6 run tp @e[type=voidhorror:stalker,r=6,c=1] ^0 ^0 ^-15
playsound voidhorror.drone @s ~ ~ ~ 0.8 0.9
titleraw @s subtitle {"rawtext":[{"text":"§8он уже здесь..."}]}
