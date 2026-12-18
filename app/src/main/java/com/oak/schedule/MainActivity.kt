package com.oak.schedule

import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.DateRange
import androidx.compose.material.icons.filled.Edit
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.core.content.FileProvider
import androidx.lifecycle.viewmodel.compose.viewModel
import com.oak.schedule.data.db.LessonEntity
import com.oak.schedule.ui.screens.NotesScreen
import com.oak.schedule.ui.screens.OnboardingScreen
import com.oak.schedule.ui.screens.ScheduleScreen
import com.oak.schedule.ui.screens.SettingsScreen
import com.oak.schedule.ui.theme.OakTheme
import com.oak.schedule.ui.viewmodel.AppViewModel
import com.oak.schedule.widget.WidgetUpdateWorker
import java.io.File

class MainActivity : ComponentActivity() {
    private var cameraUri: Uri? = null
    private lateinit var appViewModel: AppViewModel

    private val pickImage = registerForActivityResult(ActivityResultContracts.GetContent()) { uri: Uri? ->
        if (uri != null && ::appViewModel.isInitialized) appViewModel.importFromImageUri(uri)
    }
    private val pickXlsx = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri: Uri? ->
        if (uri != null && ::appViewModel.isInitialized) appViewModel.importFromXlsxUri(uri)
    }
    private val takePicture = registerForActivityResult(ActivityResultContracts.TakePicture()) { success: Boolean ->
        if (success && cameraUri != null && ::appViewModel.isInitialized) appViewModel.importFromImageUri(cameraUri!!)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        WidgetUpdateWorker.schedule(this)
        setContent {
            val viewModel: AppViewModel = viewModel()
            appViewModel = viewModel
            val state by viewModel.state.collectAsState()
            OakTheme(darkTheme = state.darkTheme) {
                val snackbar = remember { SnackbarHostState() }
                state.message?.let { msg ->
                    LaunchedEffect(msg) {
                        snackbar.showSnackbar(msg)
                        viewModel.clearMessage()
                    }
                }
                var onboardingDismissed by remember { mutableStateOf(false) }
                if (state.group.isBlank() && !onboardingDismissed) {
                    OnboardingScreen(onStart = { group ->
                        if (group.isNotBlank()) viewModel.saveGroup(group)
                        onboardingDismissed = true
                    })
                } else {
                    MainScaffold(
                        state = state,
                        snackbar = snackbar,
                        onSaveGroup = viewModel::saveGroup,
                        onUploadPhoto = { pickImage.launch("image/*") },
                        onUploadXlsx = { pickXlsx.launch(arrayOf("*/*")) },
                        onThemeChange = viewModel::setDarkTheme,
                        onSaveBells = viewModel::saveBells,
                        onAddNote = viewModel::addNote,
                        onDeleteNote = viewModel::deleteNote
                    )
                }
            }
        }
    }

    private fun launchCamera() {
        val file = File(cacheDir, "camera").apply { mkdirs() }
        val img = File(file, "photo_${System.currentTimeMillis()}.jpg")
        val uri = FileProvider.getUriForFile(this, "$packageName.fileprovider", img)
        cameraUri = uri
        takePicture.launch(uri)
    }
}

@Composable
private fun MainScaffold(
    state: com.oak.schedule.ui.viewmodel.UiState,
    snackbar: SnackbarHostState,
    onSaveGroup: (String) -> Unit,
    onUploadPhoto: () -> Unit,
    onUploadXlsx: () -> Unit,
    onThemeChange: (Boolean) -> Unit,
    onSaveBells: (List<com.oak.schedule.data.model.BellSlot>, List<com.oak.schedule.data.model.BellSlot>) -> Unit,
    onAddNote: (String, String, Int?, Int, Int) -> Unit,
    onDeleteNote: (Int) -> Unit
) {
    var tab by remember { mutableStateOf(0) }
    var noteLesson by remember { mutableStateOf<LessonEntity?>(null) }
    var noteText by remember { mutableStateOf("") }
    val context = LocalContext.current

    Scaffold(
        snackbarHost = { SnackbarHost(snackbar) },
        bottomBar = {
            NavigationBar {
                NavigationBarItem(selected = tab == 0, onClick = { tab = 0 }, icon = { Icon(Icons.Default.DateRange, contentDescription = null) }, label = { Text("Расписание") })
                NavigationBarItem(selected = tab == 1, onClick = { tab = 1 }, icon = { Icon(Icons.Default.Edit, contentDescription = null) }, label = { Text("Заметки") })
                NavigationBarItem(selected = tab == 2, onClick = { tab = 2 }, icon = { Icon(Icons.Default.Settings, contentDescription = null) }, label = { Text("Настройки") })
            }
        }
    ) { padding ->
        Box(Modifier.padding(padding)) {
            when (tab) {
                0 -> ScheduleScreen(
                    group = state.group,
                    lessons = state.lessons,
                    noteCountByLesson = state.notes.groupBy { it.lessonId ?: -1 }.mapValues { it.value.size },
                    onRefresh = { WidgetUpdateWorker.schedule(context) },
                    onOpenSettings = { tab = 2 },
                    onAddNote = { noteLesson = it },
                    onUploadPhoto = onUploadPhoto,
                    onUploadXlsx = onUploadXlsx,
                    onChangeGroup = { tab = 2 }
                )
                1 -> NotesScreen(
                    notes = state.notes,
                    onAdd = { text, subject -> onAddNote(text, subject, null, 0, 0) },
                    onDelete = onDeleteNote
                )
                2 -> SettingsScreen(
                    group = state.group,
                    darkTheme = state.darkTheme,
                    bellsMonday = state.bellsMonday,
                    bellsTueFri = state.bellsTueFri,
                    onSaveGroup = onSaveGroup,
                    onUploadPhoto = onUploadPhoto,
                    onUploadXlsx = onUploadXlsx,
                    onThemeChange = onThemeChange,
                    onSaveBells = onSaveBells
                )
            }
        }
    }

    noteLesson?.let { lesson ->
        AlertDialog(
            onDismissRequest = { noteLesson = null; noteText = "" },
            title = { Text("Заметка к паре ${lesson.lessonNumber}") },
            text = {
                OutlinedTextField(value = noteText, onValueChange = { noteText = it }, label = { Text("Текст заметки (ЛЗ)") })
            },
            confirmButton = {
                Button(onClick = {
                    onAddNote(noteText.trim(), lesson.subject, lesson.id, lesson.dayOfWeek, lesson.lessonNumber)
                    noteLesson = null; noteText = ""
                }) { Text("Сохранить") }
            },
            dismissButton = { TextButton(onClick = { noteLesson = null }) { Text("Отмена") } }
        )
    }
}
