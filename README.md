# Business Metrics Analyzer

Учебный проект по дисциплине «Проектирование и разработка бизнес-ориентированного программного обеспечения».

## Бизнес-задача

Расчёт и визуализация ключевых показателей эффективности (KPI) предприятия.

## Стек

- Python 3.10+
- pandas
- matplotlib

## Инструкция по запуску

python -m venv .venv

source .venv/bin/activate   # или .venv\Scripts\activate для Windows

pip install -r requirements.txt

python main.py

# Автор

Студент группы Б1123-38.03.05 ба(2)

ФИО: Огнева Полина Андреевна

# Планируемые метрики

- Выручка по месяцам
- Средняя выручка
- Рентабельность, %
- Рост выручки, %

# Работа с базой данных

По умолчанию используется SQLite. Для PostgreSQL задайте `DATABASE_URL` в файле `.env`.

Установка зависимостей и применение миграций:

```
pip install -r requirements.txt
alembic upgrade head
```

Заполнение базы тестовыми данными (`Faker.seed(42)`, данные воспроизводимы):

```
python -m scripts.seed_data
```

Очистка таблиц перед повторным заполнением:

```
python -m scripts.reset_db
```

Запуск тестов запросов:

```
pytest
```

Описание схемы и ER-диаграмма: [docs/database/schema.md](docs/database/schema.md)

## ПЗ № 6. Запуск и проверка

Из корня проекта установите зависимости, примените миграции и запустите тесты:

```bash
python -m pip install -r requirements.txt
python -m alembic upgrade head
python -m pytest -q
```

Для демонстрации А1 запустите Redis, Celery и API в трёх отдельных терминалах.
Команды Celery и API выполняются из одной папки проекта, чтобы оба процесса
использовали одну и ту же SQLite-базу.

**Терминал 1 — Redis**

```bash
docker run --rm -p 127.0.0.1:6379:6379 redis:7-alpine
```

**Терминал 2 — Celery**

```bash
python -m celery -A src.worker.celery_app:celery_app worker --pool=solo --loglevel=INFO
```

**Терминал 3 — API**

```bash
python -m uvicorn src.api.main:app
```

Откройте Swagger UI по адресу `http://127.0.0.1:8000/docs`. Выполните
`POST /kpi/recalculate/2026-01`, скопируйте `task_id` и проверьте его через
`GET /tasks/{task_id}`. Результат также доступен через `GET /kpi/2026-01`.
Если в базе пока нет продаж за выбранный месяц, значения будут нулевыми.

- [Ответы на контрольные вопросы](docs/control_questions.md). В приложении они доступны во вкладке «Ответы на вопросы».
- [Методика, таблица замеров и выводы](docs/benchmark/comparison.md).
- [А1 · Ксюша](https://github.com/ogneva-ppp/-business-metrics-analyzer/tree/feature/variant-a-ksusha)
- [А2 · Полина](https://github.com/ogneva-ppp/-business-metrics-analyzer/tree/feature/variant-a-polina)
- [Б1 · Настя](https://github.com/ogneva-ppp/-business-metrics-analyzer/tree/feature/variant-b-nastya)
- [Б2 · Эля](https://github.com/ogneva-ppp/-business-metrics-analyzer/tree/feature/variant-b-elya)

## Итоговый отчёт по ПЗ № 6

- [Общий отчёт по практическому занятию № 6](docs/practice_06_report.md)
- [Документация фоновых задач — вариант А1](docs/services/background_tasks.md)

### Результаты финального тестирования

Тестирование проведено 11.12.2026 в ветке `feature/lab6-submission`.

| Показатель | Результат |
|---|---:|
| Количество тестов | 32 |
| Успешно пройдено | 32 |
| Провалено тестов | 0 |
| Общее покрытие кода | 89% |
| Покрытие Celery Worker | 100% |
| Время тестирования | 66,95 с |

Команда для воспроизведения результатов:

    python -m pytest -v --cov=src --cov-report=term-missing --cov-report=html

### Участники команды

- Миньковская К. М. — вариант А1
- Огнева П. А. — вариант А2
- Якимовская А. А. — вариант Б1
- Фоменко Э. Г. — вариант Б2

[Итоговый Pull Request № 10](https://github.com/ogneva-ppp/-business-metrics-analyzer/pull/10)
