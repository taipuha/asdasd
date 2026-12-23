-- Внутриигровая проверка карты. Только для CI, игрокам не ставить.
local CELL, SUB = 12, 6
local HMIN, HMAX = Vector(-16, -16, 0), Vector(16, 16, 72)

local function run()
    local data = util.JSONToTable(file.Read("zarechye_mapdata.json", "DATA"))
    local res = { map = game.GetMap(), fail = {} }
    local function fail(s) if #res.fail < 80 then res.fail[#res.fail + 1] = s end end

    -- модели, двери, энтити
    local bad = {}
    for _, m in ipairs(data.models) do
        if not file.Exists(m, "GAME") or not util.IsValidModel(m) then bad[#bad + 1] = m end
    end
    res.models_checked, res.models_invalid = #data.models, bad
    res.prop_doors = #ents.FindByClass("prop_door_rotating")
    res.spawn_entities = #ents.FindByClass("info_player_start")
    res.lua_entities = #ents.GetAll()
    res.edicts = ents.GetEdictCount and ents.GetEdictCount() or -1
    local veh = 0
    for _, e in ipairs(ents.GetAll()) do
        if e:IsVehicle() or string.find(e:GetClass(), "vehicle") then veh = veh + 1 end
    end
    res.vehicle_entities = veh

    local function solidFilter(e)
        local c = IsValid(e) and e:GetClass() or ""
        if c == "prop_door_rotating" or c == "func_door_rotating" or e:IsPlayer() then return false end
        return true
    end
    local function hull(a, b)
        return util.TraceHull({ start = a, endpos = b, mins = HMIN, maxs = HMAX,
            mask = MASK_PLAYERSOLID, filter = solidFilter })
    end

    -- точки появления
    local stuck = 0
    for _, e in ipairs(ents.FindByClass("info_player_start")) do
        local p = e:GetPos() + Vector(0, 0, 1)
        if hull(p, p).StartSolid then stuck = stuck + 1 fail("spawn stuck " .. tostring(p)) end
    end
    res.spawns_stuck = stuck

    -- дыры: сверху вниз по всей площади обязана быть поверхность
    local holes = 0
    for x = -3680, 3680, 64 do
        for y = -2272, 2272, 64 do
            local tr = util.TraceLine({ start = Vector(x, y, 1700), endpos = Vector(x, y, -270), mask = MASK_PLAYERSOLID_BRUSHONLY + CONTENTS_WATER })
            if not tr.Hit then holes = holes + 1 if holes < 6 then fail("hole " .. x .. " " .. y) end end
        end
        coroutine.yield()
    end
    res.ground_holes = holes

    -- обход игровой hull-коллизией (ходьба: ступень 18, без прыжков)
    local function step(p, dx, dy)
        for _ = 1, CELL / SUB do
            local up = hull(p, p + Vector(0, 0, 18))
            if up.StartSolid then return end
            local fwd = hull(up.HitPos, up.HitPos + Vector(dx * SUB, dy * SUB, 0))
            if fwd.Fraction < 1 or fwd.StartSolid then return end
            local dn = hull(fwd.HitPos, fwd.HitPos - Vector(0, 0, 18 + 200))
            if not dn.Hit or dn.StartSolid or dn.HitNormal.z < 0.7 then return end
            p = dn.HitPos
            if bit.band(util.PointContents(p + Vector(0, 0, 36)), CONTENTS_WATER) ~= 0 then return end
        end
        return p
    end

    local function flood(start, limit)
        local down = hull(start, start - Vector(0, 0, 64))
        local q, head, seen, n = { down.HitPos }, 1, {}, 0
        local function key(p) return math.floor(p.x / CELL + 0.5) .. ":" .. math.floor(p.y / CELL + 0.5) .. ":" .. math.floor(p.z / 40 + 0.5) end
        seen[key(q[1])] = true
        local dirs = { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }
        local budget = SysTime()
        while head <= #q and n < limit do
            local p = q[head]
            head = head + 1
            n = n + 1
            for _, d in ipairs(dirs) do
                local r = step(p, d[1], d[2])
                if r then
                    local k = key(r)
                    if not seen[k] then
                        seen[k] = true
                        q[#q + 1] = r
                    end
                end
            end
            if SysTime() - budget > 0.05 then coroutine.yield() budget = SysTime() end
        end
        return q
    end

    local t0 = SysTime()
    local spawn = data.spawns[1]
    local nodes = flood(Vector(spawn[1], spawn[2], spawn[3] + 2), 600000)
    res.walk_nodes, res.walk_seconds = #nodes, math.floor(SysTime() - t0)

    -- бакеты для поиска ближайшего узла
    local bucket = {}
    for _, p in ipairs(nodes) do
        local k = math.floor(p.x / 128) .. ":" .. math.floor(p.y / 128)
        bucket[k] = bucket[k] or {}
        table.insert(bucket[k], p)
    end
    local function reached(pos, r, rz)
        for i = -1, 1 do
            for j = -1, 1 do
                for _, p in ipairs(bucket[(math.floor(pos.x / 128) + i) .. ":" .. (math.floor(pos.y / 128) + j)] or {}) do
                    if math.abs(p.x - pos.x) <= r and math.abs(p.y - pos.y) <= r and math.abs(p.z - pos.z) <= rz then return true end
                end
            end
        end
        return false
    end
    local missed = {}
    for _, t in ipairs(data.targets) do
        local pos = Vector(t.pos[1], t.pos[2], t.pos[3])
        local rz = t.name == "forest_north" and 100 or 28
        if not reached(pos, 56, rz) then missed[#missed + 1] = t.name end
    end
    res.targets_total, res.targets_missed = #data.targets, missed

    -- двери: по обе стороны проёма есть достижимое место
    local door_bad = {}
    for _, e in ipairs(ents.FindByClass("prop_door_rotating")) do
        local c = e:WorldSpaceCenter()
        local mins = e:OBBMins()
        local yaw = math.floor(e:GetAngles().y + 0.5) % 360
        local n = (yaw == 0 or yaw == 180) and Vector(1, 0, 0) or Vector(0, 1, 0)
        for _, s in ipairs({ -1, 1 }) do
            local pos = Vector(c.x, c.y, e:GetPos().z - 54) + n * (40 * s)
            if not reached(pos, 40, 28) then door_bad[#door_bad + 1] = e:GetName() .. (s > 0 and "+" or "-") end
        end
    end
    res.doors_unreachable_sides = door_bad

    -- изоляция админ-зоны
    local leaked = {}
    for _, p in ipairs(nodes) do
        if p.y > 2400 or p.x < -3712 or p.x > 3712 then leaked[#leaked + 1] = tostring(p) break end
    end
    res.admin_reachable_from_city = leaked
    local rooms = {}
    for _, r in ipairs(data.admin) do
        local d = ents.FindByName(r.name)[1]
        local ok = IsValid(d)
        if ok then
            local p = d:GetPos()
            ok = not hull(p, p).StartSolid
            if ok then
                for _, q in ipairs(flood(p, 16000)) do
                    if q.x < r.mins[1] or q.x > r.maxs[1] or q.y < r.mins[2] or q.y > r.maxs[2] then ok = false break end
                end
            end
        end
        rooms[r.name] = ok
        if not ok then fail("admin room " .. r.name) end
    end
    res.admin_rooms_sealed = rooms

    -- физика: пропы не проваливаются сквозь мир и рельеф
    local drops = {}
    for _, p in ipairs({ { -1500, -300, 120 }, { -2000, 1400, 60 }, { 0, 0, 80 }, { 1056, 500, 60 }, { 2000, 1500, 200 }, { 3000, -40, 120 }, { -900, -700, 120 }, { -3000, 100, 80 } }) do
        local e = ents.Create("prop_physics")
        e:SetModel("models/props_junk/wood_crate001a.mdl")
        e:SetPos(Vector(p[1], p[2], p[3]))
        e:Spawn()
        drops[#drops + 1] = { e = e, z = p[3] }
    end
    -- боты (проверка появления игроков)
    for _ = 1, 8 do RunConsoleCommand("bot") end
    local until_ = CurTime() + 5
    while CurTime() < until_ do coroutine.yield() end
    local fell = 0
    for i, d in ipairs(drops) do
        if not IsValid(d.e) or d.e:GetPos().z < -100 then fell = fell + 1 fail("physics fell #" .. i) end
    end
    res.physics_drops, res.physics_fell = #drops, fell
    local bots, botbad = player.GetBots(), 0
    for _, b in ipairs(bots) do
        local p = b:GetPos()
        local tr = util.TraceHull({ start = p, endpos = p, mins = HMIN, maxs = HMAX, mask = MASK_PLAYERSOLID_BRUSHONLY })
        if tr.StartSolid or p.z < -2 or not b:Alive() then
            botbad = botbad + 1
            fail("bot " .. tostring(p) .. " alive=" .. tostring(b:Alive()) .. " solid=" .. tostring(tr.StartSolid))
        end
    end
    res.bots_spawned, res.bots_bad = #bots, botbad

    -- админ-скрипт: команды на боте
    if bots[1] then
        local b = bots[1]
        RunConsoleCommand("rp_banroom", b:SteamID() == "BOT" and b:Nick() or b:SteamID())
        local t = CurTime() + 2
        while CurTime() < t do coroutine.yield() end
        local d = ents.FindByName("ban_room")[1]
        -- внутри комнаты 768x768 вокруг точки (бот может отойти от неё)
        local off = b:GetPos() - d:GetPos()
        res.banroom_command_ok = math.abs(off.x) < 384 and math.abs(off.y) < 384 and math.abs(off.z) < 208
        res.banroom_debug = { nick = b:Nick(), pos = tostring(b:GetPos()), dest = tostring(d:GetPos()),
            alive = b:Alive(), superadmin = b:IsSuperAdmin(), command = concommand.GetTable()["rp_banroom"] ~= nil }
    end

    file.Write("zarechye_test.json", util.TableToJSON(res, true))
    print("[zarechye] done")
end

hook.Add("InitPostEntity", "zarechye_test", function()
    local co = coroutine.create(run)
    hook.Add("Think", "zarechye_test", function()
        if coroutine.status(co) == "dead" then hook.Remove("Think", "zarechye_test") return end
        local ok, err = coroutine.resume(co)
        if not ok then
            file.Write("zarechye_test.json", util.TableToJSON({ lua_error = tostring(err) }))
            hook.Remove("Think", "zarechye_test")
        end
    end)
    RunConsoleCommand("sv_hibernate_think", "1")
end)
