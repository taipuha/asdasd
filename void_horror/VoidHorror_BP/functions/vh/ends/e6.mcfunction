scoreboard players random @s vh_aux 1 6
execute if score @s vh_aux matches1 run playsound voidhorror.laugh2 @s ^10 ^0 ^8 1 1
execute if score @s vh_aux matches2 run playsound voidhorror.laugh2 @s ^-10 ^0 ^8 1 1.1
execute if score @s vh_aux matches3 run playsound voidhorror.laugh2 @s ^0 ^0 ^-12 0.95 0.9
execute if score @s vh_aux matches4 run playsound voidhorror.laugh2 @s ^14 ^0 ^-3 1 1.05
execute if score @s vh_aux matches5 run playsound voidhorror.laugh2 @s ^-14 ^0 ^-3 1 0.95
execute if score @s vh_aux matches6 run playsound voidhorror.laugh2 @s ^0 ^0 ^13 0.95 1.15
title @s title §4ОНИ СМЕЮТСЯ
camerashake add @s 1.0 0.5 rotational
function vh/fear_up
function vh/reset_timer
scoreboard players set @s vh_state 0
