playsound voidhorror.roar @s ~ ~ ~ 1 0.85
camerashake add @s 1.5 0.6 rotational
function vh/fear_up
scoreboard players add @s vh_fear 4
execute if score @s vh_fear matches 101.. run scoreboard players set @s vh_fear 100
function vh/start_face
