playsound voidhorror.appear @s ~ ~ ~ 0.75 1.1
particle voidhorror:wisp ~ ~ ~
scoreboard players random @s vh_aux 1 6
execute if score @s vh_aux matches1 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=30,c=1] ^0 ^1.5 ^6.5
execute if score @s vh_aux matches2 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=30,c=1] ^5 ^1.5 ^4.5
execute if score @s vh_aux matches3 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=30,c=1] ^-5 ^1.5 ^4.5
execute if score @s vh_aux matches4 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=30,c=1] ^6 ^1.5 ^-1
execute if score @s vh_aux matches5 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=30,c=1] ^-6 ^1.5 ^-1
execute if score @s vh_aux matches6 run execute rotated ~ 0 run tp @e[type=voidhorror:hollow,r=30,c=1] ^0 ^1.5 ^-6.5
