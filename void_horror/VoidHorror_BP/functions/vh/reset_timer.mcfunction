scoreboard players random @s vh_timer 600 1400
scoreboard players operation @s vh_f2 = @s vh_fear
scoreboard players operation @s vh_f2 *= #five vh_f2
scoreboard players operation @s vh_timer -= @s vh_f2
execute if score @s vh_timer matches ..199 run scoreboard players set @s vh_timer 300
