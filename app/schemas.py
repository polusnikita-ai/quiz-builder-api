from typing import Literal
from pydantic import BaseModel, Field, model_validator


class OptionCreate(BaseModel):
    text: str = Field(..., min_length=1, max_length=300, description="Текст варианта ответа")
    is_correct: bool = Field(default=False, description="Является ли вариант правильным")


class OptionOut(BaseModel):
    id: int
    text: str
    is_correct: bool


class OptionPublicOut(BaseModel):
    id: int
    text: str


class QuestionCreate(BaseModel):
    text: str = Field(..., min_length=1, max_length=500, description="Текст вопроса")
    question_type: Literal["single", "multiple"] = Field(
        default="single",
        description="Тип вопроса: single (один ответ) или multiple (несколько ответов)",
    )
    options: list[OptionCreate] = Field(..., min_length=2, max_length=8)

    @model_validator(mode="after")
    def validate_options(self) -> "QuestionCreate":
        correct_count = sum(1 for opt in self.options if opt.is_correct)
        if correct_count == 0:
            raise ValueError("У вопроса должен быть хотя бы один правильный вариант ответа")
        if self.question_type == "single" and correct_count > 1:
            raise ValueError("Для вопроса типа 'single' можно указать только один правильный ответ")
        return self


class QuestionOut(BaseModel):
    id: int
    text: str
    question_type: Literal["single", "multiple"]
    position: int
    options: list[OptionOut]


class QuestionPublicOut(BaseModel):
    id: int
    text: str
    question_type: Literal["single", "multiple"]
    position: int
    options: list[OptionPublicOut]


class QuizCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200, description="Название викторины")
    description: str = Field(default="", max_length=1000, description="Описание викторины")
    category: str = Field(default="Общие", min_length=1, max_length=100, description="Категория")
    questions: list[QuestionCreate] = Field(default_factory=list)


class QuizUpdate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(default="", max_length=1000)
    category: str = Field(default="Общие", min_length=1, max_length=100)


class QuizSummary(BaseModel):
    id: int
    title: str
    description: str
    category: str
    created_at: str
    question_count: int
    attempt_count: int
    avg_percentage: float | None = None


class QuizDetail(BaseModel):
    id: int
    title: str
    description: str
    category: str
    created_at: str
    questions: list[QuestionOut]


class QuizPlayDetail(BaseModel):
    id: int
    title: str
    description: str
    category: str
    questions: list[QuestionPublicOut]


class AnswerSubmission(BaseModel):
    question_id: int
    selected_option_ids: list[int] = Field(default_factory=list)


class QuizSubmitRequest(BaseModel):
    player_name: str = Field(default="Гость", min_length=1, max_length=100)
    answers: list[AnswerSubmission] = Field(default_factory=list)


class QuestionResult(BaseModel):
    question_id: int
    question_text: str
    is_correct: bool
    selected_option_ids: list[int]
    correct_option_ids: list[int]


class QuizAttemptResult(BaseModel):
    attempt_id: int
    quiz_id: int
    player_name: str
    score: int
    max_score: int
    percentage: float
    created_at: str
    details: list[QuestionResult]


class AttemptSummary(BaseModel):
    id: int
    quiz_id: int
    quiz_title: str
    player_name: str
    score: int
    max_score: int
    percentage: float
    created_at: str


class QuizStats(BaseModel):
    quiz_id: int
    quiz_title: str
    attempt_count: int
    avg_percentage: float | None = None
    best_percentage: float | None = None
    recent_attempts: list[AttemptSummary]


class HealthResponse(BaseModel):
    status: str
    service: str
    quizzes_count: int
