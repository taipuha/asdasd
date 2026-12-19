package com.oak.schedule.widget

import android.content.Context
import androidx.glance.appwidget.GlanceAppWidgetManager
import androidx.work.CoroutineWorker
import androidx.work.ExistingPeriodicWorkPolicy
import androidx.work.PeriodicWorkRequestBuilder
import androidx.work.WorkManager
import androidx.work.WorkerParameters
import java.util.concurrent.TimeUnit

class WidgetUpdateWorker(context: Context, params: WorkerParameters) : CoroutineWorker(context, params) {
    override suspend fun doWork(): Result {
        val widget = ScheduleWidget()
        GlanceAppWidgetManager(applicationContext)
            .getGlanceIds(ScheduleWidget::class.java)
            .forEach { widget.update(applicationContext, it) }
        return Result.success()
    }

    companion object {
        fun schedule(context: Context) {
            // Android WorkManager minimum periodic interval is 15 minutes.
            // Запрос на 1 минуту будет ограничен системой до 15 минут.
            val request = PeriodicWorkRequestBuilder<WidgetUpdateWorker>(15, TimeUnit.MINUTES).build()
            WorkManager.getInstance(context).enqueueUniquePeriodicWork(
                "widget_update", ExistingPeriodicWorkPolicy.KEEP, request
            )
            // Immediate one-time refresh on schedule
            val once = androidx.work.OneTimeWorkRequestBuilder<WidgetUpdateWorker>().build()
            WorkManager.getInstance(context).enqueue(once)
        }
    }
}
