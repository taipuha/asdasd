scoreboard players set @s vh_state 6
scoreboard players set @s vh_state_t 90
scoreboard players random @s vh_aux 1 6
execute if score @s vh_aux matches1 run playsound voidhorror.laugh1 @s ^12 ^0 ^10 0.9 1
execute if score @s vh_aux matches2 run playsound voidhorror.laugh1 @s ^-12 ^0 ^10 0.9 1.1
execute if score @s vh_aux matches3 run playsound voidhorror.laugh1 @s ^0 ^0 ^-14 0.85 0.9
execute if score @s vh_aux matches4 run playsound voidhorror.laugh1 @s ^16 ^0 ^-4 0.9 1.05
execute if score @s vh_aux matches5 run playsound voidhorror.laugh1 @s ^-16 ^0 ^-4 0.9 0.95
execute if score @s vh_aux matches6 run playsound voidhorror.laugh1 @s ^0 ^0 ^15 0.85 1.15
camerashake add @s 0.7 0.4 rotational
titleraw @s subtitle {"rawtext":[{"text":"§4ты смешной..."}]}
