# Фоновые задачи — вариант А1

**Участник:** Миньковская К. М. (Ксюша).  
**Практическое занятие № 6:** разработка бизнес-логики.  
**Ветка:** `feature/variant-a-ksusha`.

## Цель и архитектура

Фоновый пересчёт KPI реализован на основе Celery и Redis. API ставит задачу в очередь прямым вызовом `recalculate_kpi.delay(month)`. Celery Worker вызывает общий `KpiService(UnitOfWork()).calculate_for_month(month)`, а Redis хранит очередь и результаты. KPI сохраняются в SQLite через атомарный upsert с уникальным ограничением по периоду и имени показателя.

```mermaid
flowchart LR
    A[FastAPI] -->|delay| R[Redis broker]
    R --> W[Celery Worker]
    W --> K[KpiService / UoW]
    K --> D[(SQLite)]
    W --> S[Redis result backend]
    A -->|AsyncResult| S
```

Исходный код: [`src/worker/celery_app.py`](../../src/worker/celery_app.py), [`src/api/main.py`](../../src/api/main.py). Вариант А1 отличается от А2 прямой постановкой задачи и явным вызовом `self.retry()` вместо отдельного диспетчера и `autoretry_for`.

## API и конфигурация

| Метод | Маршрут | Назначение |
|---|---|---|
| POST | `/kpi/recalculate/{month}` | Постановка задачи, HTTP 202 и `task_id` |
| GET | `/tasks/{task_id}` | Статус и результат, HTTP 200 |
| GET | `/kpi/{month}` | Сохранённые показатели, HTTP 200 |

Некорректный формат месяца приводит к HTTP 422. При недоступности брокера или хранилища статусов предусмотрен HTTP 503. В конфигурации Celery включены `task_acks_late`, `task_reject_on_worker_lost`, `task_track_started` и повторное подключение к брокеру при старте. Результаты хранятся 3600 секунд. Очередь по умолчанию — `bma.kpi.a1`.

При `OperationalError` вызывается `self.retry()`: до трёх повторных попыток после первого запуска, задержка по умолчанию 10 секунд. Идемпотентность записи KPI обеспечивается ограничением уникальности и атомарным upsert. Повторный запуск задачи может получить новый ID, но не создаёт дубликаты показателей.

## Воспроизведение локального запуска (Windows CMD)

Требуется запущенный Docker Desktop в режиме Linux/WSL 2. Команды выполняются из корня ветки А1. Если контейнер Redis и сеть уже созданы, повторно создавать их не нужно.

```cmd
docker run -d --name bma-redis -p 127.0.0.1:6379:6379 redis:7-alpine
docker exec bma-redis redis-cli ping
docker network create bma-lab6
docker network connect bma-lab6 bma-redis
```

Если существующий контейнер Redis остановлен: `docker start bma-redis`.

Запуск Celery Worker в первом окне CMD (одной строкой):

```cmd
docker run --rm -it --name bma-worker-a1 --network bma-lab6 -p 127.0.0.1:8000:8000 -v "%CD%:/app:ro" -w /app -e DATABASE_URL=sqlite:////tmp/bma_a1.db -e CELERY_BROKER_URL=redis://bma-redis:6379/2 -e CELERY_RESULT_BACKEND=redis://bma-redis:6379/3 -e KPI_QUEUE=bma.kpi.a1 python:3.11-slim sh -c "python -m pip install sqlalchemy alembic python-dotenv faker 'celery[redis]' fastapi uvicorn markdown && python -m alembic upgrade head && python -m scripts.seed_data && python -m celery -A src.worker.celery_app:celery_app worker --loglevel=INFO --pool=solo"
```

После сообщения `ready` в другом окне CMD запустить API в том же контейнере:

```cmd
docker exec -it bma-worker-a1 python -m uvicorn src.api.main:app --host 0.0.0.0 --port 8000
```

Открыть `http://localhost:8000/docs`, выполнить POST за `2026-01` и проверить полученный идентификатор через GET `/tasks/{task_id}`. База временная и удаляется вместе с контейнером; основной файл базы проекта не используется. Этот демонстрационный запуск выполняется от root в изолированном контейнере и не является конфигурацией для промышленного развёртывания.

## Фактические результаты 09.12.2026

| Показатель | Значение |
|---|---:|
| Выручка, руб. | 5 078 540,15 |
| Затраты, руб. | 3 375 148,70 |
| Рентабельность, % | 33,54 |
| Средний чек, руб. | 4 782,05 |

Первый POST вернул HTTP 202 и ID `e140e09c-54ec-4994-9579-fb7da511919e`. GET вернул HTTP 200 и `SUCCESS`. Лог Celery подтвердил `received` и `succeeded`, время выполнения обработчика — около 1,556 с. Сохранённые значения получены через `/kpi/2026-01`.

Повторный POST вернул новый ID `897ef73d-6a44-4c14-8786-66caa699f022`; статус второй задачи — `SUCCESS`. SQL-проверка:

```sql
SELECT metric_name, COUNT(*)
FROM kpi
WHERE period = '2026-01'
GROUP BY metric_name;
```

Фактический вывод:

```text
[('avg_check', 1), ('cost', 1), ('profitability', 1), ('revenue', 1)]
```

Отсутствие дубликатов после повторного расчёта подтверждено.

## Автоматизированное тестирование

Добавлен [`tests/test_background_a1.py`](../../tests/test_background_a1.py):

| Тест | Проверка |
|---|---|
| `test_task_submission` | Постановка через delay |
| `test_invalid_month` | Валидация периода |
| `test_task_status` | Промежуточные статусы и ошибка |
| `test_successful_task_status` | Успешный результат API |
| `test_background_calculation` | Формирование результата задачи |
| `test_retry_then_success` | Успех после временной ошибки |
| `test_retry_limit` | Исчерпание повторных попыток |

```cmd
python -m pytest tests/test_background_a1.py -v
python -m pytest -v
```

Итог полного запуска: **32 passed, 1 warning in 36.15s**. Предупреждение StarletteDeprecationWarning не привело к падению тестов. Retry проверен с использованием mock и локального выполнения задачи, отдельно от реального успешного пересчёта.

11.12.2026 семь тестов А1 перенесены в `feature/lab6-submission` и проверены вместе с общими тестами. Финальный запуск: **32 passed, 1 warning in 66.95s**, покрытие `src` — **89%**, покрытие `src/worker/celery_app.py` — **100%** (15 из 15 инструкций). Проверенный файл тестов отправлен на GitHub в коммите `9784d7c`.

## Сравнение с альтернативами

Вариант А1 сокращает число промежуточных компонентов благодаря прямой постановке задачи. А2 выносит эту операцию в отдельный диспетчер. BackgroundTasks проще разворачивать, но работают в процессе API и не предоставляют встроенной долговременной очереди, хранилища статусов и автоматического retry. Celery требует брокер и отдельный обработчик, но позволяет отделить выполнение задач от HTTP-сервера и масштабировать обработчики.

По [командному сравнительному эксперименту](https://github.com/ogneva-ppp/-business-metrics-analyzer/blob/feature/lab6-submission/docs/benchmark/comparison.md) в первом прогоне А1 показал среднее полное время 5,184 мс, А2 — 5,948 мс; медианы составили 4,475 и 4,305 мс. В повторном прогоне медиана А1 (`36faffa`) составила 4,371 мс, А2 (`23da22c`) — 5,229 мс. Разница — 0,858 мс, или 16,4% относительно А2. Вывод относится к конкретному прогону. Локальное демонстрационное время 1,556 с получено в иных условиях и не сопоставляется напрямую с этим экспериментом.

## Вывод

Реальный запуск фоновой задачи, получение её статуса и результата, сохранение KPI и повторный пересчёт без дубликатов подтверждены. Семь дополнительных тестов А1 прошли в составе полного набора из 32 тестов. Механизм повторных попыток проверен автоматизированно. Решение подходит для выполнения фоновых операций с отдельным обработчиком и отслеживанием состояния задачи.
