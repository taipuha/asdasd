package com.oak.schedule.ui.components

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import com.oak.schedule.ui.theme.GradientMid
import com.oak.schedule.ui.theme.GradientStart

val GlassShape = RoundedCornerShape(24.dp)

@Composable
fun GlassCard(modifier: Modifier = Modifier, content: @Composable () -> Unit) {
    Card(
        modifier = modifier,
        shape = GlassShape,
        colors = CardDefaults.cardColors(containerColor = Color.White.copy(alpha = 0.08f)),
        border = BorderStroke(1.dp, Color.White.copy(alpha = 0.18f)),
        elevation = CardDefaults.cardElevation(defaultElevation = 8.dp),
        content = { Box(Modifier.background(Color.White.copy(alpha = 0.04f)).padding(16.dp)) { content() } }
    )
}

@Composable
fun GradientBadge(text: String, modifier: Modifier = Modifier) {
    Box(
        modifier = modifier
            .clip(RoundedCornerShape(50))
            .background(Brush.linearGradient(listOf(GradientStart, GradientMid, Color(0xFFEC4899))))
            .padding(horizontal = 14.dp, vertical = 6.dp)
    ) {
        Text(text, color = Color.White, style = MaterialTheme.typography.labelLarge)
    }
}

@Composable
fun GradientProgressBar(progress: Float, modifier: Modifier = Modifier) {
    val p = progress.coerceIn(0f, 1f)
    Canvas(modifier = modifier) {
        drawRoundRect(color = Color(0xFF1E293B), cornerRadius = CornerRadius(4f, 4f))
        if (p > 0f) {
            val w = size.width * p
            val col = when {
                p < 0.5f -> Color(0xFF22C55E)
                p < 0.8f -> Color(0xFFEAB308)
                else -> Color(0xFFEF4444)
            }
            drawRoundRect(
                color = col,
                topLeft = Offset(0f, 0f),
                size = Size(w, size.height),
                cornerRadius = CornerRadius(4f, 4f)
            )
        }
    }
}
