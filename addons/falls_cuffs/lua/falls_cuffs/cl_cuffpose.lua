-- =====================================================================
--  FALLS CUFFS · поза скованного (клиент)
--  Руки «за спиной» штатным путём не делаются: берём гневную idle-позу
--  ситизенов (idle_angry_smg1), на большинстве человекоподобных PM
--  выглядит как руки скрещены/прижаты. Зависит от анимаций модели.
-- =====================================================================

hook.Add("CalcMainActivity", "FallsCuffs.Pose", function(ply)
    if not ply:GetNW2Bool("FallsCuffed", false) then return end

    local seq = ply:LookupSequence("idle_angry_smg1")
    if seq <= 0 then
        seq = ply:LookupSequence("idle_smg1")
    end
    if seq > 0 then
        return ACT_IDLE, seq
    end
end)
