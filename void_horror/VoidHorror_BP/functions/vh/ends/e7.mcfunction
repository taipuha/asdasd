kill @e[type=voidhorror:face,r=5]
playsound voidhorror.vanish @s ~ ~ ~ 0.7 1.3
effect @s darkness 2 0 true
execute if score @s vh_fog matches 1 run function vh/fog_pop
function vh/fear_up
function vh/reset_timer
scoreboard players set @s vh_state 0
