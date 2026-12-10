import inspect
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, HTTPException, Query, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware

from app import services
from app.database import get_connection, init_db
from app.schemas import (
    AttemptSummary,
    HealthResponse,
    QuestionCreate,
    QuestionOut,
    QuizAttemptResult,
    QuizCreate,
    QuizDetail,
    QuizPlayDetail,
    QuizStats,
    QuizSubmitRequest,
    QuizSummary,
    QuizUpdate,
)
from app.seed import seed_if_empty


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    init_db()
    with get_connection() as conn:
        seed_if_empty(conn)
    yield


app = FastAPI(
    title="Конструктор викторин API",
    description=(
        "REST API серверного приложения «Конструктор викторин» (курсовая работа). "
        "Позволяет создавать и редактировать викторины с вопросами, проходить их "
        "с автоматическим подсчётом баллов и просматривать статистику попыток."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

_cors_kwargs = {
    "allow_origins": ["*"],
    "allow_credentials": False,
    "allow_methods": ["*"],
    "allow_headers": ["*"],
}
if "allow_private_network" in inspect.signature(CORSMiddleware.__init__).parameters:
    _cors_kwargs["allow_private_network"] = True

app.add_middleware(CORSMiddleware, **_cors_kwargs)


@app.middleware("http")
async def add_private_network_header(request: Request, call_next):
    response: Response = await call_next(request)
    if request.headers.get("access-control-request-private-network") == "true":
        response.headers["Access-Control-Allow-Private-Network"] = "true"
    return response


@app.get("/health", response_model=HealthResponse, tags=["Служебные"])
def health_check() -> HealthResponse:
    with get_connection() as conn:
        row = conn.execute("SELECT COUNT(*) AS cnt FROM quizzes").fetchone()
    return HealthResponse(
        status="ok",
        service="quiz-builder-api",
        quizzes_count=int(row["cnt"]),
    )


@app.get("/api/quizzes", response_model=list[QuizSummary], tags=["Викторины"])
def list_quizzes(
    category: str | None = Query(default=None, description="Фильтр по категории"),
    search: str | None = Query(default=None, description="Поиск по названию или описанию"),
) -> list[QuizSummary]:
    with get_connection() as conn:
        return services.list_quizzes(conn, category=category, search=search)


@app.post(
    "/api/quizzes",
    response_model=QuizDetail,
    status_code=status.HTTP_201_CREATED,
    tags=["Викторины"],
)
def create_quiz(payload: QuizCreate) -> QuizDetail:
    with get_connection() as conn:
        return services.create_quiz(conn, payload)


@app.get("/api/quizzes/{quiz_id}", response_model=QuizDetail, tags=["Викторины"])
def get_quiz(quiz_id: int) -> QuizDetail:
    with get_connection() as conn:
        quiz = services.get_quiz(conn, quiz_id)
    if quiz is None:
        raise HTTPException(status_code=404, detail="Викторина не найдена")
    return quiz


@app.get("/api/quizzes/{quiz_id}/play", response_model=QuizPlayDetail, tags=["Прохождение"])
def get_quiz_for_play(quiz_id: int) -> QuizPlayDetail:
    with get_connection() as conn:
        quiz = services.get_quiz_for_play(conn, quiz_id)
    if quiz is None:
        raise HTTPException(status_code=404, detail="Викторина не найдена")
    return quiz


@app.put("/api/quizzes/{quiz_id}", response_model=QuizDetail, tags=["Викторины"])
def update_quiz(quiz_id: int, payload: QuizUpdate) -> QuizDetail:
    with get_connection() as conn:
        quiz = services.update_quiz(conn, quiz_id, payload)
    if quiz is None:
        raise HTTPException(status_code=404, detail="Викторина не найдена")
    return quiz


@app.delete(
    "/api/quizzes/{quiz_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Викторины"],
)
def delete_quiz(quiz_id: int) -> Response:
    with get_connection() as conn:
        deleted = services.delete_quiz(conn, quiz_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Викторина не найдена")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post(
    "/api/quizzes/{quiz_id}/questions",
    response_model=QuestionOut,
    status_code=status.HTTP_201_CREATED,
    tags=["Вопросы"],
)
def add_question(quiz_id: int, payload: QuestionCreate) -> QuestionOut:
    with get_connection() as conn:
        question = services.add_question(conn, quiz_id, payload)
    if question is None:
        raise HTTPException(status_code=404, detail="Викторина не найдена")
    return question


@app.put(
    "/api/quizzes/{quiz_id}/questions/{question_id}",
    response_model=QuestionOut,
    tags=["Вопросы"],
)
def update_question(
    quiz_id: int, question_id: int, payload: QuestionCreate
) -> QuestionOut:
    with get_connection() as conn:
        question = services.update_question(conn, quiz_id, question_id, payload)
    if question is None:
        raise HTTPException(status_code=404, detail="Вопрос или викторина не найдены")
    return question


@app.delete(
    "/api/quizzes/{quiz_id}/questions/{question_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["Вопросы"],
)
def delete_question(quiz_id: int, question_id: int) -> Response:
    with get_connection() as conn:
        deleted = services.delete_question(conn, quiz_id, question_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Вопрос или викторина не найдены")
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post(
    "/api/quizzes/{quiz_id}/submit",
    response_model=QuizAttemptResult,
    tags=["Прохождение"],
)
def submit_quiz(quiz_id: int, payload: QuizSubmitRequest) -> QuizAttemptResult:
    with get_connection() as conn:
        result = services.submit_quiz(
            conn,
            quiz_id=quiz_id,
            player_name=payload.player_name,
            answers=payload.answers,
        )
    if result is None:
        raise HTTPException(status_code=404, detail="Викторина не найдена")
    return result


@app.get("/api/quizzes/{quiz_id}/stats", response_model=QuizStats, tags=["Статистика"])
def get_quiz_stats(quiz_id: int) -> QuizStats:
    with get_connection() as conn:
        stats = services.get_quiz_stats(conn, quiz_id)
    if stats is None:
        raise HTTPException(status_code=404, detail="Викторина не найдена")
    return stats


@app.get("/api/attempts", response_model=list[AttemptSummary], tags=["Статистика"])
def list_attempts(
    limit: int = Query(default=30, ge=1, le=100, description="Максимальное число записей")
) -> list[AttemptSummary]:
    with get_connection() as conn:
        return services.list_attempts(conn, limit=limit)
