package com.oak.schedule.data.parser

import android.content.Context
import android.net.Uri
import com.oak.schedule.data.db.LessonEntity
import org.apache.poi.ss.usermodel.CellType
import org.apache.poi.xssf.usermodel.XSSFWorkbook
import java.io.InputStream
import java.util.regex.Pattern

data class ParseResult(val lessons: List<LessonEntity>, val foundGroup: Boolean)

object ScheduleParser {
    private val DAY_PATTERNS = listOf(
        1 to Pattern.compile("(?i)\\b(пн|понедельник|monday|mon)\\b"),
        2 to Pattern.compile("(?i)\\b(вт|вторник|tuesday|tue)\\b"),
        3 to Pattern.compile("(?i)\\b(ср|среда|wednesday|wed)\\b"),
        4 to Pattern.compile("(?i)\\b(чт|четверг|thursday|thu)\\b"),
        5 to Pattern.compile("(?i)\\b(пт|пятница|friday|fri)\\b"),
        6 to Pattern.compile("(?i)\\b(сб|суббота|saturday|sat)\\b"),
        7 to Pattern.compile("(?i)\\b(вс|воскресенье|sunday|sun)\\b")
    )
    private val TIME_PATTERN = Pattern.compile("(\\d{1,2})[:.](\\d{2})\\s*[-–—]\\s*(\\d{1,2})[:.](\\d{2})")
    private val ROOM_PATTERN = Pattern.compile("(?i)(каб\\.?|ауд\\.?|аудитория|room)\\s*[:№]?\\s*([0-9А-Яа-яA-Za-z\\-\\.]+)")
    private val LESSON_NUM = Pattern.compile("^\\s*(?:пара\\s*)?([1-6])\\b[:.)]?\\s*(.*)$", Pattern.CASE_INSENSITIVE)

    fun parseOcrText(text: String, group: String): ParseResult {
        if (group.isBlank()) return ParseResult(emptyList(), false)
        val found = text.contains(group, ignoreCase = true)
        if (!found) return ParseResult(emptyList(), false)
        val lines = text.lines().map { it.trim() }.filter { it.isNotEmpty() }
        val lessons = mutableListOf<LessonEntity>()
        var currentDay = 1
        for (line in lines) {
            for ((day, pat) in DAY_PATTERNS) {
                if (pat.matcher(line).find()) { currentDay = day; break }
            }
            val m = LESSON_NUM.matcher(line)
            if (m.find()) {
                val num = m.group(1)?.toIntOrNull() ?: continue
                var rest = m.group(2)?.trim().orEmpty()
                var start = ""; var end = ""
                val tm = TIME_PATTERN.matcher(rest)
                if (tm.find()) {
                    start = "%02d:%s".format(tm.group(1)?.toIntOrNull() ?: 0, tm.group(2))
                    end = "%02d:%s".format(tm.group(3)?.toIntOrNull() ?: 0, tm.group(4))
                    rest = (rest.substring(0, tm.start()) + " " + rest.substring(tm.end())).trim()
                }
                var room = ""
                val rm = ROOM_PATTERN.matcher(rest)
                if (rm.find()) { room = rm.group(2).orEmpty(); rest = rest.replace(rm.group(0), "").trim() }
                // teacher in parentheses or after comma
                var teacher = ""
                val paren = Pattern.compile("\\(([^)]+)\\)").matcher(rest)
                if (paren.find()) { teacher = paren.group(1).orEmpty(); rest = rest.replace(paren.group(0), "").trim() }
                val subject = rest.trim(' ', ',', '-', '—').ifBlank { "Пара $num" }
                if (subject.length > 1) {
                    lessons.add(LessonEntity(dayOfWeek = currentDay, lessonNumber = num, subject = subject, teacher = teacher, room = room, startTime = start, endTime = end))
                }
            }
        }
        // dedupe
        val deduped = lessons.distinctBy { Triple(it.dayOfWeek, it.lessonNumber, it.subject) }
        return ParseResult(deduped, true)
    }

    fun parseXlsx(input: InputStream, group: String): ParseResult {
        if (group.isBlank()) return ParseResult(emptyList(), false)
        val wb = XSSFWorkbook(input)
        val lessons = mutableListOf<LessonEntity>()
        var foundGroup = false
        var currentDay = 1
        for (sheetIdx in 0 until wb.numberOfSheets) {
            val sheet = wb.getSheetAt(sheetIdx) ?: continue
            for (rowIdx in 0..sheet.lastRowNum) {
                val row = sheet.getRow(rowIdx) ?: continue
                val cells = mutableListOf<String>()
                for (c in 0 until row.lastCellNum) {
                    val cell = row.getCell(c) ?: continue
                    val v = when (cell.cellType) {
                        CellType.STRING -> cell.stringCellValue
                        CellType.NUMERIC -> {
                            val n = cell.numericCellValue
                            if (n == n.toLong().toDouble()) n.toLong().toString() else n.toString()
                        }
                        else -> try { cell.stringCellValue } catch (_: Exception) { "" }
                    }
                    cells.add(v.trim())
                }
                val line = cells.joinToString(" | ")
                if (line.contains(group, ignoreCase = true)) foundGroup = true
                for ((day, pat) in DAY_PATTERNS) {
                    if (pat.matcher(line).find()) { currentDay = day; break }
                }
                // Try: first cell is lesson number
                val firstNum = cells.firstOrNull()?.toIntOrNull()
                if (firstNum != null && firstNum in 1..6) {
                    val subject = cells.getOrNull(1).orEmpty().ifBlank { cells.getOrNull(2).orEmpty() }
                    val timeCell = cells.firstOrNull { TIME_PATTERN.matcher(it).find() }.orEmpty()
                    var start = ""; var end = ""
                    val tm = TIME_PATTERN.matcher(timeCell)
                    if (tm.find()) {
                        start = "%02d:%s".format(tm.group(1)?.toIntOrNull() ?: 0, tm.group(2))
                        end = "%02d:%s".format(tm.group(3)?.toIntOrNull() ?: 0, tm.group(4))
                    }
                    val room = cells.firstOrNull { ROOM_PATTERN.matcher(it).find() }?.let {
                        ROOM_PATTERN.matcher(it).let { m -> if (m.find()) m.group(2).orEmpty() else it }
                    }.orEmpty()
                    val teacher = cells.getOrNull(3).orEmpty()
                    if (subject.isNotBlank()) {
                        lessons.add(LessonEntity(dayOfWeek = currentDay, lessonNumber = firstNum, subject = subject, teacher = teacher, room = room, startTime = start, endTime = end))
                    }
                } else {
                    // fallback: OCR-style line parse
                    val r = parseOcrText(line, group)
                    if (r.foundGroup) lessons.addAll(r.lessons.map { it.copy(dayOfWeek = currentDay) })
                }
            }
        }
        wb.close()
        val deduped = lessons.distinctBy { Triple(it.dayOfWeek, it.lessonNumber, it.subject) }
        return ParseResult(deduped, foundGroup)
    }

    fun readXlsxFromUri(context: Context, uri: Uri, group: String): ParseResult {
        val stream: InputStream? = context.contentResolver.openInputStream(uri)
        if (stream == null) return ParseResult(emptyList(), false)
        return stream.use { parseXlsx(it, group) }
    }
}
