package com.oak.schedule.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.oak.schedule.ui.theme.GradientMid
import com.oak.schedule.ui.theme.GradientStart

@Composable
fun OnboardingScreen(onStart: (String) -> Unit) {
    var group by remember { mutableStateOf("") }
    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(Brush.linearGradient(listOf(Color(0xFF1E1B4B), Color(0xFF0F172A), Color(0xFF312E81))))
            .padding(24.dp),
        contentAlignment = Alignment.Center
    ) {
        Column(horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
            Box(
                modifier = Modifier
                    .background(Brush.linearGradient(listOf(GradientStart, GradientMid, Color(0xFFEC4899))), RoundedCornerShape(24.dp))
                    .padding(horizontal = 20.dp, vertical = 12.dp)
            ) {
                Text("🎓 ОАК", color = Color.White, fontSize = 28.sp, fontWeight = FontWeight.Bold)
            }
            Spacer(Modifier.height(16.dp))
            Text("Расписание ОАК", color = Color.White, fontSize = 30.sp, fontWeight = FontWeight.Bold)
            Text("ГАПОУ ОАК имени В.М. Чердинцева", color = Color(0xFFC7D2FE), fontSize = 14.sp)
            Spacer(Modifier.height(32.dp))
            OutlinedTextField(
                value = group,
                onValueChange = { group = it },
                label = { Text("Ваша группа") },
                placeholder = { Text("Введите вашу группу, например 13Э") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
                shape = RoundedCornerShape(16.dp)
            )
            Spacer(Modifier.height(8.dp))
            Text("Введите вашу группу, например 13Э", color = Color(0xFF94A3B8), fontSize = 13.sp)
            Spacer(Modifier.height(24.dp))
            Button(
                onClick = { onStart(group.trim()) },
                modifier = Modifier.fillMaxWidth().height(54.dp),
                shape = RoundedCornerShape(16.dp),
                colors = ButtonDefaults.buttonColors(containerColor = GradientMid)
            ) {
                Text("Начать", fontSize = 17.sp, fontWeight = FontWeight.Bold)
            }
            Spacer(Modifier.height(12.dp))
            Text("Группу можно изменить позже в настройках", color = Color(0xFF64748B), fontSize = 12.sp)
        }
    }
}
