kill @e[type=voidhorror:watcher,r=30]
playsound voidhorror.vanish @s ~ ~ ~ 1 1.1
camerashake add @s 1.0 0.5 rotational
effect @s darkness 3 0 true
function vh/fear_up
function vh/reset_timer
scoreboard players set @s vh_state 0
