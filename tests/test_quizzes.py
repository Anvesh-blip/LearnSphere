
from uuid import uuid4
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


# ---------------- HELPER FUNCTIONS ----------------


def create_user_and_login(role):
    user = {
        "full_name": "Quiz Test User",
        "email": f"{role}_{uuid4().hex}@example.com",
        "password": "TestPass@123",
        "role": role
    }

    if role == "student":
        register_response = client.post(
            "/auth/register",
            json=user
        )
        assert register_response.status_code == 201

    else:
        from app.db.database import SessionLocal
        from app.models.user import User
        from pwdlib import PasswordHash

        password_hash = PasswordHash.recommended()
        db = SessionLocal()

        try:
            new_user = User(
                full_name=user["full_name"],
                email=user["email"],
                hashed_password=password_hash.hash(user["password"]),
                role=role,
                is_active=True
            )

            db.add(new_user)
            db.commit()
        finally:
            db.close()

    login_response = client.post(
        "/auth/login",
        json={
            "email": user["email"],
            "password": user["password"]
        }
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]
    user_id = login_response.json()["user"]["id"]

    headers = {"Authorization": f"Bearer {token}"}

    return headers, user_id

def create_course(instructor_headers):
    response = client.post(
        "/courses/",
        headers=instructor_headers,
        json={
            "title": "Quiz Testing Course",
            "description": "Course for quiz tests",
            "price": 299
        }
    )
    assert response.status_code == 201
    return response.json()


def create_quiz(instructor_headers, course_id, published=True):
    response = client.post(
        "/quizzes/",
        headers=instructor_headers,
        json={
            "title": "Python Quiz",
            "description": "Python fundamentals",
            "course_id": course_id,
            "is_published": published
        }
    )
    assert response.status_code == 201
    return response.json()


def create_question(instructor_headers, quiz_id):
    response = client.post(
        f"/quizzes/{quiz_id}/questions",
        headers=instructor_headers,
        json={
            "question_text": "Which file extension is used for Python?",
            "option_a": ".py",
            "option_b": ".java",
            "option_c": ".cpp",
            "option_d": ".html",
            "correct_answer": "A"
        }
    )
    assert response.status_code == 201
    return response.json()


def enroll_student(student_headers, course_id):
    response = client.post(
        "/enrollments/",
        headers=student_headers,
        json={"course_id": course_id}
    )
    assert response.status_code == 201


def setup_quiz(published=True):
    instructor, instructor_id = create_user_and_login("instructor")
    student, student_id = create_user_and_login("student")

    course = create_course(instructor)

    # Publish the course so its quizzes can be accessed publicly.
    publish_response = client.post(
        f"/courses/{course['id']}/publish",
        headers=instructor
    )
    assert publish_response.status_code == 200

    quiz = create_quiz(instructor, course["id"], published)
    question = create_question(instructor, quiz["id"])

    return (
        instructor,
        student,
        student_id,
        course,
        quiz,
        question
    )

# ---------------- QUIZ CREATION TESTS ----------------

def test_instructor_can_create_quiz():
    instructor, instructor_id = create_user_and_login("instructor")
    course = create_course(instructor)

    response = client.post(
        "/quizzes/",
        headers=instructor,
        json={
            "title": "Python Basics",
            "description": "Basic Python questions",
            "course_id": course["id"],
            "is_published": True
        }
    )

    assert response.status_code == 201
    assert response.json()["title"] == "Python Basics"


def test_student_cannot_create_quiz():
    student, student_id = create_user_and_login("student")
    instructor, instructor_id = create_user_and_login("instructor")
    course = create_course(instructor)

    response = client.post(
        "/quizzes/",
        headers=student,
        json={
            "title": "Student Quiz",
            "course_id": course["id"],
            "is_published": True
        }
    )

    assert response.status_code == 403


def test_create_quiz_for_nonexistent_course():
    instructor, instructor_id = create_user_and_login("instructor")

    response = client.post(
        "/quizzes/",
        headers=instructor,
        json={
            "title": "Missing Course Quiz",
            "course_id": 999999,
            "is_published": True
        }
    )

    assert response.status_code == 404


def test_instructor_cannot_create_quiz_for_another_instructors_course():
    instructor1, instructor1_id = create_user_and_login("instructor")
    instructor2, instructor2_id = create_user_and_login("instructor")

    course = create_course(instructor1)

    response = client.post(
        "/quizzes/",
        headers=instructor2,
        json={
            "title": "Unauthorized Quiz",
            "course_id": course["id"],
            "is_published": True
        }
    )

    assert response.status_code == 403


# ---------------- QUESTION TESTS ----------------

def test_instructor_can_add_question():
    instructor, student, student_id, course, quiz, question = setup_quiz()

    assert question["question_text"] == (
        "Which file extension is used for Python?"
    )


def test_student_cannot_add_question():
    instructor, student, student_id, course, quiz, question = setup_quiz()

    response = client.post(
        f"/quizzes/{quiz['id']}/questions",
        headers=student,
        json={
            "question_text": "What is Python?",
            "option_a": "Language",
            "option_b": "Browser",
            "option_c": "Database",
            "option_d": "Operating system",
            "correct_answer": "A"
        }
    )

    assert response.status_code == 403


def test_question_response_does_not_expose_correct_answer():
    instructor, student, student_id, course, quiz, question = setup_quiz()

    response = client.get(
        f"/quizzes/{quiz['id']}/questions"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert "correct_answer" not in response.json()[0]


def test_unpublished_quiz_is_not_public():
    instructor, student, student_id, course, quiz, question = setup_quiz(
        published=False
    )

    response = client.get(f"/quizzes/{quiz['id']}")

    assert response.status_code == 404


def test_public_quiz_list_only_contains_published_quizzes():
    instructor, instructor_id = create_user_and_login("instructor")
    course = create_course(instructor)

    # Publish the course first
    publish_response = client.post(
        f"/courses/{course['id']}/publish",
        headers=instructor
    )
    assert publish_response.status_code == 200

    published_quiz = create_quiz(instructor, course["id"], True)
    unpublished_quiz = create_quiz(instructor, course["id"], False)

    response = client.get("/quizzes/")

    assert response.status_code == 200

    quiz_ids = [quiz["id"] for quiz in response.json()]

    assert published_quiz["id"] in quiz_ids
    assert unpublished_quiz["id"] not in quiz_ids
def test_published_quiz_under_unpublished_course_is_not_public():
    instructor, instructor_id = create_user_and_login("instructor")

    # Create a course but do NOT publish it.
    course = create_course(instructor)

    # Publish the quiz while its course remains unpublished.
    quiz = create_quiz(instructor, course["id"], True)
    create_question(instructor, quiz["id"])

    # The quiz must not appear in the public quiz list.
    list_response = client.get("/quizzes/")
    assert list_response.status_code == 200
    quiz_ids = [item["id"] for item in list_response.json()]
    assert quiz["id"] not in quiz_ids

    # Quiz details must not be publicly accessible.
    detail_response = client.get(f"/quizzes/{quiz['id']}")
    assert detail_response.status_code == 404

    # Quiz questions must not be publicly accessible.
    questions_response = client.get(
        f"/quizzes/{quiz['id']}/questions"
    )
    assert questions_response.status_code == 404


# ---------------- QUIZ SUBMISSION TESTS ----------------

def test_student_can_submit_published_quiz():
    instructor, student, student_id, course, quiz, question = setup_quiz()

    enroll_student(student, course["id"])

    response = client.post(
        f"/quizzes/{quiz['id']}/submit/{student_id}",
        headers=student,
        json={
            "answers": [
                {
                    "question_id": question["id"],
                    "selected_answer": "A"
                }
            ]
        }
    )

    assert response.status_code == 201
    assert response.json()["score"] == 1
    assert response.json()["total_questions"] == 1


def test_student_cannot_submit_without_enrollment():
    instructor, student, student_id, course, quiz, question = setup_quiz()

    response = client.post(
        f"/quizzes/{quiz['id']}/submit/{student_id}",
        headers=student,
        json={
            "answers": [
                {
                    "question_id": question["id"],
                    "selected_answer": "A"
                }
            ]
        }
    )

    assert response.status_code == 403


def test_student_cannot_submit_unpublished_quiz():
    instructor, student, student_id, course, quiz, question = setup_quiz(
        published=False
    )

    enroll_student(student, course["id"])

    response = client.post(
        f"/quizzes/{quiz['id']}/submit/{student_id}",
        headers=student,
        json={
            "answers": [
                {
                    "question_id": question["id"],
                    "selected_answer": "A"
                }
            ]
        }
    )

    assert response.status_code == 403


def test_student_cannot_submit_for_another_student():
    instructor, student, student_id, course, quiz, question = setup_quiz()

    enroll_student(student, course["id"])

    another_student, another_student_id = create_user_and_login("student")

    response = client.post(
        f"/quizzes/{quiz['id']}/submit/{student_id}",
        headers=another_student,
        json={
            "answers": [
                {
                    "question_id": question["id"],
                    "selected_answer": "A"
                }
            ]
        }
    )

    assert response.status_code == 403


def test_wrong_answer_gives_zero_score():
    instructor, student, student_id, course, quiz, question = setup_quiz()

    enroll_student(student, course["id"])

    response = client.post(
        f"/quizzes/{quiz['id']}/submit/{student_id}",
        headers=student,
        json={
            "answers": [
                {
                    "question_id": question["id"],
                    "selected_answer": "B"
                }
            ]
        }
    )

    assert response.status_code == 201
    assert response.json()["score"] == 0


def test_question_from_another_quiz_cannot_be_submitted():
    instructor, student, student_id, course, quiz, question = setup_quiz()

    another_quiz = create_quiz(instructor, course["id"])
    another_question = create_question(instructor, another_quiz["id"])

    enroll_student(student, course["id"])

    response = client.post(
        f"/quizzes/{quiz['id']}/submit/{student_id}",
        headers=student,
        json={
            "answers": [
                {
                    "question_id": another_question["id"],
                    "selected_answer": "A"
                }
            ]
        }
    )

    assert response.status_code == 400


def test_duplicate_answer_for_same_question_is_rejected():
    instructor, student, student_id, course, quiz, question = setup_quiz()

    enroll_student(student, course["id"])

    response = client.post(
        f"/quizzes/{quiz['id']}/submit/{student_id}",
        headers=student,
        json={
            "answers": [
                {
                    "question_id": question["id"],
                    "selected_answer": "A"
                },
                {
                    "question_id": question["id"],
                    "selected_answer": "B"
                }
            ]
        }
    )

    assert response.status_code == 400


# ---------------- ATTEMPT AND REVIEW TESTS ----------------

def test_student_can_view_own_attempts():
    instructor, student, student_id, course, quiz, question = setup_quiz()

    enroll_student(student, course["id"])

    submit_response = client.post(
        f"/quizzes/{quiz['id']}/submit/{student_id}",
        headers=student,
        json={
            "answers": [
                {
                    "question_id": question["id"],
                    "selected_answer": "A"
                }
            ]
        }
    )

    assert submit_response.status_code == 201

    response = client.get(
        f"/quizzes/attempts/student/{student_id}",
        headers=student
    )

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_student_cannot_view_another_students_attempts():
    instructor, student, student_id, course, quiz, question = setup_quiz()

    another_student, another_student_id = create_user_and_login("student")

    response = client.get(
        f"/quizzes/attempts/student/{student_id}",
        headers=another_student
    )

    assert response.status_code == 403


def test_student_can_review_own_attempt():
    instructor, student, student_id, course, quiz, question = setup_quiz()

    enroll_student(student, course["id"])

    submit_response = client.post(
        f"/quizzes/{quiz['id']}/submit/{student_id}",
        headers=student,
        json={
            "answers": [
                {
                    "question_id": question["id"],
                    "selected_answer": "A"
                }
            ]
        }
    )

    attempt_id = submit_response.json()["id"]

    response = client.get(
        f"/quizzes/attempts/{attempt_id}/review",
        headers=student
    )

    assert response.status_code == 200
    assert response.json()["score"] == 1
    assert len(response.json()["answers"]) == 1
    assert response.json()["answers"][0]["correct_answer"] == "A"


def test_student_cannot_review_another_students_attempt():
    instructor, student, student_id, course, quiz, question = setup_quiz()

    enroll_student(student, course["id"])

    submit_response = client.post(
        f"/quizzes/{quiz['id']}/submit/{student_id}",
        headers=student,
        json={
            "answers": [
                {
                    "question_id": question["id"],
                    "selected_answer": "A"
                }
            ]
        }
    )

    attempt_id = submit_response.json()["id"]

    another_student, another_student_id = create_user_and_login("student")

    response = client.get(
        f"/quizzes/attempts/{attempt_id}/review",
        headers=another_student
    )

    assert response.status_code == 404
