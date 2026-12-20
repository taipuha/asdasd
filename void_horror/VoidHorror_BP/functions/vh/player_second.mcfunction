execute if score @s vh_state matches 0 run scoreboard players remove @s vh_timer 1
execute if score @s vh_state matches 0 if score @s vh_timer matches ..0 run function vh/pick
execute if score @s vh_state matches 0 if score @s vh_timer matches 200.. run function vh/ambient_roll
execute if score @s vh_state matches 4 run function vh/static_flicker
execute if score @s vh_state matches 11 run function vh/stalk_watch
execute if score @s vh_state matches 12 if entity @e[type=voidhorror:hollow,r=30,c=1] unless entity @e[type=voidhorror:hollow,r=6,c=1] run function vh/phase_hop
execute if score @s vh_state matches 14 run function vh/blackout_heart
