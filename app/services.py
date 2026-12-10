from datetime import datetime, timezone
from sqlite3 import Connection

from app.schemas import (
    AnswerSubmission,
    AttemptSummary,
    OptionOut,
    OptionPublicOut,
    QuestionCreate,
    QuestionOut,
    QuestionPublicOut,
    QuestionResult,
    QuizAttemptResult,
    QuizCreate,
    QuizDetail,
    QuizPlayDetail,
    QuizStats,
    QuizSummary,
    QuizUpdate,
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def evaluate_quiz_answers(
    questions: list[QuestionOut],
    answers: list[AnswerSubmission],
) -> tuple[int, int, float, list[QuestionResult]]:
    """Подсчитывает баллы, процент и детализацию по каждому вопросу."""
    answer_map: dict[int, set[int]] = {
        a.question_id: set(a.selected_option_ids) for a in answers
    }
    details: list[QuestionResult] = []
    score = 0

    for question in questions:
        correct_ids = sorted(opt.id for opt in question.options if opt.is_correct)
        selected_ids = sorted(answer_map.get(question.id, set()))
        is_correct = bool(correct_ids) and selected_ids == correct_ids
        if is_correct:
            score += 1
        details.append(
            QuestionResult(
                question_id=question.id,
                question_text=question.text,
                is_correct=is_correct,
                selected_option_ids=selected_ids,
                correct_option_ids=correct_ids,
            )
        )

    max_score = len(questions)
    percentage = round((score / max_score) * 100, 1) if max_score > 0 else 0.0
    return score, max_score, percentage, details


def _load_questions(conn: Connection, quiz_id: int) -> list[QuestionOut]:
    q_rows = conn.execute(
        """
        SELECT id, text, question_type, position
        FROM questions
        WHERE quiz_id = ?
        ORDER BY position ASC, id ASC
        """,
        (quiz_id,),
    ).fetchall()

    questions: list[QuestionOut] = []
    for q in q_rows:
        o_rows = conn.execute(
            """
            SELECT id, text, is_correct
            FROM options
            WHERE question_id = ?
            ORDER BY id ASC
            """,
            (q["id"],),
        ).fetchall()
        questions.append(
            QuestionOut(
                id=q["id"],
                text=q["text"],
                question_type=q["question_type"],
                position=q["position"],
                options=[
                    OptionOut(
                        id=o["id"],
                        text=o["text"],
                        is_correct=bool(o["is_correct"]),
                    )
                    for o in o_rows
                ],
            )
        )
    return questions


def _insert_question(
    conn: Connection, quiz_id: int, question: QuestionCreate, position: int
) -> int:
    cur = conn.execute(
        """
        INSERT INTO questions (quiz_id, text, question_type, position)
        VALUES (?, ?, ?, ?)
        """,
        (quiz_id, question.text.strip(), question.question_type, position),
    )
    question_id = int(cur.lastrowid)
    for opt in question.options:
        conn.execute(
            """
            INSERT INTO options (question_id, text, is_correct)
            VALUES (?, ?, ?)
            """,
            (question_id, opt.text.strip(), 1 if opt.is_correct else 0),
        )
    return question_id


def list_quizzes(
    conn: Connection,
    category: str | None = None,
    search: str | None = None,
) -> list[QuizSummary]:
    query = """
        SELECT
            q.id,
            q.title,
            q.description,
            q.category,
            q.created_at,
            (SELECT COUNT(*) FROM questions qs WHERE qs.quiz_id = q.id) AS question_count,
            (SELECT COUNT(*) FROM attempts a WHERE a.quiz_id = q.id) AS attempt_count,
            (SELECT ROUND(AVG(a.percentage), 1) FROM attempts a WHERE a.quiz_id = q.id) AS avg_percentage
        FROM quizzes q
        WHERE 1 = 1
    """
    params: list[str] = []
    if category:
        query += " AND LOWER(q.category) = LOWER(?)"
        params.append(category.strip())
    if search:
        query += " AND (LOWER(q.title) LIKE LOWER(?) OR LOWER(q.description) LIKE LOWER(?))"
        pattern = f"%{search.strip()}%"
        params.extend([pattern, pattern])
    query += " ORDER BY q.id DESC"

    rows = conn.execute(query, params).fetchall()
    return [
        QuizSummary(
            id=r["id"],
            title=r["title"],
            description=r["description"],
            category=r["category"],
            created_at=r["created_at"],
            question_count=r["question_count"],
            attempt_count=r["attempt_count"],
            avg_percentage=r["avg_percentage"],
        )
        for r in rows
    ]


def get_quiz(conn: Connection, quiz_id: int) -> QuizDetail | None:
    row = conn.execute(
        "SELECT id, title, description, category, created_at FROM quizzes WHERE id = ?",
        (quiz_id,),
    ).fetchone()
    if row is None:
        return None
    return QuizDetail(
        id=row["id"],
        title=row["title"],
        description=row["description"],
        category=row["category"],
        created_at=row["created_at"],
        questions=_load_questions(conn, quiz_id),
    )


def get_quiz_for_play(conn: Connection, quiz_id: int) -> QuizPlayDetail | None:
    quiz = get_quiz(conn, quiz_id)
    if quiz is None:
        return None
    public_questions = [
        QuestionPublicOut(
            id=q.id,
            text=q.text,
            question_type=q.question_type,
            position=q.position,
            options=[OptionPublicOut(id=o.id, text=o.text) for o in q.options],
        )
        for q in quiz.questions
    ]
    return QuizPlayDetail(
        id=quiz.id,
        title=quiz.title,
        description=quiz.description,
        category=quiz.category,
        questions=public_questions,
    )


def create_quiz(conn: Connection, payload: QuizCreate) -> QuizDetail:
    created_at = utc_now_iso()
    cur = conn.execute(
        """
        INSERT INTO quizzes (title, description, category, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (
            payload.title.strip(),
            payload.description.strip(),
            payload.category.strip(),
            created_at,
        ),
    )
    quiz_id = int(cur.lastrowid)
    for idx, question in enumerate(payload.questions):
        _insert_question(conn, quiz_id, question, idx)
    quiz = get_quiz(conn, quiz_id)
    assert quiz is not None
    return quiz


def update_quiz(conn: Connection, quiz_id: int, payload: QuizUpdate) -> QuizDetail | None:
    cur = conn.execute(
        """
        UPDATE quizzes
        SET title = ?, description = ?, category = ?
        WHERE id = ?
        """,
        (
            payload.title.strip(),
            payload.description.strip(),
            payload.category.strip(),
            quiz_id,
        ),
    )
    if cur.rowcount == 0:
        return None
    return get_quiz(conn, quiz_id)


def delete_quiz(conn: Connection, quiz_id: int) -> bool:
    cur = conn.execute("DELETE FROM quizzes WHERE id = ?", (quiz_id,))
    return cur.rowcount > 0


def add_question(
    conn: Connection, quiz_id: int, payload: QuestionCreate
) -> QuestionOut | None:
    exists = conn.execute("SELECT id FROM quizzes WHERE id = ?", (quiz_id,)).fetchone()
    if exists is None:
        return None
    pos_row = conn.execute(
        "SELECT COALESCE(MAX(position), -1) + 1 AS next_pos FROM questions WHERE quiz_id = ?",
        (quiz_id,),
    ).fetchone()
    next_pos = int(pos_row["next_pos"])
    question_id = _insert_question(conn, quiz_id, payload, next_pos)
    questions = _load_questions(conn, quiz_id)
    return next((q for q in questions if q.id == question_id), None)


def update_question(
    conn: Connection, quiz_id: int, question_id: int, payload: QuestionCreate
) -> QuestionOut | None:
    existing = conn.execute(
        "SELECT id FROM questions WHERE id = ? AND quiz_id = ?",
        (question_id, quiz_id),
    ).fetchone()
    if existing is None:
        return None
    conn.execute(
        "UPDATE questions SET text = ?, question_type = ? WHERE id = ?",
        (payload.text.strip(), payload.question_type, question_id),
    )
    conn.execute("DELETE FROM options WHERE question_id = ?", (question_id,))
    for opt in payload.options:
        conn.execute(
            "INSERT INTO options (question_id, text, is_correct) VALUES (?, ?, ?)",
            (question_id, opt.text.strip(), 1 if opt.is_correct else 0),
        )
    questions = _load_questions(conn, quiz_id)
    return next((q for q in questions if q.id == question_id), None)


def delete_question(conn: Connection, quiz_id: int, question_id: int) -> bool:
    cur = conn.execute(
        "DELETE FROM questions WHERE id = ? AND quiz_id = ?",
        (question_id, quiz_id),
    )
    return cur.rowcount > 0


def submit_quiz(
    conn: Connection,
    quiz_id: int,
    player_name: str,
    answers: list[AnswerSubmission],
) -> QuizAttemptResult | None:
    quiz = get_quiz(conn, quiz_id)
    if quiz is None:
        return None
    score, max_score, percentage, details = evaluate_quiz_answers(
        quiz.questions, answers
    )
    created_at = utc_now_iso()
    clean_name = player_name.strip() or "Гость"
    cur = conn.execute(
        """
        INSERT INTO attempts (quiz_id, player_name, score, max_score, percentage, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (quiz_id, clean_name, score, max_score, percentage, created_at),
    )
    attempt_id = int(cur.lastrowid)
    return QuizAttemptResult(
        attempt_id=attempt_id,
        quiz_id=quiz_id,
        player_name=clean_name,
        score=score,
        max_score=max_score,
        percentage=percentage,
        created_at=created_at,
        details=details,
    )


def list_attempts(
    conn: Connection, quiz_id: int | None = None, limit: int = 30
) -> list[AttemptSummary]:
    query = """
        SELECT
            a.id,
            a.quiz_id,
            q.title AS quiz_title,
            a.player_name,
            a.score,
            a.max_score,
            a.percentage,
            a.created_at
        FROM attempts a
        JOIN quizzes q ON q.id = a.quiz_id
    """
    params: list[int] = []
    if quiz_id is not None:
        query += " WHERE a.quiz_id = ?"
        params.append(quiz_id)
    query += " ORDER BY a.id DESC LIMIT ?"
    params.append(limit)
    rows = conn.execute(query, params).fetchall()
    return [
        AttemptSummary(
            id=r["id"],
            quiz_id=r["quiz_id"],
            quiz_title=r["quiz_title"],
            player_name=r["player_name"],
            score=r["score"],
            max_score=r["max_score"],
            percentage=r["percentage"],
            created_at=r["created_at"],
        )
        for r in rows
    ]


def get_quiz_stats(conn: Connection, quiz_id: int) -> QuizStats | None:
    quiz_row = conn.execute(
        "SELECT id, title FROM quizzes WHERE id = ?", (quiz_id,)
    ).fetchone()
    if quiz_row is None:
        return None
    agg = conn.execute(
        """
        SELECT
            COUNT(*) AS attempt_count,
            ROUND(AVG(percentage), 1) AS avg_percentage,
            ROUND(MAX(percentage), 1) AS best_percentage
        FROM attempts
        WHERE quiz_id = ?
        """,
        (quiz_id,),
    ).fetchone()
    recent = list_attempts(conn, quiz_id=quiz_id, limit=10)
    return QuizStats(
        quiz_id=quiz_row["id"],
        quiz_title=quiz_row["title"],
        attempt_count=agg["attempt_count"],
        avg_percentage=agg["avg_percentage"],
        best_percentage=agg["best_percentage"],
        recent_attempts=recent,
    )
