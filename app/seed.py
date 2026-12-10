from sqlite3 import Connection

from app.schemas import OptionCreate, QuestionCreate, QuizCreate
from app.services import create_quiz

DEMO_QUIZZES = [
    QuizCreate(
        title="Основы DevOps и Docker",
        description="Проверка базовых знаний о контейнерах, Dockerfile, CI/CD и реестрах образов.",
        category="DevOps",
        questions=[
            QuestionCreate(
                text="Какой файл описывает инструкции для сборки Docker-образа?",
                question_type="single",
                options=[
                    OptionCreate(text="Dockerfile", is_correct=True),
                    OptionCreate(text="package.json", is_correct=False),
                    OptionCreate(text="Makefile.yml", is_correct=False),
                    OptionCreate(text="docker.ini", is_correct=False),
                ],
            ),
            QuestionCreate(
                text="Какие из перечисленных сервисов относятся к реестрам контейнерных образов?",
                question_type="multiple",
                options=[
                    OptionCreate(text="GitHub Container Registry (ghcr.io)", is_correct=True),
                    OptionCreate(text="Docker Hub", is_correct=True),
                    OptionCreate(text="GitHub Pages", is_correct=False),
                    OptionCreate(text="Swagger UI", is_correct=False),
                ],
            ),
            QuestionCreate(
                text="Что запускается в GitHub Actions при создании Pull Request в данном проекте?",
                question_type="single",
                options=[
                    OptionCreate(text="Автоматические тесты", is_correct=True),
                    OptionCreate(text="Удаление основной ветки", is_correct=False),
                    OptionCreate(text="Перезагрузка локального ПК", is_correct=False),
                ],
            ),
        ],
    ),
    QuizCreate(
        title="HTTP, REST API и OpenAPI",
        description="Базовые понятия проектирования веб-сервисов и документации API.",
        category="Веб-разработка",
        questions=[
            QuestionCreate(
                text="Какой HTTP-метод обычно используется для создания нового ресурса?",
                question_type="single",
                options=[
                    OptionCreate(text="GET", is_correct=False),
                    OptionCreate(text="POST", is_correct=True),
                    OptionCreate(text="DELETE", is_correct=False),
                    OptionCreate(text="HEAD", is_correct=False),
                ],
            ),
            QuestionCreate(
                text="Какой HTTP-статус означает, что запрашиваемый ресурс не найден?",
                question_type="single",
                options=[
                    OptionCreate(text="200 OK", is_correct=False),
                    OptionCreate(text="201 Created", is_correct=False),
                    OptionCreate(text="404 Not Found", is_correct=True),
                    OptionCreate(text="500 Internal Server Error", is_correct=False),
                ],
            ),
            QuestionCreate(
                text="Для чего нужен механизм CORS в серверном приложении?",
                question_type="single",
                options=[
                    OptionCreate(
                        text="Разрешает браузеру выполнять запросы с другого домена (например, с GitHub Pages на localhost)",
                        is_correct=True,
                    ),
                    OptionCreate(text="Сжимает Docker-образ перед публикацией", is_correct=False),
                    OptionCreate(text="Шифрует базу данных SQLite", is_correct=False),
                ],
            ),
        ],
    ),
]


def seed_if_empty(conn: Connection) -> None:
    row = conn.execute("SELECT COUNT(*) AS cnt FROM quizzes").fetchone()
    if row["cnt"] == 0:
        for quiz in DEMO_QUIZZES:
            create_quiz(conn, quiz)
