package com.oak.schedule.data.repository

import android.content.Context
import androidx.room.Room
import com.oak.schedule.data.db.AppDatabase
import com.oak.schedule.data.db.LessonEntity
import com.oak.schedule.data.db.NoteEntity
import com.oak.schedule.data.prefs.UserPreferences
import kotlinx.coroutines.flow.Flow

class ScheduleRepository(context: Context) {
    private val db: AppDatabase = Room.databaseBuilder(context, AppDatabase::class.java, "oak_schedule.db")
        .fallbackToDestructiveMigration().build()
    val prefs = UserPreferences(context)

    fun observeLessons(): Flow<List<LessonEntity>> = db.lessonDao().observeAll()
    fun observeDay(day: Int): Flow<List<LessonEntity>> = db.lessonDao().observeByDay(day)
    fun observeNotes(): Flow<List<NoteEntity>> = db.noteDao().observeAll()
    fun observeNotesForLesson(lessonId: Int): Flow<List<NoteEntity>> = db.noteDao().observeByLesson(lessonId)

    suspend fun getAllLessonsOnce(): List<LessonEntity> = db.lessonDao().getAllOnce()

    suspend fun replaceLessons(items: List<LessonEntity>) {
        db.lessonDao().deleteAll()
        if (items.isNotEmpty()) db.lessonDao().insertAll(items)
    }

    suspend fun addNote(note: NoteEntity) = db.noteDao().insert(note)
    suspend fun deleteNote(id: Int) = db.noteDao().deleteById(id)
}
