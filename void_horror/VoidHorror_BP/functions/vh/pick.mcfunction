scoreboard players random @s vh_pick 1 15
execute if score @s vh_fear matches ..14 if score @s vh_pick matches 7..15 run scoreboard players random @s vh_pick 1 6
execute if score @s vh_fear matches 15..34 if score @s vh_pick matches 11..15 run scoreboard players random @s vh_pick 1 10
execute if score @s vh_fear matches 35..54 if score @s vh_pick matches 14..15 run scoreboard players random @s vh_pick 1 13
execute if score @s vh_pick = @s vh_last run scoreboard players add @s vh_pick 1
execute if score @s vh_fear matches ..14 if score @s vh_pick matches 7.. run scoreboard players set @s vh_pick 1
execute if score @s vh_fear matches 15..34 if score @s vh_pick matches 11.. run scoreboard players set @s vh_pick 1
execute if score @s vh_fear matches 35..54 if score @s vh_pick matches 14.. run scoreboard players set @s vh_pick 1
execute if score @s vh_fear matches 55.. if score @s vh_pick matches 16.. run scoreboard players set @s vh_pick 1
scoreboard players operation @s vh_last = @s vh_pick
function vh/dispatch
