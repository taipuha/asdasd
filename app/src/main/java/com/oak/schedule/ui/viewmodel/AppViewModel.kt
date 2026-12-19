package com.oak.schedule.ui.viewmodel

import android.app.Application
import android.net.Uri
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.text.TextRecognition
import com.google.mlkit.vision.text.latin.TextRecognizerOptions
import com.oak.schedule.data.db.LessonEntity
import com.oak.schedule.data.db.NoteEntity
import com.oak.schedule.data.model.BellSchedule
import com.oak.schedule.data.model.BellSlot
import com.oak.schedule.data.parser.ScheduleParser
import com.oak.schedule.data.repository.ScheduleRepository
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.combine
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.launch
import kotlinx.coroutines.tasks.await
import java.time.LocalDate
import java.time.format.DateTimeFormatter
import java.util.Locale

data class UiState(
    val group: String = "",
    val darkTheme: Boolean = true,
    val lessons: List<LessonEntity> = emptyList(),
    val notes: List<NoteEntity> = emptyList(),
    val message: String? = null,
    val loading: Boolean = false,
    val bellsMonday: List<BellSlot> = BellSchedule.monday,
    val bellsTueFri: List<BellSlot> = BellSchedule.tueFri
)

class AppViewModel(app: Application) : AndroidViewModel(app) {
    private val repo = ScheduleRepository(app)
    private val _message = MutableStateFlow<String?>(null)
    private val _loading = MutableStateFlow(false)

    val state: StateFlow<UiState> = combine(
        repo.prefs.group, repo.prefs.darkTheme, repo.observeLessons(), repo.observeNotes(),
        combine(_message, _loading) { m, l -> m to l }
    ) { group, dark, lessons, notes, (msg, loading) ->
        UiState(group = group, darkTheme = dark, lessons = lessons, notes = notes, message = msg, loading = loading)
    }.stateIn(viewModelScope, SharingStarted.WhileSubscribed(5000), UiState())

    fun clearMessage() { _message.value = null }

    fun saveGroup(group: String) {
        viewModelScope.launch {
            repo.prefs.setGroup(group)
            _message.value = if (group.isBlank()) "Группа очищена" else "Группа сохранена: $group"
        }
    }

    fun setDarkTheme(dark: Boolean) {
        viewModelScope.launch { repo.prefs.setDarkTheme(dark) }
    }

    fun importFromOcrText(text: String) {
        viewModelScope.launch {
            _loading.value = true
            try {
                val group = state.value.group
                if (group.isBlank()) {
                    _message.value = "Сначала введите группу"
                    return@launch
                }
                val result = ScheduleParser.parseOcrText(text, group)
                if (!result.foundGroup) {
                    _message.value = "Группа $group не найдена в тексте. Проверьте группу или измените её."
                } else if (result.lessons.isEmpty()) {
                    _message.value = "Группа $group найдена, но дни недели и пары не распознаны. Для таблицы загрузите .xlsx или сфотографируйте таблицу целиком, включая колонку дней."
                } else {
                    repo.replaceLessons(result.lessons)
                    _message.value = "Загружено пар: ${result.lessons.size}"
                }
            } finally { _loading.value = false }
        }
    }

    fun importFromImageUri(uri: Uri) {
        viewModelScope.launch {
            _loading.value = true
            try {
                val group = state.value.group
                if (group.isBlank()) {
                    _message.value = "Сначала введите группу"
                    return@launch
                }
                val image = InputImage.fromFilePath(getApplication(), uri)
                val recognizer = TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)
                val result = recognizer.process(image).await()
                importFromOcrText(result.text)
            } catch (e: Exception) {
                _message.value = "Ошибка распознавания: ${e.message}"
            } finally { _loading.value = false }
        }
    }

    fun importFromXlsxUri(uri: Uri) {
        viewModelScope.launch {
            _loading.value = true
            try {
                val group = state.value.group
                if (group.isBlank()) {
                    _message.value = "Сначала введите группу"
                    return@launch
                }
                val result = ScheduleParser.readXlsxFromUri(getApplication(), uri, group)
                if (!result.foundGroup) {
                    _message.value = "Группа $group не найдена в файле. Проверьте группу или измените её."
                } else if (result.lessons.isEmpty()) {
                    _message.value = "В файле не найдено пар для группы $group"
                } else {
                    repo.replaceLessons(result.lessons)
                    _message.value = "Загружено пар: ${result.lessons.size}"
                }
            } catch (e: Exception) {
                _message.value = "Ошибка чтения xlsx: ${e.message}"
            } finally { _loading.value = false }
        }
    }

    fun addNote(text: String, subject: String = "", lessonId: Int? = null, dayOfWeek: Int = 0, lessonNumber: Int = 0) {
        if (text.isBlank()) return
        viewModelScope.launch {
            val date = LocalDate.now().format(DateTimeFormatter.ofPattern("dd.MM.yyyy", Locale("ru")))
            repo.addNote(NoteEntity(lessonId = lessonId, dayOfWeek = dayOfWeek, lessonNumber = lessonNumber, subject = subject, date = date, text = text))
            _message.value = "Заметка добавлена"
        }
    }

    fun deleteNote(id: Int) {
        viewModelScope.launch { repo.deleteNote(id) }
    }

    fun saveBells(monday: List<BellSlot>, tueFri: List<BellSlot>) {
        viewModelScope.launch {
            val json = monday.joinToString(";") { "${it.lessonNumber},${it.start},${it.end},${it.breakAfterMin}" } +
                "|" + tueFri.joinToString(";") { "${it.lessonNumber},${it.start},${it.end},${it.breakAfterMin}" }
            repo.prefs.setBellsJson(json)
            _message.value = "Расписание звонков сохранено"
        }
    }
}
