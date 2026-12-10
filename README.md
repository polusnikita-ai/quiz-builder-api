# Конструктор викторин — Серверная часть (API)

Курсовая работа: серверное REST API приложение «Конструктор викторин» с автоматическим тестированием, документацией OpenAPI (Swagger UI) и CI/CD на базе GitHub Actions.

## Возможности

- Полный CRUD для викторин и вопросов (одиночный и множественный выбор).
- Безопасный режим прохождения (`/api/quizzes/{id}/play`), не раскрывающий правильные ответы до отправки.
- Проверка ответов, расчёт баллов и процента, сохранение истории попыток и статистики.
- Встроенная БД SQLite с автоматическим заполнением демонстрационных викторин при первом запуске.
- Поддержка CORS и Private Network Access для работы с клиентским интерфейсом на GitHub Pages.

## Локальный запуск

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```

После запуска API доступно по адресу `http://localhost:8000`, интерактивная документация — по адресу `http://localhost:8000/docs`.

## Запуск автотестов

```bash
pytest -v
```

## Сборка и запуск в Docker

Локальная сборка:

```bash
docker build -t quiz-builder-api .
docker run --rm -p 8000:8000 quiz-builder-api
```

Запуск опубликованного образа из GitHub Container Registry:

```bash
docker run --rm -p 8000:8000 ghcr.io/<ваш-username>/quiz-builder-api:latest
```

## Обновление OpenAPI-документации

```bash
python scripts/export_openapi.py
```

## Настройка GitHub-репозитория

1. Создайте публичный репозиторий `quiz-builder-api` и отправьте код в ветку `main`.
2. В разделе **Settings -> Pages** выберите **Source: GitHub Actions**.
3. После первого выполнения workflow `CD — Публикация Docker-образа и Swagger UI` откройте опубликованный пакет в разделе **Packages** -> **Package settings** -> **Change visibility** -> **Public**, чтобы образ скачивался без авторизации.
4. На главной странице репозитория нажмите на значок шестерёнки рядом с **About** и укажите ссылку на GitHub Pages в поле **Website**.

