import random
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from stage_two.quiz_loader import Question, QuizDataError, load_questions


BASE_WEIGHTS = {"easy": 1, "medium": 2, "hard": 3}
ANSWER_LABELS = {"A", "B", "C", "D"}
MINIMUM_QUESTIONS = 5
SLOW_ANSWER_SECONDS = 10
DEFAULT_QUESTIONS_PATH = Path(__file__).resolve().parent.parent / "quiz_questions.json"


@dataclass(frozen=True)
class QuestionResult:
    question: Question
    correct: bool
    elapsed_seconds: float
    weight: int


@dataclass(frozen=True)
class RoundSummary:
    results: tuple[QuestionResult, ...]
    average_time: float
    correct_count: int
    earned_points: int
    maximum_points: int
    percentage: int


def is_correct_answer(answer: str, correct_answer: str) -> bool:
    normalized_answer = answer.strip().upper()
    normalized_correct = correct_answer.strip().upper()
    return normalized_answer in ANSWER_LABELS and normalized_answer == normalized_correct


def next_round_weight(
    question: Question, previous_result: QuestionResult | None
) -> int:
    base_weight = BASE_WEIGHTS[question["difficulty"]]
    if previous_result is None:
        return base_weight
    if not previous_result.correct or previous_result.elapsed_seconds >= SLOW_ANSWER_SECONDS:
        return base_weight + 1
    return base_weight


def summarize_round(results: Sequence[QuestionResult]) -> RoundSummary:
    if not results:
        raise ValueError("A round must contain at least one answered question.")

    correct_count = sum(result.correct for result in results)
    earned_points = sum(result.weight for result in results if result.correct)
    maximum_points = sum(result.weight for result in results)
    average_time = sum(result.elapsed_seconds for result in results) / len(results)
    percentage = int(earned_points * 100 / maximum_points + 0.5)
    return RoundSummary(
        results=tuple(results),
        average_time=average_time,
        correct_count=correct_count,
        earned_points=earned_points,
        maximum_points=maximum_points,
        percentage=percentage,
    )


def select_next_pool(
    questions: Sequence[Question], summary: RoundSummary
) -> list[Question]:
    eligible_ids = {
        id(result.question)
        for result in summary.results
        if result.correct and result.elapsed_seconds < summary.average_time
    }
    retired_ids = set()
    for result in summary.results:
        question_id = id(result.question)
        if (
            question_id in eligible_ids
            and question_id not in retired_ids
            and len(questions) - len(retired_ids) - 1 >= MINIMUM_QUESTIONS
        ):
            retired_ids.add(question_id)

    return [question for question in questions if id(question) not in retired_ids]


def run_round(
    questions: Sequence[Question],
    input_fn: Callable[[str], str] | None = None,
    output_fn: Callable[[str], None] | None = None,
    clock: Callable[[], float] = time.monotonic,
    shuffle_fn: Callable[[list[Question]], None] = random.shuffle,
    weights: Mapping[int, int] | None = None,
) -> RoundSummary:
    if len(questions) < MINIMUM_QUESTIONS:
        raise ValueError(f"A round must contain at least {MINIMUM_QUESTIONS} questions.")
    if input_fn is None:
        input_fn = input
    if output_fn is None:
        output_fn = print

    ordered_questions = list(questions)
    shuffle_fn(ordered_questions)
    results = []
    for number, question in enumerate(ordered_questions, start=1):
        weight = (
            weights[id(question)]
            if weights is not None
            else BASE_WEIGHTS[question["difficulty"]]
        )
        output_fn(f"\nQuestion {number}: {question['question']} ({weight} point(s))")
        for label in ("A", "B", "C", "D"):
            output_fn(f"{label}) {question['options'][label]}")

        started_at = clock()
        answer = input_fn("Your answer: ")
        elapsed_seconds = max(0.0, clock() - started_at)
        correct = is_correct_answer(answer, question["correct_answer"])
        results.append(QuestionResult(question, correct, elapsed_seconds, weight))
        if correct:
            output_fn("Correct!")
        else:
            label = question["correct_answer"]
            output_fn(
                f"Not quite. The correct answer is {label}) "
                f"{question['options'][label]}."
            )

    summary = summarize_round(results)
    output_fn(
        f"Round score: {summary.correct_count} correct; "
        f"{summary.earned_points} out of {summary.maximum_points} "
        f"({summary.percentage}%)."
    )
    output_fn(f"Average response time: {summary.average_time:.2f} seconds.")
    return summary


def play_game(
    questions_path: str | Path = DEFAULT_QUESTIONS_PATH,
    input_fn: Callable[[str], str] | None = None,
    output_fn: Callable[[str], None] | None = None,
    clock: Callable[[], float] = time.monotonic,
    shuffle_fn: Callable[[list[Question]], None] = random.shuffle,
) -> list[RoundSummary]:
    if input_fn is None:
        input_fn = input
    if output_fn is None:
        output_fn = print

    pool = load_questions(questions_path)
    summaries = []
    previous_results: dict[int, QuestionResult] = {}
    round_number = 1

    while True:
        output_fn(f"\nRound {round_number}")
        weights = {
            id(question): next_round_weight(
                question, previous_results.get(id(question))
            )
            for question in pool
        }
        summary = run_round(
            pool,
            input_fn=input_fn,
            output_fn=output_fn,
            clock=clock,
            shuffle_fn=shuffle_fn,
            weights=weights,
        )
        summaries.append(summary)
        pool = select_next_pool(pool, summary)
        previous_results = {
            id(result.question): result for result in summary.results
        }

        while True:
            replay = input_fn("Play again? (yes/no): ").strip().lower()
            if replay in {"y", "yes"}:
                round_number += 1
                break
            if replay in {"n", "no"}:
                return summaries
            output_fn("Please answer yes or no.")


def main() -> int:
    try:
        play_game()
    except QuizDataError as error:
        print(f"Quiz data error: {error}", file=sys.stderr)
        return 1
    return 0
