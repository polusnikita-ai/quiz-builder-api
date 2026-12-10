def test_health_and_demo_seed(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["quizzes_count"] == 2

    quizzes = client.get("/api/quizzes").json()
    assert len(quizzes) == 2


def test_cors_and_private_network_headers(client):
    resp = client.options(
        "/api/quizzes",
        headers={
            "Origin": "https://example.github.io",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Private-Network": "true",
        },
    )
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "*"
    assert resp.headers.get("access-control-allow-private-network") == "true"


def test_quiz_crud_and_questions_lifecycle(client):
    create_payload = {
        "title": "Тест по Python",
        "description": "Проверка синтаксиса Python",
        "category": "Программирование",
        "questions": [
            {
                "text": "Какой тип у [] в Python?",
                "question_type": "single",
                "options": [
                    {"text": "list", "is_correct": True},
                    {"text": "tuple", "is_correct": False},
                ],
            }
        ],
    }
    created = client.post("/api/quizzes", json=create_payload)
    assert created.status_code == 201
    quiz = created.json()
    quiz_id = quiz["id"]
    assert quiz["title"] == "Тест по Python"
    assert len(quiz["questions"]) == 1

    # Обновление метаданных
    updated = client.put(
        f"/api/quizzes/{quiz_id}",
        json={
            "title": "Тест по Python 3",
            "description": "Обновлённое описание",
            "category": "Python",
        },
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Тест по Python 3"

    # Добавление вопроса
    q_resp = client.post(
        f"/api/quizzes/{quiz_id}/questions",
        json={
            "text": "Выберите неизменяемые типы",
            "question_type": "multiple",
            "options": [
                {"text": "tuple", "is_correct": True},
                {"text": "str", "is_correct": True},
                {"text": "list", "is_correct": False},
            ],
        },
    )
    assert q_resp.status_code == 201
    q_id = q_resp.json()["id"]

    # Режим прохождения не раскрывает is_correct
    play_resp = client.get(f"/api/quizzes/{quiz_id}/play")
    assert play_resp.status_code == 200
    play_data = play_resp.json()
    assert len(play_data["questions"]) == 2
    for q in play_data["questions"]:
        for opt in q["options"]:
            assert "is_correct" not in opt

    # Удаление вопроса
    del_q = client.delete(f"/api/quizzes/{quiz_id}/questions/{q_id}")
    assert del_q.status_code == 204

    # Удаление викторины
    del_quiz = client.delete(f"/api/quizzes/{quiz_id}")
    assert del_quiz.status_code == 204
    assert client.get(f"/api/quizzes/{quiz_id}").status_code == 404


def test_submit_quiz_and_stats(client):
    quizzes = client.get("/api/quizzes").json()
    quiz_id = quizzes[0]["id"]
    detail = client.get(f"/api/quizzes/{quiz_id}").json()

    answers = []
    for q in detail["questions"]:
        correct_ids = [o["id"] for o in q["options"] if o["is_correct"]]
        answers.append({"question_id": q["id"], "selected_option_ids": correct_ids})

    submit = client.post(
        f"/api/quizzes/{quiz_id}/submit",
        json={"player_name": "Студент", "answers": answers},
    )
    assert submit.status_code == 200
    result = submit.json()
    assert result["score"] == result["max_score"]
    assert result["percentage"] == 100.0

    stats = client.get(f"/api/quizzes/{quiz_id}/stats").json()
    assert stats["attempt_count"] == 1
    assert stats["avg_percentage"] == 100.0
    assert stats["best_percentage"] == 100.0

    attempts = client.get("/api/attempts").json()
    assert len(attempts) == 1
    assert attempts[0]["player_name"] == "Студент"


def test_not_found_and_validation_errors(client):
    assert client.get("/api/quizzes/99999").status_code == 404
    assert client.get("/api/quizzes/99999/play").status_code == 404
    assert client.delete("/api/quizzes/99999").status_code == 404
    bad = client.post("/api/quizzes", json={"title": ""})
    assert bad.status_code == 422
