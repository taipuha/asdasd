package com.oak.schedule.ui.screens

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.oak.schedule.data.model.BellSlot
import com.oak.schedule.ui.components.GlassCard

@Composable
fun SettingsScreen(
    group: String,
    darkTheme: Boolean,
    bellsMonday: List<BellSlot>,
    bellsTueFri: List<BellSlot>,
    onSaveGroup: (String) -> Unit,
    onUploadPhoto: () -> Unit,
    onUploadXlsx: () -> Unit,
    onThemeChange: (Boolean) -> Unit,
    onSaveBells: (List<BellSlot>, List<BellSlot>) -> Unit
) {
    var groupText by remember(group) { mutableStateOf(group) }
    var monText by remember { mutableStateOf(bellsMonday.joinToString("\n") { "${it.lessonNumber} ${it.start}–${it.end}" }) }
    var tueText by remember { mutableStateOf(bellsTueFri.joinToString("\n") { "${it.lessonNumber} ${it.start}–${it.end}" }) }

    LazyColumn(
        modifier = Modifier.fillMaxSize().padding(horizontal = 16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp)
    ) {
        item {
            Spacer(Modifier.height(8.dp))
            Text("Настройки / Загрузка", style = MaterialTheme.typography.headlineMedium)
        }
        item {
            GlassCard(Modifier.fillMaxWidth()) {
                Column {
                    Text("Группа", fontWeight = FontWeight.Bold)
                    Spacer(Modifier.height(8.dp))
                    OutlinedTextField(
                        value = groupText, onValueChange = { groupText = it },
                        label = { Text("Группа") },
                        placeholder = { Text("Введите вашу группу, например 13Э") },
                        singleLine = true, modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(16.dp)
                    )
                    Spacer(Modifier.height(8.dp))
                    Button(onClick = { onSaveGroup(groupText.trim()) }, modifier = Modifier.fillMaxWidth()) { Text("Сохранить") }
                }
            }
        }
        item {
            GlassCard(Modifier.fillMaxWidth()) {
                Column {
                    Text("Загрузка расписания", fontWeight = FontWeight.Bold)
                    Spacer(Modifier.height(8.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        Button(onClick = onUploadPhoto, modifier = Modifier.weight(1f)) { Text("Загрузить фото") }
                        OutlinedButton(onClick = onUploadXlsx, modifier = Modifier.weight(1f)) { Text("Загрузить .xlsx") }
                    }
                    Spacer(Modifier.height(4.dp))
                    Text("Фото распознаётся через ML Kit OCR, .xlsx — через Apache POI.", fontSize = 12.sp, color = Color.Gray)
                }
            }
        }
        item {
            GlassCard(Modifier.fillMaxWidth()) {
                Column {
                    Text("Расписание звонков", fontWeight = FontWeight.Bold)
                    Spacer(Modifier.height(4.dp))
                    Text("Понедельник (номер время):", fontSize = 13.sp, color = Color.Gray)
                    OutlinedTextField(value = monText, onValueChange = { monText = it }, modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(12.dp), minLines = 4)
                    Spacer(Modifier.height(8.dp))
                    Text("Вторник–Пятница:", fontSize = 13.sp, color = Color.Gray)
                    OutlinedTextField(value = tueText, onValueChange = { tueText = it }, modifier = Modifier.fillMaxWidth(), shape = RoundedCornerShape(12.dp), minLines = 4)
                    Spacer(Modifier.height(8.dp))
                    Button(onClick = {
                        onSaveBells(parseBells(monText, bellsMonday), parseBells(tueText, bellsTueFri))
                    }, modifier = Modifier.fillMaxWidth()) { Text("Сохранить звонки") }
                }
            }
        }
        item {
            GlassCard(Modifier.fillMaxWidth()) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text("Тёмная тема", fontWeight = FontWeight.Bold)
                        Text(if (darkTheme) "Включена" else "Выключена", fontSize = 13.sp, color = Color.Gray)
                    }
                    Switch(checked = darkTheme, onCheckedChange = onThemeChange)
                }
            }
        }
        item {
            GlassCard(Modifier.fillMaxWidth()) {
                Column {
                    Text("О приложении", fontWeight = FontWeight.Bold)
                    Spacer(Modifier.height(4.dp))
                    Text("Расписание ОАК • v1.0.0\nГАПОУ ОАК имени В.М. Чердинцева\nKotlin • Compose • Room • ML Kit • POI • Glance", fontSize = 13.sp, color = Color.Gray)
                }
            }
        }
        item { Spacer(Modifier.height(16.dp)) }
    }
}

private fun parseBells(text: String, fallback: List<BellSlot>): List<BellSlot> {
    val result = mutableListOf<BellSlot>()
    for (line in text.lines()) {
        val parts = line.trim().split(Regex("\\s+"))
        if (parts.size < 2) continue
        val num = parts[0].toIntOrNull() ?: continue
        val times = parts[1].split("–", "-", "—")
        if (times.size != 2) continue
        val old = fallback.firstOrNull { it.lessonNumber == num }
        result.add(BellSlot(num, times[0].trim(), times[1].trim(), old?.breakAfterMin ?: 10))
    }
    return if (result.isEmpty()) fallback else result.sortedBy { it.lessonNumber }
}
