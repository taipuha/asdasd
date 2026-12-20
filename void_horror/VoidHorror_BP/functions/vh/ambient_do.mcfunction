scoreboard players random @s vh_aux 1 7
execute if score @s vh_aux matches1 run playsound voidhorror.creak @s ~ ~ ~ 0.7 1
execute if score @s vh_aux matches2 run playsound voidhorror.drone @s ~ ~ ~ 0.25 1.3
execute if score @s vh_aux matches3 run playsound voidhorror.whisper2 @s ^4 ^0 ^5 0.55 1
execute if score @s vh_aux matches4 run playsound voidhorror.footstep @s ^0 ^0 ^-3 0.8 1
execute if score @s vh_aux matches5 run titleraw @s subtitle {"rawtext":[{"text":"§8кажется, вы не один..."}]}
execute if score @s vh_aux matches6 run particle voidhorror:wisp ^5 ^1 ^5
execute if score @s vh_aux matches7 run playsound voidhorror.heartbeat @s ~ ~ ~ 0.45 1
