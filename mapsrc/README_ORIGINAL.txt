RP FALLS  (rp_falls) - карта для Garry's Mod / DarkRP

УСТАНОВКА
  Сервер:  maps/rp_falls.bsp -> garrysmod/maps/
  Клиент:  тот же файл через FastDL, либо папку rp_falls целиком в garrysmod/addons/
  Все нестандартные материалы и модели уже упакованы внутрь .bsp. Папки materials/ и models/
  лежат отдельно только для редактирования в Hammer и сборки аддона.
  Запуск:  changelevel rp_falls

СОСТАВ АРХИВА
  maps/rp_falls.bsp        готовая карта (VBSP, VVIS, VRAD -final, без утечек)
  mapsrc/rp_falls.vmf      исходник для Hammer
  mapsrc/lights_extra.rad  файл света для VRAD
  frp_detail.vbsp          правила травы; перед компиляцией положить в папку garrysmod/
  materials/, models/      свои текстуры и модели

РАЙОНЫ
  Левый берег  - центр: панельная 5-этажка, мэрия, полиция, площадь, кольцевая дорога.
  За западной стороной кольца, позади многоэтажки, мэрии и участка - гетто.
  Канал и один мост: асфальт на полпути переходит в грунт.
  Правый берег - деревня в сосновом лесу.
  Админ-зона вне карты - 1 бан-комната и 10 одинаковых пустых комнат.

ДВЕРИ
  190 дверей prop_door_rotating. Все закрыты на старте, "Starts Open" выключен, петля на косяке,
  Distance 90, Open Direction - только в одну сторону, в комнату или вдоль стены.

ИМЕНА ДВЕРЕЙ
  Многоэтажка:  apt_entrance_1L/1R, 2L/2R; квартиры apt_101 ... ; санузлы bath_101 ...
  Мэрия:        cityhall_entrance_L/R, mayor_office_L/R
  Полиция:      police_entrance_L/R, police_side_door, police_briefing, police_office_1/2,
                police_office_door, police_armory_door, police_cells_door; камеры cell_door_1..3
  Деревня:      izba_*_door, izba_*_porch_door, house_white_door
  Гетто:        6 домов: e2, e3, e5 (ряд у дороги) и w2, w3, w5 (второй ряд)
                ghetto_<дом>_entrance          подъезд
                ghetto_<дом>_flat_<этаж>A / B  вход в квартиру (32 квартиры, все пустые)
                ghetto_<дом>_room_<этаж>A / B  межкомнатная дверь
                ghetto_<дом>_fire_<этаж>       выход на железную пожарную лестницу
                В w3 квартира 1A - большой зал без перегородки (склад, чёрный рынок).

ТОЧКИ
  spawn_city_01..16 (info_player_start)
  ban_room_spawn, admin_room_01..10_admin, admin_room_01..10_player (info_teleport_destination)

СВЕТ
  Скомпилирован LDR. env_cubemap на карте нет, buildcubemaps не нужен.
