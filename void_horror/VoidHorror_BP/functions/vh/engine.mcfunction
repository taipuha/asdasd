execute unless score #vh_load vh_aux matches 1 run function vh/init
execute as @a unless score @s vh_state matches 0.. run function vh/init_player
execute as @a at @s run function vh/player_tick
scoreboard players add #vh_tick vh_aux 1
execute if score #vh_tick vh_aux matches 20.. run function vh/tick_second
