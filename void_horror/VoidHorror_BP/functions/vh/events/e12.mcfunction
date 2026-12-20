scoreboard players set @s vh_state 12
scoreboard players set @s vh_state_t 300
function vh/fog_push_blood
summon voidhorror:hollow ~ ~ ~
scoreboard players random @s vh_aux 1 6
execute if score @s vh_aux matches1 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=8,c=1] ^0 ^1.5 ^10
execute if score @s vh_aux matches2 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=8,c=1] ^8 ^1.5 ^6
execute if score @s vh_aux matches3 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=8,c=1] ^-8 ^1.5 ^6
execute if score @s vh_aux matches4 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=8,c=1] ^10 ^1.5 ^0
execute if score @s vh_aux matches5 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=8,c=1] ^-10 ^1.5 ^0
execute if score @s vh_aux matches6 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=8,c=1] ^0 ^1.5 ^-9
playsound voidhorror.appear @s ~ ~ ~ 0.9 0.8
titleraw @s subtitle {"rawtext":[{"text":"§5он приближается..."}]}
