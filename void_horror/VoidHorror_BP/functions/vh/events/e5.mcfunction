scoreboard players set @s vh_state 5
scoreboard players set @s vh_state_t 40
scoreboard players random @s vh_aux 1 6
execute if score @s vh_aux matches1 run playsound voidhorror.roar @s ^0 ^0 ^18 1 1
execute if score @s vh_aux matches2 run playsound voidhorror.roar @s ^14 ^0 ^12 1 1.1
execute if score @s vh_aux matches3 run playsound voidhorror.roar @s ^-14 ^0 ^12 0.95 0.9
execute if score @s vh_aux matches4 run playsound voidhorror.roar @s ^18 ^0 ^-6 1 1.05
execute if score @s vh_aux matches5 run playsound voidhorror.roar @s ^-18 ^0 ^-6 0.95 0.95
execute if score @s vh_aux matches6 run playsound voidhorror.roar @s ^0 ^0 ^-17 1 1.15
camerashake add @s 1.2 0.5 rotational
titleraw @s subtitle {"rawtext":[{"text":"§4что-то ревёт вдали..."}]}
