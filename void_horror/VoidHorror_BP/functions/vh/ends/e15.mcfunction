kill @e[type=voidhorror:crawler,r=35]
kill @e[type=voidhorror:stalker,r=45]
playsound voidhorror.scream1 @s ~ ~ ~ 1 0.9
function vh/fear_up
scoreboard players add @s vh_fear 4
execute if score @s vh_fear matches 101.. run scoreboard players set @s vh_fear 100
function vh/start_face
