scoreboard players set @s vh_state 14
scoreboard players set @s vh_state_t 160
function vh/fog_push_black
time set midnight
weather thunder 90
playsound voidhorror.drone @s ~ ~ ~ 1 0.75
playsound voidhorror.heartbeat @s ~ ~ ~ 1 1
effect @s darkness 12 0 true
titleraw @s subtitle {"rawtext":[{"text":"§0свет погас..."}]}
