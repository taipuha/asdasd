scoreboard players set @s vh_state 13
scoreboard players set @s vh_state_t 240
function vh/fog_push_black
summon voidhorror:watcher ~ ~ ~
summon voidhorror:watcher ~ ~ ~
summon voidhorror:watcher ~ ~ ~
tp @e[type=voidhorror:watcher,r=8,c=1] ^13 ^0 ^9
tp @e[type=voidhorror:watcher,r=8,c=1] ^-12 ^0 ^7
tp @e[type=voidhorror:watcher,r=8,c=1] ^0 ^0 ^-13
playsound voidhorror.roar @s ~ ~ ~ 0.6 0.8
playsound voidhorror.drone @s ~ ~ ~ 0.5 0.8
titleraw @s subtitle {"rawtext":[{"text":"§8они здесь. все трое."}]}
