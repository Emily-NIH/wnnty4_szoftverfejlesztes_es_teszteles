import sys
from collections.abc import Callable, Sequence
from pathlib import Path

from quiz_loader import Question, QuizDataError, load_questions


WEIGHTS = {"easy": 1, "medium": 2, "hard": 3}
ANSWER_LABELS = {"A", "B", "C", "D"}
DEFAULT_QUESTIONS_PATH = Path(__file__).resolve().parent.parent / "quiz_questions.json"


def is_correct_answer(answer: str, correct_answer: str) -> bool:
    normalized_answer = answer.strip().upper()
    normalized_correct = correct_answer.strip().upper()
    return normalized_answer in ANSWER_LABELS and normalized_answer == normalized_correct


def calculate_weighted_score(
    questions: Sequence[Question], answers: Sequence[str]
) -> tuple[int, int, int, int]:
    if len(questions) != len(answers):
        raise ValueError("There must be exactly one answer per question.")

    correct_count = 0
    earned_points = 0
    maximum_points = 0
    for question, answer in zip(questions, answers):
        weight = WEIGHTS[question["difficulty"]]
        maximum_points += weight
        if is_correct_answer(answer, question["correct_answer"]):
            correct_count += 1
            earned_points += weight

    percentage = (
        int(earned_points * 100 / maximum_points + 0.5) if maximum_points else 0
    )
    return correct_count, earned_points, maximum_points, percentage


def play_quiz(
    questions_path: str | Path = DEFAULT_QUESTIONS_PATH,
    input_fn: Callable[[str], str] | None = None,
    output_fn: Callable[[str], None] | None = None,
) -> tuple[int, int, int, int]:
    if input_fn is None:
        input_fn = input
    if output_fn is None:
        output_fn = print

    questions = load_questions(questions_path)
    answers = []
    output_fn("Welcome to the quiz!")
    for number, question in enumerate(questions, start=1):
        output_fn(f"\nQuestion {number}: {question['question']}")
        for label in ("A", "B", "C", "D"):
            output_fn(f"{label}) {question['options'][label]}")

        answer = input_fn("Your answer: ")
        answers.append(answer)
        if is_correct_answer(answer, question["correct_answer"]):
            output_fn("Correct!")
        else:
            label = question["correct_answer"]
            output_fn(
                f"Not quite. The correct answer is {label}) "
                f"{question['options'][label]}."
            )

    result = calculate_weighted_score(questions, answers)
    correct_count, earned_points, maximum_points, percentage = result
    output_fn(f"\nYou answered {correct_count} out of {len(questions)} correctly.")
    output_fn(
        f"Weighted score: {earned_points} out of {maximum_points} ({percentage}%)."
    )
    return result


def main() -> int:
    try:
        play_quiz()
    except QuizDataError as error:
        print(f"Quiz data error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
