package com.oak.schedule.widget

import android.content.Context
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.core.toMutablePreferences
import androidx.glance.layout.defaultWeight
import androidx.glance.Button
import androidx.glance.GlanceId
import androidx.glance.GlanceModifier
import androidx.glance.GlanceTheme
import androidx.glance.action.ActionParameters
import androidx.glance.appwidget.GlanceAppWidget
import androidx.glance.appwidget.GlanceAppWidgetReceiver
import androidx.glance.appwidget.action.ActionCallback
import androidx.glance.appwidget.action.actionRunCallback
import androidx.glance.appwidget.provideContent
import androidx.glance.appwidget.state.updateAppWidgetState
import androidx.glance.background
import androidx.glance.currentState
import androidx.glance.layout.Alignment
import androidx.glance.layout.Box
import androidx.glance.layout.Column
import androidx.glance.layout.Row
import androidx.glance.layout.Spacer
import androidx.glance.layout.fillMaxSize
import androidx.glance.layout.fillMaxWidth
import androidx.glance.layout.height
import androidx.glance.layout.padding
import androidx.glance.layout.width
import androidx.glance.state.GlanceStateDefinition
import androidx.glance.state.PreferencesGlanceStateDefinition
import androidx.glance.text.FontWeight
import androidx.glance.text.Text
import androidx.glance.text.TextStyle
import androidx.glance.unit.ColorProvider
import com.oak.schedule.data.db.AppDatabase
import com.oak.schedule.data.db.LessonEntity
import com.oak.schedule.data.model.LessonStatus
import com.oak.schedule.data.model.StatusCalculator
import com.oak.schedule.data.prefs.UserPreferences
import kotlinx.coroutines.flow.first
import java.time.LocalDate
import java.time.LocalTime
import java.time.format.DateTimeFormatter
import java.util.Locale

val WidgetPageKey = stringPreferencesKey("widget_page")

private val WidgetBg = ColorProvider(day = Color(0xFF0F172A), night = Color(0xFF0F172A))
private val WidgetText = ColorProvider(day = Color(0xFFFFFFFF), night = Color(0xFFFFFFFF))
private val WidgetGray = ColorProvider(day = Color(0xFF94A3B8), night = Color(0xFF94A3B8))
private val WidgetAccent = ColorProvider(day = Color(0xFF8B5CF6), night = Color(0xFF8B5CF6))
private val WidgetBarBg = ColorProvider(day = Color(0xFF1E293B), night = Color(0xFF1E293B))
private val WidgetGreen = ColorProvider(day = Color(0xFF22C55E), night = Color(0xFF22C55E))
private val WidgetYellow = ColorProvider(day = Color(0xFFEAB308), night = Color(0xFFEAB308))

class ScheduleWidgetReceiver : GlanceAppWidgetReceiver() {
    override val glanceAppWidget: GlanceAppWidget = ScheduleWidget()
}

class ScheduleWidget : GlanceAppWidget() {
    override val stateDefinition: GlanceStateDefinition<*> = PreferencesGlanceStateDefinition

    override suspend fun provideGlance(context: Context, id: GlanceId) {
        val prefs = UserPreferences(context)
        val group = prefs.group.first()
        val db = AppDatabaseHolder.get(context)
        val allLessons = db.lessonDao().getAllOnce()
        val today = LocalDate.now()
        val todayLessons = allLessons.filter { it.dayOfWeek == today.dayOfWeek.value }.sortedBy { it.lessonNumber }
        val status = StatusCalculator.compute(todayLessons, LocalTime.now())
        val nowText = LocalTime.now().format(DateTimeFormatter.ofPattern("HH:mm", Locale("ru")))

        provideContent {
            GlanceTheme {
                val page = currentState<Preferences>()[WidgetPageKey]?.toIntOrNull() ?: 0
                Box(modifier = GlanceModifier.fillMaxSize().background(WidgetBg).padding(12.dp)) {
                    Column(modifier = GlanceModifier.fillMaxSize()) {
                        Row(modifier = GlanceModifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                            Text(text = if (group.isBlank()) "Ввести группу" else "Группа $group", style = TextStyle(fontWeight = FontWeight.Bold, color = WidgetText))
                            Spacer(modifier = GlanceModifier.defaultWeight())
                            Text(text = nowText, style = TextStyle(color = WidgetGray))
                            Spacer(modifier = GlanceModifier.width(8.dp))
                            Button(text = "⟳", onClick = actionRunCallback<RefreshAction>())
                            Spacer(modifier = GlanceModifier.width(4.dp))
                            Button(text = "⚙", onClick = actionRunCallback<OpenAppAction>())
                        }
                        Spacer(modifier = GlanceModifier.height(8.dp))
                        if (group.isBlank()) {
                            Text(text = "Введите группу и загрузите расписание", style = TextStyle(color = WidgetGray))
                        } else if (page == 0) {
                            NowPage(status = status, todayLessonsCount = todayLessons.size)
                        } else {
                            WeekPage(allLessons = allLessons, todayDow = today.dayOfWeek.value)
                        }
                        Spacer(modifier = GlanceModifier.defaultWeight())
                        Row(modifier = GlanceModifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                            Button(text = "‹", onClick = actionRunCallback<PrevPageAction>())
                            Spacer(modifier = GlanceModifier.width(8.dp))
                            Text(text = if (page == 0) "● ○" else "○ ●", style = TextStyle(color = WidgetAccent))
                            Spacer(modifier = GlanceModifier.width(8.dp))
                            Button(text = "›", onClick = actionRunCallback<NextPageAction>())
                        }
                    }
                }
            }
        }
    }

    @androidx.glance.GlanceComposable
    private fun NowPage(status: LessonStatus, todayLessonsCount: Int) {
        when (status) {
            is LessonStatus.InLesson -> {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column {
                        Text(text = "${(status.progress * 100).toInt()}%", style = TextStyle(fontWeight = FontWeight.Bold, color = WidgetText))
                        Text(text = "осталось ${status.remainingMin} мин", style = TextStyle(color = WidgetGray))
                    }
                    Spacer(modifier = GlanceModifier.width(12.dp))
                    Column {
                        Text(text = "🔥 Идёт пара", style = TextStyle(fontWeight = FontWeight.Bold, color = WidgetText))
                        Text(text = status.lesson.subject, style = TextStyle(fontWeight = FontWeight.Bold, color = WidgetText))
                        Text(text = "${status.lesson.startTime}–${status.lesson.endTime}" + (if (status.lesson.room.isNotBlank()) " • каб. ${status.lesson.room}" else ""), style = TextStyle(color = WidgetGray))
                    }
                }
                Spacer(modifier = GlanceModifier.height(8.dp))
                Box(modifier = GlanceModifier.fillMaxWidth().height(8.dp).background(WidgetBarBg)) {
                    Box(modifier = GlanceModifier.fillMaxWidth().height(8.dp).background(WidgetGreen))
                }
                Text(text = "${(status.progress * 100).toInt()}% • осталось ${status.remainingMin} мин", style = TextStyle(color = WidgetGray))
            }
            is LessonStatus.OnBreak -> {
                Text(text = "☕ Перемена", style = TextStyle(fontWeight = FontWeight.Bold, color = WidgetText))
                Text(text = "до пары ${status.untilMin} мин", style = TextStyle(color = WidgetGray))
                Spacer(modifier = GlanceModifier.height(8.dp))
                Box(modifier = GlanceModifier.fillMaxWidth().height(8.dp).background(WidgetBarBg)) {
                    Box(modifier = GlanceModifier.fillMaxWidth().height(8.dp).background(WidgetYellow))
                }
                Text(text = "Перемена • до пары ${status.untilMin} мин", style = TextStyle(color = WidgetGray))
            }
            is LessonStatus.BeforeLesson -> {
                Text(text = "⏳ До пары ${status.inMin} мин", style = TextStyle(fontWeight = FontWeight.Bold, color = WidgetText))
                Text(text = status.next.subject, style = TextStyle(fontWeight = FontWeight.Bold, color = WidgetText))
                Text(text = "${status.next.startTime}–${status.next.endTime}", style = TextStyle(color = WidgetGray))
                Spacer(modifier = GlanceModifier.height(8.dp))
                Box(modifier = GlanceModifier.fillMaxWidth().height(8.dp).background(WidgetBarBg))
                Text(text = "До пары ${status.inMin} мин", style = TextStyle(color = WidgetGray))
            }
            LessonStatus.NoLessons -> {
                Text(text = if (todayLessonsCount == 0) "🎉 Пар нет" else "На сегодня всё 🎓", style = TextStyle(fontWeight = FontWeight.Bold, color = WidgetText))
            }
        }
        Spacer(modifier = GlanceModifier.height(6.dp))
        val nextText = when (status) {
            is LessonStatus.InLesson -> "Следующая: после этой пары"
            is LessonStatus.OnBreak -> status.next?.let { "Следующая: ${it.subject} ${it.startTime}–${it.endTime}" } ?: "На сегодня всё 🎓"
            is LessonStatus.BeforeLesson -> "Следующая: ${status.next.subject}"
            LessonStatus.NoLessons -> "На сегодня всё 🎓"
        }
        Text(text = nextText, style = TextStyle(color = WidgetGray))
    }

    @androidx.glance.GlanceComposable
    private fun WeekPage(allLessons: List<LessonEntity>, todayDow: Int) {
        val names = mapOf(1 to "Пн", 2 to "Вт", 3 to "Ср", 4 to "Чт", 5 to "Пт", 6 to "Сб", 7 to "Вс")
        Column(modifier = GlanceModifier.fillMaxWidth()) {
            for (day in 1..7) {
                val dayLessons = allLessons.filter { it.dayOfWeek == day }.sortedBy { it.lessonNumber }
                if (dayLessons.isEmpty()) continue
                val isToday = day == todayDow
                Text(
                    text = (if (isToday) "▶ " else "") + (names[day] ?: "$day"),
                    style = TextStyle(fontWeight = FontWeight.Bold, color = if (isToday) WidgetAccent else WidgetText)
                )
                for (l in dayLessons.take(3)) {
                    Text(text = "  ${l.lessonNumber}. ${l.startTime}–${l.endTime} ${l.subject}", style = TextStyle(color = WidgetGray))
                }
            }
            if (allLessons.isEmpty()) {
                Text(text = "Расписание пусто", style = TextStyle(color = WidgetGray))
            }
        }
    }
}

class NextPageAction : ActionCallback {
    override suspend fun onAction(context: Context, glanceId: GlanceId, parameters: ActionParameters) {
        updateAppWidgetState(context, PreferencesGlanceStateDefinition, glanceId) { prefs ->
            prefs.toMutablePreferences().apply { this[WidgetPageKey] = "1" }
        }
        ScheduleWidget().update(context, glanceId)
    }
}

class PrevPageAction : ActionCallback {
    override suspend fun onAction(context: Context, glanceId: GlanceId, parameters: ActionParameters) {
        updateAppWidgetState(context, PreferencesGlanceStateDefinition, glanceId) { prefs ->
            prefs.toMutablePreferences().apply { this[WidgetPageKey] = "0" }
        }
        ScheduleWidget().update(context, glanceId)
    }
}

class RefreshAction : ActionCallback {
    override suspend fun onAction(context: Context, glanceId: GlanceId, parameters: ActionParameters) {
        ScheduleWidget().update(context, glanceId)
    }
}

class OpenAppAction : ActionCallback {
    override suspend fun onAction(context: Context, glanceId: GlanceId, parameters: ActionParameters) {
        context.startActivity(
            android.content.Intent(context, com.oak.schedule.MainActivity::class.java).apply {
                flags = android.content.Intent.FLAG_ACTIVITY_NEW_TASK
            }
        )
    }
}

object AppDatabaseHolder {
    @Volatile private var instance: AppDatabase? = null
    fun get(context: Context): AppDatabase =
        instance ?: synchronized(this) {
            instance ?: androidx.room.Room.databaseBuilder(
                context.applicationContext, AppDatabase::class.java, "oak_schedule.db"
            ).fallbackToDestructiveMigration().build().also { instance = it }
        }
}
