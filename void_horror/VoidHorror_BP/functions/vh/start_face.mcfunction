kill @e[type=voidhorror:face,r=4]
execute positioned ~ ~1.4 ~ run summon voidhorror:face ~ ~ ~
execute positioned ~ ~1.4 ~ run tp @e[type=voidhorror:face,r=3,c=1] ^0 ^0 ^1.1
playsound voidhorror.scream1 @s ~ ~ ~ 1 1
camerashake add @s 2.0 0.7 rotational
particle voidhorror:blood_mist ~ ~ ~
scoreboard players random @s vh_aux 1 4
execute if score @s vh_aux matches1 run title @s title §4§lОН ЗДЕСЬ
execute if score @s vh_aux matches2 run title @s title §4§lНЕ СМОТРИ
execute if score @s vh_aux matches3 run title @s title §c§lЯ ТЕБЯ ВИЖУ
execute if score @s vh_aux matches4 run title @s title §4§lБЕГИ
scoreboard players set @s vh_state 7
scoreboard players set @s vh_state_t 16
