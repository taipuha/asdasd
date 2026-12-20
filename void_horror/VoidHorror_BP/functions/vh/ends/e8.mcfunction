kill @e[type=voidhorror:crawler,r=35]
playsound voidhorror.vanish @s ~ ~ ~ 0.8 1.4
effect @s darkness 3 0 true
function vh/fear_up
function vh/reset_timer
scoreboard players set @s vh_state 0
