--[[ FALLS RP — диагностика транспортного рескина. Только чтение, ничего не меняет. ]]
local ACCENT = Color(204, 0, 0)
local function Msg(...) MsgC(ACCENT, "[FALLS TRANSPORT] ") print(string.format(...)) end
local PREFIXES = { "vehicles/", "models/vehicles/" }

concommand.Add("falls_transport_scan", function()
	local n = 0
	for _, p in ipairs(PREFIXES) do
		for _ in ipairs(file.Find("materials/" .. p .. "*.vmt", "GAME")) do n = n + 1 end
	end
	Msg("vmt-файлов по префиксам транспорта: ", n)
	Msg("наших текстур: ", #file.Find("materials/falls_transport/*.vtf", "GAME"))
end)

concommand.Add("falls_transport_stats", function()
	for _, c in ipairs({ "mat_picmip", "r_rootlod", "mat_reducefillrate", "r_shadows", "mat_hdr_level" }) do
		local cv = GetConVar(c)
		if IsValid(cv) then Msg(string.format("%-22s = %s", c, tostring(cv:GetInt()))) end
	end
end)
