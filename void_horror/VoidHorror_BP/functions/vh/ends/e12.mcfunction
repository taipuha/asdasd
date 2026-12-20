kill @e[type=voidhorror:hollow,r=50]
execute if score @s vh_fog matches 1 run function vh/fog_pop
playsound voidhorror.vanish @s ~ ~ ~ 0.9 1
function vh/fear_up
function vh/reset_timer
scoreboard players set @s vh_state 0
