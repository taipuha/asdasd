FALLS RP — FPS-рескин транспорта (патрульные, такси, скорая)
===========================================================

  materials/falls_transport/*.vtf   9 текстур (кузовной лак с металмиком,
                                    колёсные диски, протектор, салон, карбон)
  materials/vehicles/.../*.vmt      18 переопределений типовых путей
  lua/autorun/client/falls_transport.lua  диагностика (falls_transport_scan)

Что даёт FPS на машинах: у vehicle-материалов обычно стоит $bumpmap + $phong +
$envmap — это LightingGeneric c нормалью и отражениями. После переопределения
материал становится чистым VertexLitGeneric с одной DXT1-текстурой.

Стёкла и фары НЕ перекрываем намеренно: прозрачные заменки текстур запрещены
правилами сервера, а $translucent к тому же добавляет второй проход отрисовки.

Как прогнать по своему авто-паку (LSCS / Cars / реальные имена путей):
  python -m reskin_tools.lite_addon ../addons/myvehicles -o ../addons/myvehicles_fps --max-texture 512
На тестовом авто-паке: 69.34 MiB -> 1.67 MiB (-97.6%).
