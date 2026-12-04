import json

import pytest

from quiz import calculate_weighted_score, is_correct_answer, play_quiz
from quiz_loader import QuizDataError, load_questions


def make_question(number, difficulty="easy"):
    return {
        "question": f"Question {number}?",
        "options": {
            "A": "First",
            "B": "Second",
            "C": "Third",
            "D": "Fourth",
        },
        "correct_answer": "B",
        "difficulty": difficulty,
    }


def write_quiz(path, questions=None):
    data = {"questions": questions or [make_question(i) for i in range(5)]}
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_load_questions_reads_valid_json(tmp_path):
    path = write_quiz(tmp_path / "questions.json")

    questions = load_questions(path)

    assert len(questions) == 5
    assert questions[0]["correct_answer"] == "B"
    assert questions[0]["difficulty"] == "easy"


def test_load_questions_reports_missing_file(tmp_path):
    with pytest.raises(QuizDataError, match="read"):
        load_questions(tmp_path / "missing.json")


def test_load_questions_reports_malformed_json(tmp_path):
    path = tmp_path / "questions.json"
    path.write_text("{", encoding="utf-8")

    with pytest.raises(QuizDataError, match="read"):
        load_questions(path)


@pytest.mark.parametrize(
    "questions",
    [
        [make_question(i) for i in range(4)],
        [{**make_question(i), "options": {"A": "one"}} for i in range(5)],
        [{**make_question(i), "correct_answer": "X"} for i in range(5)],
        [{**make_question(i), "difficulty": "expert"} for i in range(5)],
        [{**make_question(i), "question": ""} for i in range(5)],
        [{**make_question(i), "correct_answer": []} for i in range(5)],
        [{**make_question(i), "difficulty": []} for i in range(5)],
    ],
)
def test_load_questions_rejects_invalid_data(tmp_path, questions):
    path = write_quiz(tmp_path / "questions.json", questions)

    with pytest.raises(QuizDataError):
        load_questions(path)


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        (" b ", True),
        ("", False),
        ("X", False),
    ],
)
def test_answer_checking_normalizes_case_and_whitespace(answer, expected):
    assert is_correct_answer(answer, "B") is expected


def test_weighted_score_counts_correct_answers_and_rounds_percentage():
    questions = [
        make_question(1, "easy"),
        make_question(2, "medium"),
        make_question(3, "hard"),
        make_question(4, "easy"),
        make_question(5, "medium"),
    ]

    assert calculate_weighted_score(questions, ["B", "B", "X", "B", "X"]) == (
        3,
        4,
        9,
        44,
    )


def test_play_quiz_loads_file_and_reports_weighted_result(tmp_path):
    path = write_quiz(
        tmp_path / "questions.json",
        [make_question(i, "medium" if i == 1 else "easy") for i in range(5)],
    )
    answers = iter([" b ", "X", "B", "B", "B"])
    output = []

    result = play_quiz(path, input_fn=lambda _: next(answers), output_fn=output.append)

    assert result == (4, 4, 6, 67)
    assert sum(line.strip().startswith("Question ") for line in output) == 5
    assert "4 out of 6 (67%)" in "\n".join(output)
