package com.oak.schedule.data.model

import com.oak.schedule.data.db.LessonEntity
import java.time.LocalTime
import java.time.format.DateTimeFormatter

data class BellSlot(
    val lessonNumber: Int,
    val start: String, // HH:mm
    val end: String,
    val breakAfterMin: Int = 10
)

object BellSchedule {
    // Понедельник: ЧКР 9:00-9:45, перемена 10, пары с двумя частями
    val monday: List<BellSlot> = listOf(
        BellSlot(0, "09:00", "09:45", 10), // ЧКР
        BellSlot(1, "09:55", "11:30", 10),
        BellSlot(2, "11:40", "13:15", 20),
        BellSlot(3, "13:35", "15:10", 10),
        BellSlot(4, "15:20", "16:40", 10),
        BellSlot(5, "16:50", "18:20", 10),
        BellSlot(6, "18:30", "19:50", 0)
    )

    // Вторник–Пятница
    val tueFri: List<BellSlot> = listOf(
        BellSlot(1, "09:00", "10:35", 15),
        BellSlot(2, "10:50", "12:25", 30),
        BellSlot(3, "12:55", "14:30", 10),
        BellSlot(4, "14:40", "16:00", 10),
        BellSlot(5, "16:10", "17:30", 10),
        BellSlot(6, "17:40", "19:00", 0)
    )

    fun forDay(dayOfWeek: Int): List<BellSlot> =
        if (dayOfWeek == 1) monday else tueFri

    fun displayTime(slot: BellSlot): String = "${slot.start}–${slot.end}"

    fun parseTime(s: String): LocalTime? = try {
        LocalTime.parse(s.trim(), DateTimeFormatter.ofPattern("H:mm"))
    } catch (e: Exception) {
        try { LocalTime.parse(s.trim(), DateTimeFormatter.ofPattern("HH:mm")) } catch (_: Exception) { null }
    }

    fun minutesBetween(a: LocalTime, b: LocalTime): Long =
        ((b.hour * 60 + b.minute) - (a.hour * 60 + a.minute)).toLong()
}

sealed interface LessonStatus {
    data class InLesson(val lesson: LessonEntity, val progress: Float, val remainingMin: Long) : LessonStatus
    data class OnBreak(val next: LessonEntity?, val progress: Float, val untilMin: Long) : LessonStatus
    data class BeforeLesson(val next: LessonEntity, val inMin: Long) : LessonStatus
    data object NoLessons : LessonStatus
}

object StatusCalculator {
    fun compute(lessons: List<LessonEntity>, now: LocalTime): LessonStatus {
        if (lessons.isEmpty()) return LessonStatus.NoLessons
        val sorted = lessons.sortedBy { it.lessonNumber }
        // Build time ranges: prefer lesson start/end, fallback to bells
        data class Range(val lesson: LessonEntity, val start: LocalTime, val end: LocalTime)
        val ranges = sorted.mapNotNull { l ->
            val s = BellSchedule.parseTime(l.startTime) ?: BellSchedule.forDay(l.dayOfWeek)
                .firstOrNull { it.lessonNumber == l.lessonNumber }?.let { BellSchedule.parseTime(it.start) }
            val e = BellSchedule.parseTime(l.endTime) ?: BellSchedule.forDay(l.dayOfWeek)
                .firstOrNull { it.lessonNumber == l.lessonNumber }?.let { BellSchedule.parseTime(it.end) }
            if (s != null && e != null && e.isAfter(s)) Range(l, s, e) else null
        }.sortedBy { it.start }
        if (ranges.isEmpty()) return LessonStatus.NoLessons

        for (r in ranges) {
            if (!now.isBefore(r.start) && now.isBefore(r.end)) {
                val total = BellSchedule.minutesBetween(r.start, r.end).coerceAtLeast(1)
                val elapsed = BellSchedule.minutesBetween(r.start, now).coerceIn(0, total)
                return LessonStatus.InLesson(r.lesson, elapsed / total.toFloat(), total - elapsed)
            }
        }
        // before first
        val first = ranges.first()
        if (now.isBefore(first.start)) {
            return LessonStatus.BeforeLesson(first.lesson, BellSchedule.minutesBetween(now, first.start))
        }
        // between lessons -> break
        for (i in ranges.indices) {
            val cur = ranges[i]
            val next = ranges.getOrNull(i + 1)
            if (next != null && !now.isBefore(cur.end) && now.isBefore(next.start)) {
                val total = BellSchedule.minutesBetween(cur.end, next.start).coerceAtLeast(1)
                val elapsed = BellSchedule.minutesBetween(cur.end, now).coerceIn(0, total)
                return LessonStatus.OnBreak(next.lesson, elapsed / total.toFloat(), total - elapsed)
            }
        }
        return LessonStatus.NoLessons
    }
}
