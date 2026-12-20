playsound voidhorror.breath @s ^0 ^0 ^-2 1 0.85
playsound voidhorror.footstep @s ^2 ^0 ^-2 0.9 1
effect @s darkness 3 0 true
titleraw @s subtitle {"rawtext":[{"text":"§7он сейчас позади..."}]}
function vh/fear_up
function vh/reset_timer
scoreboard players set @s vh_state 0
