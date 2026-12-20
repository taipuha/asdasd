kill @e[type=voidhorror:stalker,r=50]
execute if score @s vh_fog matches 1 run function vh/fog_pop
playsound voidhorror.vanish @s ~ ~ ~ 0.9 0.9
effect @s darkness 3 0 true
function vh/fear_up
function vh/reset_timer
scoreboard players set @s vh_state 0
