package com.oak.schedule.data.prefs

import android.content.Context
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map

private val Context.dataStore: DataStore<Preferences> by preferencesDataStore(name = "oak_prefs")

class UserPreferences(private val context: Context) {
    companion object {
        val GROUP = stringPreferencesKey("group")
        val DARK_THEME = booleanPreferencesKey("dark_theme")
        val BELLS_JSON = stringPreferencesKey("bells_json")
        val WIDGET_PAGE = stringPreferencesKey("widget_page")
    }

    val group: Flow<String> = context.dataStore.data.map { it[GROUP] ?: "" }
    val darkTheme: Flow<Boolean> = context.dataStore.data.map { it[DARK_THEME] ?: true }
    val bellsJson: Flow<String?> = context.dataStore.data.map { it[BELLS_JSON] }

    suspend fun setGroup(value: String) {
        context.dataStore.edit { it[GROUP] = value.trim() }
    }

    suspend fun setDarkTheme(value: Boolean) {
        context.dataStore.edit { it[DARK_THEME] = value }
    }

    suspend fun setBellsJson(value: String) {
        context.dataStore.edit { it[BELLS_JSON] = value }
    }
}
