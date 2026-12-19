package com.oak.schedule.ui.screens

import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Edit
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.oak.schedule.data.db.LessonEntity
import com.oak.schedule.data.model.LessonStatus
import com.oak.schedule.data.model.StatusCalculator
import com.oak.schedule.ui.components.GlassCard
import com.oak.schedule.ui.components.GradientBadge
import com.oak.schedule.ui.components.GradientProgressBar
import kotlinx.coroutines.delay
import java.time.LocalDate
import java.time.LocalTime
import java.time.format.DateTimeFormatter
import java.util.Locale

@Composable
fun ScheduleScreen(
    group: String,
    lessons: List<LessonEntity>,
    noteCountByLesson: Map<Int, Int>,
    onRefresh: () -> Unit,
    onOpenSettings: () -> Unit,
    onAddNote: (LessonEntity) -> Unit,
    onUploadPhoto: () -> Unit,
    onUploadXlsx: () -> Unit,
    onChangeGroup: () -> Unit
) {
    var now by remember { mutableLongStateOf(System.currentTimeMillis()) }
    LaunchedEffect(Unit) {
        while (true) { delay(30_000); now = System.currentTimeMillis() }
    }
    val today = LocalDate.now()
    val dayOfWeek = today.dayOfWeek.value // 1..7
    val todayLessons = lessons.filter { it.dayOfWeek == dayOfWeek }.sortedBy { it.lessonNumber }
    val status = StatusCalculator.compute(todayLessons, LocalTime.now())

    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(horizontal = 16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        item {
            Spacer(Modifier.height(8.dp))
            Row(verticalAlignment = Alignment.CenterVertically, modifier = Modifier.fillMaxWidth()) {
                if (group.isBlank()) {
                    GradientBadge("Ввести группу")
                } else {
                    GradientBadge("Группа $group")
                }
                Spacer(Modifier.width(12.dp))
                Column {
                    Text(dayName(today.dayOfWeek.value), style = MaterialTheme.typography.titleMedium)
                    Text(today.format(DateTimeFormatter.ofPattern("d MMMM yyyy", Locale("ru"))), style = MaterialTheme.typography.bodyMedium, color = Color.Gray)
                }
                Spacer(Modifier.weight(1f))
                IconButton(onClick = onRefresh) { Icon(Icons.Default.Refresh, contentDescription = "Обновить") }
                IconButton(onClick = onOpenSettings) { Icon(Icons.Default.Settings, contentDescription = "Настройки") }
            }
        }

        item { NowCard(status = status) }

        if (group.isBlank()) {
            item {
                GlassCard(Modifier.fillMaxWidth()) {
                    Column {
                        Text("Введите группу и загрузите расписание", style = MaterialTheme.typography.titleMedium)
                        Spacer(Modifier.height(8.dp))
                        Text("Без группы расписание не может быть подобрано.", color = Color.Gray)
                        Spacer(Modifier.height(12.dp))
                        Button(onClick = onChangeGroup) { Text("Изменить группу") }
                    }
                }
            }
        } else if (todayLessons.isEmpty()) {
            item {
                GlassCard(Modifier.fillMaxWidth()) {
                    Column {
                        Text("На сегодня пар нет 🎉", style = MaterialTheme.typography.titleMedium)
                        Spacer(Modifier.height(8.dp))
                        Text("Загрузите расписание из фото или .xlsx файла.", color = Color.Gray)
                        Spacer(Modifier.height(12.dp))
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            Button(onClick = onUploadPhoto) { Text("Загрузить фото") }
                            Button(onClick = onUploadXlsx) { Text("Загрузить .xlsx") }
                        }
                    }
                }
            }
        } else {
            item { Text("Пары на сегодня", style = MaterialTheme.typography.titleMedium) }
            items(todayLessons) { lesson ->
                LessonCard(lesson = lesson, hasNote = (noteCountByLesson[lesson.id] ?: 0) > 0, onAddNote = { onAddNote(lesson) })
            }
        }
        item { Spacer(Modifier.height(16.dp)) }
    }
}

private fun dayName(dow: Int): String = when (dow) {
    1 -> "Понедельник"; 2 -> "Вторник"; 3 -> "Среда"; 4 -> "Четверг"; 5 -> "Пятница"; 6 -> "Суббота"; else -> "Воскресенье"
}

private data class NowInfo(val title: String, val subtitle: String, val progress: Float, val remainingText: String)

@Composable
private fun NowCard(status: LessonStatus) {
    val (title, subtitle, progress, remainingText) = when (status) {
        is LessonStatus.InLesson -> NowInfo(
            "🔥 Идёт пара",
            "${status.lesson.subject} • ${status.lesson.startTime}–${status.lesson.endTime}" + (if (status.lesson.room.isNotBlank()) " • каб. ${status.lesson.room}" else ""),
            status.progress,
            "осталось ${status.remainingMin} мин"
        )
        is LessonStatus.OnBreak -> NowInfo(
            "☕ Перемена",
            (status.next?.let { "Следующая: ${it.subject} ${it.startTime}–${it.endTime}" } ?: ""),
            status.progress,
            "до пары ${status.untilMin} мин"
        )
        is LessonStatus.BeforeLesson -> NowInfo(
            "⏳ До пары ${status.inMin} мин",
            "${status.next.subject} • ${status.next.startTime}–${status.next.endTime}",
            0f,
            "начало через ${status.inMin} мин"
        )
        LessonStatus.NoLessons -> NowInfo("🎉 Пар нет", "Отдыхайте!", 0f, "")
    }
    val pulse = rememberInfiniteTransition()
    val scale by pulse.animateFloat(
        initialValue = 1f, targetValue = 1.06f,
        animationSpec = infiniteRepeatable(tween(900, easing = FastOutSlowInEasing), RepeatMode.Reverse),
    )
    GlassCard(Modifier.fillMaxWidth()) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Box(
                modifier = Modifier.size(84.dp).clip(CircleShape)
                    .background(Brush.linearGradient(listOf(Color(0xFF6366F1), Color(0xFF8B5CF6)))),
                contentAlignment = Alignment.Center
            ) {
                if (status is LessonStatus.InLesson) {
                    CircularProgressIndicator(
                        progress = { status.progress },
                        modifier = Modifier.size(72.dp),
                        color = Color.White,
                        trackColor = Color.White.copy(alpha = 0.25f),
                        strokeWidth = 6.dp
                    )
                    Text("${(status.progress * 100).toInt()}%", color = Color.White, fontSize = 13.sp, fontWeight = FontWeight.Bold)
                } else {
                    Text(
                        when (status) {
                            is LessonStatus.BeforeLesson -> "${status.inMin}"
                            is LessonStatus.OnBreak -> "${status.untilMin}"
                            else -> "—"
                        },
                        color = Color.White, fontSize = 20.sp, fontWeight = FontWeight.Bold
                    )
                }
            }
            Spacer(Modifier.width(16.dp))
            Column(Modifier.weight(1f)) {
                Box(
                    modifier = Modifier.clip(RoundedCornerShape(50))
                        .background(Color(0xFF8B5CF6).copy(alpha = 0.25f))
                        .padding(horizontal = 10.dp, vertical = 4.dp)
                ) {
                    Text(title, fontSize = 13.sp, fontWeight = FontWeight.Bold, color = Color(0xFFC4B5FD))
                }
                Spacer(Modifier.height(6.dp))
                val mainText = when (status) {
                    is LessonStatus.InLesson -> status.lesson.subject
                    is LessonStatus.BeforeLesson -> status.next.subject
                    is LessonStatus.OnBreak -> "Перемена"
                    LessonStatus.NoLessons -> "Пар нет"
                }
                Text(mainText, fontSize = 20.sp, fontWeight = FontWeight.Bold)
                Text(subtitle, fontSize = 13.sp, color = Color.Gray)
                if (remainingText.isNotEmpty()) Text(remainingText, fontSize = 12.sp, color = Color(0xFF22D3EE))
            }
        }
        Spacer(Modifier.height(12.dp))
        GradientProgressBar(progress = progress, modifier = Modifier.fillMaxWidth().height(8.dp))
        Spacer(Modifier.height(4.dp))
        Text("${(progress * 100).toInt()}%", fontSize = 11.sp, color = Color.Gray)
    }
}

@Composable
private fun LessonCard(lesson: LessonEntity, hasNote: Boolean, onAddNote: () -> Unit) {
    GlassCard(Modifier.fillMaxWidth()) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Box(
                modifier = Modifier.size(44.dp).clip(CircleShape)
                    .background(Brush.linearGradient(listOf(Color(0xFF6366F1), Color(0xFF8B5CF6)))),
                contentAlignment = Alignment.Center
            ) {
                Text("${lesson.lessonNumber}", color = Color.White, fontWeight = FontWeight.Bold, fontSize = 18.sp)
            }
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text(lesson.subject, fontWeight = FontWeight.Bold, fontSize = 16.sp)
                Text(
                    "${lesson.startTime}–${lesson.endTime}" + (if (lesson.room.isNotBlank()) " • каб. ${lesson.room}" else "") + (if (lesson.teacher.isNotBlank()) " • ${lesson.teacher}" else ""),
                    fontSize = 13.sp, color = Color.Gray
                )
            }
            IconButton(onClick = onAddNote) {
                Icon(Icons.Default.Edit, contentDescription = "Заметка", tint = if (hasNote) Color(0xFF8B5CF6) else Color.Gray)
            }
        }
    }
}
