effect @s blindness 1 0 true
scoreboard players random @s vh_aux 1 3
execute if score @s vh_aux matches1 run playsound voidhorror.static @s ~ ~ ~ 0.4 1.1
execute if score @s vh_aux matches2 run playsound voidhorror.static @s ~ ~ ~ 0.4 0.85
