kill @e[type=voidhorror:watcher,r=30]
playsound voidhorror.vanish @s ~ ~ ~ 0.9 1.2
function vh/fear_up
function vh/reset_timer
scoreboard players set @s vh_state 0
