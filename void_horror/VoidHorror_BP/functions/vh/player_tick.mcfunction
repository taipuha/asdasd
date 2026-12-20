execute if score @s vh_state matches 1.. run scoreboard players remove @s vh_state_t 1
execute if score @s vh_state matches 1.. if score @s vh_state_t matches ..0 run function vh/state_end
execute if score @s vh_state matches 3 if entity @e[type=voidhorror:watcher,r=6,c=1] run function vh/watcher_caught
execute if score @s vh_state matches 9 if entity @e[type=voidhorror:watcher,r=6,c=1] run function vh/behind_caught
execute if score @s vh_state matches 11 if entity @e[type=voidhorror:stalker,r=5,c=1] run function vh/stalk_caught
execute if score @s vh_state matches 12 if entity @e[type=voidhorror:hollow,r=5,c=1] run function vh/phase_caught
execute if score @s vh_state matches 13 if entity @e[type=voidhorror:watcher,r=7,c=1] run function vh/crowd_caught
execute if score @s vh_state matches 0 if score @s vh_fog matches 1 run function vh/fog_pop
