# Практическое занятие № 7. REST API для учёта клиентов

Дисциплина: «Проектирование и разработка бизнес-ориентированного программного обеспечения».

**Выполнила:** Огнева Полина Андреевна, группа Б1123-38.03.05 ба(2).

**Вариант 1:** клиент (Customer). Стек А — FastAPI, Pydantic, python-jose, uvicorn, pytest.

Независимый учебный модуль проекта Business Metrics Analyzer. Хранилище клиентов работает в оперативной памяти: при перезапуске данные очищаются, база данных действующего проекта не изменяется.

## Запуск в PyCharm (Windows PowerShell)

Откройте корневую папку репозитория в PyCharm и перейдите в каталог работы:

```powershell
cd pz07_rest_api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```

Если порт 8000 занят другим приложением, используйте `--port 8001`.

- Swagger UI: <http://127.0.0.1:8000/docs>
- ReDoc: <http://127.0.0.1:8000/redoc>
- OpenAPI JSON: <http://127.0.0.1:8000/openapi.json>

При запрете выполнения PowerShell-скриптов используйте интерпретатор напрямую:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

## Демонстрация в Swagger UI

1. Раскройте POST /api/v1/auth/login, нажмите **Try it out** и передайте:

   ```json
   {"username":"admin","password":"secret"}
   ```

2. Нажмите Execute. При статусе 200 скопируйте только значение `access_token`, без кавычек.
3. Нажмите Authorize, вставьте сам токен (без слова Bearer), затем Authorize и Close.
4. Раскройте POST /api/v1/customers, нажмите Try it out, укажите:

   ```json
   {
     "name": "Иван Петров",
     "email": "ivan@example.com",
     "phone": "+79001234567",
     "segment": "VIP"
   }
   ```

5. Execute → 201 Created. Используйте ID из ответа для GET, PUT и DELETE.
6. В GET /api/v1/customers укажите skip=0, limit=10, segment=VIP для проверки фильтрации.
7. В диалоге Authorize нажмите Logout и повторите GET: ожидается 401.

Учётные данные admin / secret предназначены только для локального учебного запуска. JWT действует 30 минут. При каждом запуске создаётся новый ключ, если не задана переменная окружения JWT_SECRET; можно задать собственные DEMO_USERNAME и DEMO_PASSWORD. Не публикуйте действительные токены и секреты.

## Эндпоинты

| Метод | Путь | Результат | JWT |
|---|---|---|---|
| POST | /api/v1/auth/login | 200, токен | нет |
| GET | /api/v1/customers | 200, список с пагинацией и фильтром | да |
| GET | /api/v1/customers/{customer_id} | 200, клиент | да |
| POST | /api/v1/customers | 201, созданный клиент | да |
| PUT | /api/v1/customers/{customer_id} | 200, обновлённый клиент | да |
| DELETE | /api/v1/customers/{customer_id} | 204, без тела | да |

Ошибки: 401 — недействительный или отсутствующий JWT; 404 — клиент не найден; 409 — дублирование email; 422 — ошибка валидации.

## Тестирование

В отдельном терминале PyCharm, находясь в `pz07_rest_api`:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m pytest -v --cov=app --cov-report=term-missing
```

Результат контрольного запуска: 35 тестов пройдено, покрытие строк приложения — 100%.

## Материалы работы

- [Отчёт по ПЗ №7](docs/report.md)
- [Фактический вывод pytest с покрытием](docs/pytest_results.txt)
- [Swagger: список эндпоинтов](docs/screenshots/01_swagger_endpoints.png)
- [Swagger: авторизация](docs/screenshots/02_swagger_authorized.png)
- [Swagger: создание клиента](docs/screenshots/03_create_customer.png)
