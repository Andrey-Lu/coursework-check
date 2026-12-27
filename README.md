# Проверка курсовых работ

Учебный REST API для сравнения документов и рассмотрения отчётов преподавателем.

**[Запуск API, Postman и примеры запросов](API.md)**
Python 3.13 · SQLAlchemy 2 · SQLite · Alembic · pytest.

## Предметная область

Одна работа может иметь несколько версий. Каждая версия связана с попытками анализа.
После ошибки создаётся отдельная попытка, а причина предыдущего сбоя остаётся в истории.
Отчёт можно сохранить до принятия решения. Только назначенный преподаватель может
зафиксировать решение через репозиторий. Идентификатор преподавателя не заменяет авторизацию.

```mermaid
erDiagram
    STUDENTS ||--o{ COURSEWORKS : "выполняет"
    TEACHERS ||--o{ COURSEWORKS : "руководит"
    COURSEWORKS ||--o{ DOCUMENTS : "имеет версии"
    DOCUMENTS ||--o{ DOCUMENT_CHECKS : "проходит анализ"
    DOCUMENTS |o--o{ DOCUMENT_CHECKS : "источник сравнения"
    DOCUMENT_CHECKS ||--o{ MATCHES : "выявляет"
    DOCUMENTS ||--o{ MATCHES : "служит источником"
    DOCUMENT_CHECKS ||--o| REVIEWS : "получает решение"
    TEACHERS ||--o{ REVIEWS : "принимает решение"
    STUDENTS {
        int id PK
        string code UK
        string full_name
        string group_name
    }
    TEACHERS {
        int id PK
        string full_name
        string department
    }
    COURSEWORKS {
        int id PK
        int student_id FK
        int teacher_id FK
        string title
        string discipline
        int academic_year
        int threshold
    }
    DOCUMENTS {
        int id PK
        int coursework_id FK
        int version
        string file_name
        string file_format
        int file_size
        string storage_key UK
        datetime uploaded_at
    }
    DOCUMENT_CHECKS {
        int id PK
        int document_id FK
        int source_document_id FK
        string status
        float text_similarity
        float structural_similarity
        float semantic_similarity
        datetime started_at
        datetime completed_at
        string error_message
    }
    MATCHES {
        int id PK
        int check_id FK
        int source_document_id FK
        string match_type
        float similarity
        string fragment
        string source_fragment
        string location
        string source_location
    }
    REVIEWS {
        int id PK
        int check_id FK, UK
        int teacher_id FK
        date review_date
        datetime reviewed_at
        int duration_minutes
        string decision
        boolean detailed_check
        int grade
        date due_date
        string feedback
    }
```

Комбинация coursework_id и version уникальна. Частичный уникальный индекс ограничивает
число незакрытых проверок одного документа. У решения есть уникальная ссылка на проверку.
Время событий хранится в UTC, дата решения и срок исправления — календарные даты.

## Запуск в Windows PowerShell

Команды выполняются из корня проекта в Python 3.13. Активация окружения необязательна.

```powershell
py -3.13 -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
& $py -m alembic upgrade head
& $py -m alembic current
& $py -m alembic check
& $py -m pytest -q
& $py -m examples.seed
& $py -m examples.demo audit
```

SQLite по умолчанию сохраняется в coursework.db в корне проекта.
Переменная COURSEWORK_DB позволяет выбрать другой файл до запуска процесса.
Тесты применяют миграции в отдельных временных базах. Откат до base удаляет все семь
таблиц, поэтому он проверяется только на одноразовых тестовых данных.

## Демонстрация

```powershell
& $py -m examples.demo teacher
& $py -m examples.demo versions
& $py -m examples.demo create
& $py -m examples.demo read
& $py -m examples.demo update
& $py -m examples.demo read
& $py -m examples.demo delete
& $py -m examples.demo versions
& $py -m examples.rollback
& $py -m examples.demo retry
& $py -m examples.demo audit
```

Для версии 2 работы «Электронный каталог библиотеки» зафиксировано 38 % текстового
сходства при пороге 30 %. При допуске требуется дополнительное рассмотрение.
Степень сходства фрагментов (87 %) относится только к паре фрагментов.
Доля сходства не определяет автоматически наличие нарушения.
Сначала сохраняется возврат на доработку. Затем после рассмотрения источника
решение исправляется на допуск с оценкой 4. Удаление демонстрационного решения
возвращает отчёт к рассмотрению. История первой версии сохраняется.

Начальные данные: 5 студентов, 2 преподавателя, 10 работ, 11 версий, 11 попыток,
1 совпадение, 6 решений. После retry попыток станет 12. Повторный запуск seed
сохраняет существующие данные. Команда rollback показывает откат двух связанных
операций при конфликте уникального кода студента.

## Структура и границы

- app/db — движок SQLite, сессии, базовый класс ORM.
- app/models — семь моделей, связи и ограничения.
- app/repositories — выборки и запись. Подтверждение транзакции выполняет вызывающий код.
- migrations — ревизии 0001 и 0002, настройки Alembic.
- examples — синтетические данные и отдельные демонстрационные операции.
- tests — проверка схемы, репозиториев и ограничений на SQLite.

Демонстрационные записи examples.seed содержат метаданные. Для реального сравнения двух учебных файлов используйте POST /documents и POST /checks. Порядок работы описан в API.md.
