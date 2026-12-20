scoreboard players set @s vh_state 10
scoreboard players set @s vh_state_t 110
effect @s freezing 8 0 true
effect @s slowness 7 0 true
playsound voidhorror.cold @s ~ ~ ~ 1 1
particle voidhorror:frost ~ ~ ~
titleraw @s subtitle {"rawtext":[{"text":"§bслишком холодно..."}]}
