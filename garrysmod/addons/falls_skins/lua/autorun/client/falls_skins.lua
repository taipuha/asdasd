--[[ FALLS RP — диагностика скин-рескина. Только чтение. ]]
local ACCENT = Color(204, 0, 0)
local function Msg(...) MsgC(ACCENT, "[FALLS SKINS] ") print(string.format(...)) end

concommand.Add("falls_skins_scan", function()
	local own = file.Find("materials/falls_skins/*.vtf", "GAME")
	Msg("наших текстур в паке: ", #own)
	local heavy = 0
	for _, f in ipairs(file.Find("materials/models/*.vmt", "GAME")) do heavy = heavy + 1 end
	Msg("материалов models/ в GAME: ", heavy, "  (совпадут только те пути, что есть в аддоне)")
end)

-- Никакой замены моделей/скинов других игроков здесь нет намеренно:
-- это было бы изменением чужого внешнего вида, а не оптимизацией.
