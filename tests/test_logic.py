import pytest
from pydantic import ValidationError

from app.schemas import AnswerSubmission, OptionCreate, OptionOut, QuestionCreate, QuestionOut
from app.services import evaluate_quiz_answers


def test_evaluate_single_and_multiple_choice():
    questions = [
        QuestionOut(
            id=1,
            text="Столица Франции?",
            question_type="single",
            position=0,
            options=[
                OptionOut(id=10, text="Париж", is_correct=True),
                OptionOut(id=11, text="Лион", is_correct=False),
            ],
        ),
        QuestionOut(
            id=2,
            text="Выберите чётные числа",
            question_type="multiple",
            position=1,
            options=[
                OptionOut(id=20, text="2", is_correct=True),
                OptionOut(id=21, text="3", is_correct=False),
                OptionOut(id=22, text="4", is_correct=True),
            ],
        ),
    ]
    answers = [
        AnswerSubmission(question_id=1, selected_option_ids=[10]),
        AnswerSubmission(question_id=2, selected_option_ids=[22, 20]),
    ]

    score, max_score, pct, details = evaluate_quiz_answers(questions, answers)
    assert score == 2
    assert max_score == 2
    assert pct == 100.0
    assert all(d.is_correct for d in details)


def test_evaluate_partial_multiple_choice_is_incorrect():
    questions = [
        QuestionOut(
            id=1,
            text="Выберите два правильных варианта",
            question_type="multiple",
            position=0,
            options=[
                OptionOut(id=1, text="A", is_correct=True),
                OptionOut(id=2, text="B", is_correct=True),
                OptionOut(id=3, text="C", is_correct=False),
            ],
        )
    ]
    answers = [AnswerSubmission(question_id=1, selected_option_ids=[1])]

    score, max_score, pct, details = evaluate_quiz_answers(questions, answers)
    assert score == 0
    assert max_score == 1
    assert pct == 0.0
    assert details[0].is_correct is False
    assert details[0].correct_option_ids == [1, 2]


def test_evaluate_empty_quiz():
    score, max_score, pct, details = evaluate_quiz_answers([], [])
    assert score == 0
    assert max_score == 0
    assert pct == 0.0
    assert details == []


def test_question_validation_requires_correct_option():
    with pytest.raises(ValidationError):
        QuestionCreate(
            text="Вопрос без правильного ответа",
            question_type="single",
            options=[
                OptionCreate(text="Вариант 1", is_correct=False),
                OptionCreate(text="Вариант 2", is_correct=False),
            ],
        )


def test_single_choice_forbids_multiple_correct_options():
    with pytest.raises(ValidationError):
        QuestionCreate(
            text="Вопрос с двумя правильными для single",
            question_type="single",
            options=[
                OptionCreate(text="Вариант 1", is_correct=True),
                OptionCreate(text="Вариант 2", is_correct=True),
            ],
        )
