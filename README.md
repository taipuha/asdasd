# Расписание ОАК

Android-приложение для студента ГАПОУ ОАК имени В.М. Чердинцева.

**Стек:** Kotlin, Jetpack Compose, MVVM, Material 3, Room, DataStore, ML Kit Text Recognition v2, Apache POI (xlsx), Jetpack Glance, WorkManager. Min SDK 26, Target/Compile SDK 34, Gradle 8.7, AGP 8.5.2, Java 17.

## Возможности
- Онбординг с пустым полем группы (например «13Э»), группа по умолчанию пустая.
- Загрузка расписания: фото (ML Kit OCR) или .xlsx (Apache POI). Парсер ищет группу, дни недели, пары, предметы, кабинеты.
- Расписание звонков зашито (Пн отдельно, Вт–Пт), редактируется в настройках.
- Умный статус: «Идёт пара» / «Перемена» / «До пары X мин» / «Пар нет», круговой и линейный прогресс.
- Заметки (ЛЗ) к парам + вкладка «Записи».
- Виджет 4x3 (Glance): 2 страницы «Сейчас» / «Неделя», стрелки + точки как fallback свайпа, обновление WorkManager (минимум 15 мин по лимиту Android).
- Тёмная/светлая тема, стекломорфизм, градиенты #6366F1→#8B5CF6→#EC4899.

## Сборка
GitHub Actions (`.github/workflows/build-apk.yml`): push в main / PR / workflow_dispatch → `assembleDebug` → артефакт `app-debug-apk`.

Локально: `./gradlew assembleDebug` (нужен JDK 17 + Android SDK 34).
