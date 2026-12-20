playsound voidhorror.whisper1 @s ^5 ^0 ^5 0.8 0.95
playsound voidhorror.whisper3 @s ^-4 ^0 ^3 0.7 1.1
effect @s darkness 3 0 true
function vh/fear_up
function vh/reset_timer
scoreboard players set @s vh_state 0
