scoreboard players set @s vh_state 1
scoreboard players set @s vh_state_t 90
scoreboard players random @s vh_aux 1 3
execute if score @s vh_aux matches1 run playsound voidhorror.whisper1 @s ~ ~ ~ 0.9 1
execute if score @s vh_aux matches2 run playsound voidhorror.whisper2 @s ~ ~ ~ 0.9 1
execute if score @s vh_aux matches3 run playsound voidhorror.whisper3 @s ~ ~ ~ 0.9 1
titleraw @s subtitle {"rawtext":[{"text":"§8шёпот... откуда шёпот?"}]}
