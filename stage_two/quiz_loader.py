import json
from pathlib import Path
from typing import TypedDict


class Question(TypedDict):
    question: str
    options: dict[str, str]
    correct_answer: str
    difficulty: str


class QuizDataError(ValueError):
    pass


def load_questions(path: str | Path) -> list[Question]:
    try:
        with Path(path).open(encoding="utf-8") as questions_file:
            data = json.load(questions_file)
    except (OSError, json.JSONDecodeError) as error:
        raise QuizDataError(
            f"Could not read valid quiz data from '{path}': {error}"
        ) from error

    if not isinstance(data, dict) or not isinstance(data.get("questions"), list):
        raise QuizDataError("Quiz data must contain a 'questions' list.")

    raw_questions = data["questions"]
    if len(raw_questions) < 5:
        raise QuizDataError("Quiz data must contain at least five questions.")

    questions = []
    for index, raw_question in enumerate(raw_questions, start=1):
        prefix = f"Question {index}"
        if not isinstance(raw_question, dict):
            raise QuizDataError(f"{prefix} must be an object.")

        text = raw_question.get("question")
        options = raw_question.get("options")
        correct_answer = raw_question.get("correct_answer")
        difficulty = raw_question.get("difficulty")

        if not isinstance(text, str) or not text.strip():
            raise QuizDataError(f"{prefix} must have non-empty question text.")
        if not isinstance(options, dict) or set(options) != {"A", "B", "C", "D"}:
            raise QuizDataError(f"{prefix} must have exactly options A, B, C, and D.")
        if any(not isinstance(value, str) or not value.strip() for value in options.values()):
            raise QuizDataError(f"{prefix} options must be non-empty text.")
        if not isinstance(correct_answer, str) or correct_answer not in {
            "A",
            "B",
            "C",
            "D",
        }:
            raise QuizDataError(f"{prefix} has an invalid correct_answer label.")
        if not isinstance(difficulty, str) or difficulty not in {
            "easy",
            "medium",
            "hard",
        }:
            raise QuizDataError(f"{prefix} has an unsupported difficulty.")

        questions.append(
            {
                "question": text,
                "options": options,
                "correct_answer": correct_answer,
                "difficulty": difficulty,
            }
        )

    return questions
