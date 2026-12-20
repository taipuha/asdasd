scoreboard players set @s vh_state 9
scoreboard players set @s vh_state_t 100
titleraw @s subtitle {"rawtext":[{"text":"§8позади тебя..."}]}
playsound voidhorror.whisper2 @s ^0 ^0 ^-2 1 1
summon voidhorror:watcher ~ ~ ~
tp @e[type=voidhorror:watcher,r=6,c=1] ^0 ^0 ^-5
playsound voidhorror.appear @s ~ ~ ~ 0.6 0.6
