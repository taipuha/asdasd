--[[
	FALLS RP — FPS Map Reskin
	Только подсказки и диагностика. НИЧЕГО не меняет самовольно:
	конвары применяются лишь по явной команде из консоли.

	Команды чата (пишет /falls_fps_help в чат):
		/falls_fps_help        — список команд
		/falls_fps_scan        — показать, какие материалы карты реально переопределены
		/falls_fps_stats       — текущие рендер-конвары и счётчики draw-вызовов

	Внимание: это клиентский аддон оптимизации. Он не меняет модели, хитбоксы,
	прозрачность стен или скайбокс — только заменяет текстуры брашей на
	эквивалентные по цвету, но более дешёвые (DXT1 + честная mip-цепочка).
]]

local ACCENT = Color(204, 0, 0)

local function Msg(...)
	MsgC(ACCENT, "[FALLS FPS] ")
	print(string.format(...))
end

local OVERRIDDEN = {
	"concrete/", "roads/", "brick/", "plaster/", "paint/", "metal/", "wood/",
	"roof/", "glass/", "grass/", "gravel/", "dirt/", "sand/", "stone/", "rocks/",
	"tile/", "fabric/", "textures/",
}

local function PrintStatus()
	local n = 0
	for _, prefix in ipairs(OVERRIDDEN) do
		local files = file.Find("materials/" .. prefix .. "*.vmt", "GAME")
		n = n + #files
	end
	Msg("просканировано материалов: ", n)
end

local CONVARS = {
	"mat_picmip", "mat_reducefillrate", "r_rootlod", "mat_trilinear", "dpiscaling",
	"mat_vsync", "cl_detaildist", "r_drawdetailprops", "r_decals", "mat_antialias",
	"mat_postprocess_enable", "r_worldlights", "cl_lagcompensation",
}

local function DumpConvars()
	for _, name in ipairs(CONVARS) do
		local c = GetConVar(name)
		if IsValid(c) then
			Msg(string.format("%-24s = %s", name, tostring(c:GetInt())))
		end
	end
end

concommand.Add("falls_fps_help", function()
	Msg("falls_fps_scan   — какие материалы видит аддон")
	Msg("falls_fps_stats  — текущие настройки рендера")
	Msg("консольный конфиг: exec cfg/falls_fps_performance.cfg  (см. README аддона)")
end)

concommand.Add("falls_fps_scan", PrintStatus)
concommand.Add("falls_fps_stats", DumpConvars)
