package com.oak.schedule.data.parser

import android.content.Context
import android.net.Uri
import com.oak.schedule.data.db.LessonEntity
import org.apache.poi.ss.usermodel.DataFormatter
import org.apache.poi.ss.usermodel.Sheet
import org.apache.poi.ss.usermodel.WorkbookFactory
import java.io.InputStream
import java.util.regex.Pattern

data class ParseResult(val lessons: List<LessonEntity>, val foundGroup: Boolean)

private class CellEntry(val col: Int, val subject: String) {
    var room: String = ""
}

object ScheduleParser {
    private val TIME_PATTERN = Pattern.compile("(\\d{1,2})[:.](\\d{2})\\s*[-–—]\\s*(\\d{1,2})[:.](\\d{2})")
    private val ROOM_PATTERN = Pattern.compile("(?i)(каб\\.?|ауд\\.?|аудитория|room)\\s*[:№]?\\s*([0-9А-Яа-яA-Za-z\\-\\.]+)")
    private val LESSON_NUM = Pattern.compile("^\\s*(?:пара\\s*)?([1-6])\\b[:.)]?\\s*(.*)$", Pattern.CASE_INSENSITIVE)
    private val ROOM_ONLY = Regex("^\\d{2,4}[A-Za-zА-Яа-я]?$")
    private val GROUP_HEADER = Regex("^\\d{1,2}Э$")

    /** Приводит название группы к виду «13Э»: без пробелов и точек, латиница → кириллица. */
    fun normalizeGroup(s: String): String {
        val sb = StringBuilder()
        for (ch in s.uppercase()) {
            if (ch.isWhitespace() || ch == '\u00A0' || ch == '.' || ch == '-') continue
            val mapped = when (ch) {
                'E' -> 'Э'
                'A' -> 'А'
                'O' -> 'О'
                'C' -> 'С'
                'P' -> 'Р'
                'H' -> 'Н'
                'K' -> 'К'
                'B' -> 'В'
                'M' -> 'М'
                'T' -> 'Т'
                'X' -> 'Х'
                else -> ch
            }
            sb.append(mapped)
        }
        return sb.toString()
    }

    /** Ищет группу в тексте; «13Э» не совпадает с «113Э». */
    fun containsGroup(text: String, group: String): Boolean {
        val g = normalizeGroup(group)
        if (g.isEmpty()) return false
        val regex = Regex("(?<![0-9])" + Regex.escape(g) + "(?![0-9])")
        return regex.containsMatchIn(normalizeGroup(text))
    }

    private fun dayFromText(text: String): Int? {
        val t = text.lowercase()
        return when {
            t.contains("понедельник") || t.contains("monday") -> 1
            t.contains("вторник") || t.contains("tuesday") -> 2
            t.contains("среда") || t.contains("среду") || t.contains("wednesday") -> 3
            t.contains("четверг") || t.contains("thursday") -> 4
            t.contains("пятниц") || t.contains("friday") -> 5
            t.contains("суббота") || t.contains("субботу") || t.contains("saturday") -> 6
            t.contains("воскресенье") || t.contains("sunday") -> 7
            else -> null
        }
    }

    private fun isRoom(text: String): Boolean {
        val t = text.trim()
        if (ROOM_ONLY.matches(t)) return true
        val low = t.lowercase()
        return low.contains("зал") || low.startsWith("каб") || low.startsWith("ауд")
    }

    private fun cellAt(grid: List<List<String>>, r: Int, c: Int): String =
        grid.getOrNull(r)?.getOrNull(c).orEmpty()

    private fun timeOf(a: Int, b: Int, c: Int, d: Int): Pair<String, String> =
        "%02d:%02d".format(a, b) to "%02d:%02d".format(c, d)

    /** Распознавание текста с фото (ML Kit): построчный разбор. */
    fun parseOcrText(text: String, group: String): ParseResult {
        if (group.isBlank() || !containsGroup(text, group)) return ParseResult(emptyList(), false)
        val lessons = mutableListOf<LessonEntity>()
        var currentDay = 1
        for (raw in text.lines()) {
            val line = raw.trim()
            if (line.isEmpty()) continue
            dayFromText(line)?.let { currentDay = it }
            val m = LESSON_NUM.matcher(line)
            if (!m.find()) continue
            val num = m.group(1)?.toIntOrNull() ?: continue
            var rest = m.group(2)?.trim().orEmpty()
            var start = ""
            var end = ""
            val tm = TIME_PATTERN.matcher(rest)
            if (tm.find()) {
                val (s, e) = timeOf(
                    tm.group(1)?.toIntOrNull() ?: 0, tm.group(2)?.toIntOrNull() ?: 0,
                    tm.group(3)?.toIntOrNull() ?: 0, tm.group(4)?.toIntOrNull() ?: 0
                )
                start = s
                end = e
                rest = (rest.substring(0, tm.start()) + " " + rest.substring(tm.end())).trim()
            }
            var room = ""
            val rm = ROOM_PATTERN.matcher(rest)
            if (rm.find()) {
                room = rm.group(2).orEmpty()
                rest = rest.replace(rm.group(0), "").trim()
            }
            var teacher = ""
            val paren = Pattern.compile("\\(([^)]+)\\)").matcher(rest)
            if (paren.find()) {
                teacher = paren.group(1).orEmpty()
                rest = rest.replace(paren.group(0), "").trim()
            }
            val subject = rest.trim(' ', ',', '-', '—', '|').ifBlank { "Пара $num" }
            if (subject.length > 1) {
                lessons.add(LessonEntity(dayOfWeek = currentDay, lessonNumber = num, subject = subject, teacher = teacher, room = room, startTime = start, endTime = end))
            }
        }
        return ParseResult(lessons.distinctBy { Triple(it.dayOfWeek, it.lessonNumber, it.subject) }, true)
    }

    /** Читает лист в виде таблицы строк. Объединённые ячейки дают пустые значения. */
    private fun readGrid(sheet: Sheet, fmt: DataFormatter): List<List<String>> {
        val rows = mutableListOf<List<String>>()
        for (r in 0..sheet.lastRowNum) {
            val row = sheet.getRow(r)
            if (row == null) {
                rows.add(emptyList())
                continue
            }
            val last = row.lastCellNum.toInt().coerceAtLeast(0)
            val cells = ArrayList<String>(last)
            for (c in 0 until last) {
                val cell = row.getCell(c)
                cells.add(if (cell == null) "" else fmt.formatCellValue(cell).trim())
            }
            rows.add(cells)
        }
        return rows
    }

    /**
     * Табличный формат: группы — колонки с заголовком «13 Э», строки — номера пар,
     * дни недели — в левой части строки. Пара = строка предмета + строка преподавателя.
     */
    private fun parseGroupTable(grid: List<List<String>>, group: String): ParseResult {
        var headerRow = -1
        var groupCol = -1
        search@ for (r in grid.indices) {
            for (c in grid[r].indices) {
                if (containsGroup(grid[r][c], group)) {
                    headerRow = r
                    groupCol = c
                    break@search
                }
            }
        }
        if (headerRow < 0) return ParseResult(emptyList(), false)

        // Колонка группы — до заголовка следующей группы в той же строке.
        val headerCells = grid[headerRow]
        var groupEnd = headerCells.size - 1
        for (c in groupCol + 1 until headerCells.size) {
            if (GROUP_HEADER.matches(normalizeGroup(headerCells[c]))) {
                groupEnd = c - 1
                break
            }
        }

        // Колонка номера пары: «№» из шапки, иначе вторая колонка.
        var numCol = 1
        for (r in 0..headerRow) {
            for (c in grid[r].indices) {
                if (grid[r][c].trim() == "№") numCol = c
            }
        }

        val lessons = mutableListOf<LessonEntity>()
        var currentDay = 1
        for (r in headerRow + 1 until grid.size) {
            val left = (0 until groupCol).joinToString(" ") { cellAt(grid, r, it) }
            dayFromText(left)?.let { currentDay = it }

            val num = cellAt(grid, r, numCol).toDoubleOrNull()?.toInt() ?: continue
            if (num !in 1..6) continue

            val entries = mutableListOf<CellEntry>()
            for (c in groupCol..groupEnd) {
                if (c == numCol) continue
                val t = cellAt(grid, r, c)
                if (t.isBlank() || t == ".") continue
                if (isRoom(t)) {
                    val last = entries.lastOrNull()
                    if (last != null && last.room.isEmpty()) last.room = t
                    continue
                }
                entries.add(CellEntry(c, t))
            }
            if (entries.isEmpty()) continue

            // Строка преподавателя — следующая, если там не начинается следующая пара.
            val teacherRowIsLesson = cellAt(grid, r + 1, numCol).toDoubleOrNull()?.toInt()?.let { it in 1..6 } == true
            val multi = entries.size > 1
            for (e in entries) {
                var teacher = ""
                if (!teacherRowIsLesson) {
                    val first = cellAt(grid, r + 1, e.col)
                    val second = if (e.col + 1 <= groupEnd) cellAt(grid, r + 1, e.col + 1) else ""
                    teacher = listOf(first, second).firstOrNull { it.isNotBlank() && !isRoom(it) && it != "." }.orEmpty()
                }
                val sub = if (multi) " (подгр. ${if (e.col - groupCol <= 1) 1 else 2})" else ""
                lessons.add(
                    LessonEntity(
                        dayOfWeek = currentDay,
                        lessonNumber = num,
                        subject = e.subject + sub,
                        teacher = teacher,
                        room = e.room
                    )
                )
            }
        }
        return ParseResult(lessons, true)
    }

    /** Запасной вариант для простых листов: строка = текст, номер пары в начале. */
    private fun parseGeneric(grid: List<List<String>>, group: String): ParseResult {
        val lessons = mutableListOf<LessonEntity>()
        var found = false
        var currentDay = 1
        for (cells in grid) {
            val line = cells.filter { it.isNotBlank() }.joinToString(" | ")
            if (line.isEmpty()) continue
            dayFromText(line)?.let { currentDay = it }
            val r = parseOcrText(line, group)
            if (r.foundGroup) {
                found = true
                lessons.addAll(r.lessons.map { it.copy(dayOfWeek = currentDay) })
            }
        }
        return ParseResult(lessons, found)
    }

    fun parseXlsx(input: InputStream, group: String): ParseResult {
        if (group.isBlank()) return ParseResult(emptyList(), false)
        val fmt = DataFormatter()
        val all = mutableListOf<LessonEntity>()
        var found = false
        WorkbookFactory.create(input).use { wb ->
            for (i in 0 until wb.numberOfSheets) {
                val sheet = wb.getSheetAt(i) ?: continue
                val grid = readGrid(sheet, fmt)
                val table = parseGroupTable(grid, group)
                if (table.foundGroup) {
                    found = true
                    all.addAll(table.lessons)
                } else {
                    val generic = parseGeneric(grid, group)
                    if (generic.foundGroup) {
                        found = true
                        all.addAll(generic.lessons)
                    }
                }
            }
        }
        val deduped = all.distinctBy { Triple(it.dayOfWeek, it.lessonNumber, it.subject) }
        return ParseResult(deduped, found)
    }

    fun readXlsxFromUri(context: Context, uri: Uri, group: String): ParseResult {
        val stream: InputStream = context.contentResolver.openInputStream(uri) ?: return ParseResult(emptyList(), false)
        return stream.use { parseXlsx(it, group) }
    }
}
