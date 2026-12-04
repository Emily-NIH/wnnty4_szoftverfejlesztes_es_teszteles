import json
from pathlib import Path

import pytest

from stage_three.quiz_engine import (
    QuestionResult,
    next_round_weight,
    play_game,
    run_round,
    select_next_pool,
    summarize_round,
)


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


def make_result(question, correct, elapsed_seconds, weight=1):
    return QuestionResult(question, correct, elapsed_seconds, weight)


def test_round_summary_includes_incorrect_answers_in_average():
    questions = [make_question(i) for i in range(3)]
    results = [
        make_result(questions[0], True, 1, 1),
        make_result(questions[1], False, 3, 2),
        make_result(questions[2], True, 2, 3),
    ]

    summary = summarize_round(results)

    assert summary.average_time == 2
    assert summary.correct_count == 2
    assert summary.earned_points == 4
    assert summary.maximum_points == 6
    assert summary.percentage == 67


@pytest.mark.parametrize(
    ("previous_result", "expected_weight"),
    [
        (None, 1),
        (make_result(make_question(1), False, 1), 2),
        (make_result(make_question(1), False, 10), 2),
        (make_result(make_question(1), True, 10), 2),
        (make_result(make_question(1), True, 9.99), 1),
    ],
)
def test_next_round_weight_increases_once_for_miss_or_slow_answer(
    previous_result, expected_weight
):
    assert next_round_weight(make_question(1), previous_result) == expected_weight


def test_select_next_pool_retires_only_fast_correct_questions_and_keeps_five():
    questions = [make_question(i) for i in range(7)]
    elapsed = [1, 2, 3, 4, 5, 6, 7]
    results = [
        make_result(question, index != 0, elapsed[index])
        for index, question in enumerate(questions)
    ]
    summary = summarize_round(results)

    next_pool = select_next_pool(questions, summary)

    assert [question["question"] for question in next_pool] == [
        "Question 0?",
        "Question 3?",
        "Question 4?",
        "Question 5?",
        "Question 6?",
    ]


def test_run_round_shuffles_questions_and_records_elapsed_time():
    questions = [make_question(i) for i in range(5)]
    output = []
    answers = iter(["B", "X", "B", "B", "B"])
    clock_values = iter([0, 1, 2, 12, 14, 15, 16, 17, 18, 19])

    summary = run_round(
        questions,
        input_fn=lambda _: next(answers),
        output_fn=output.append,
        clock=lambda: next(clock_values),
        shuffle_fn=lambda items: items.reverse(),
    )

    assert [result.question["question"] for result in summary.results] == [
        "Question 4?",
        "Question 3?",
        "Question 2?",
        "Question 1?",
        "Question 0?",
    ]
    assert [result.elapsed_seconds for result in summary.results] == [1, 10, 1, 1, 1]
    assert [result.correct for result in summary.results] == [
        True,
        False,
        True,
        True,
        True,
    ]
    assert summary.average_time == 2.8
    assert "Round score:" in "\n".join(output)


def test_play_game_replays_with_a_new_shuffle_and_then_exits(tmp_path: Path):
    path = tmp_path / "questions.json"
    questions = [make_question(i) for i in range(5)]
    path.write_text(json.dumps({"questions": questions}), encoding="utf-8")
    responses = iter(["B"] * 5 + ["yes"] + ["B"] * 5 + ["no"])
    clock_values = iter([value for _ in range(10) for value in (0, 1)])
    shuffled_orders = []

    def reverse_and_record(items):
        items.reverse()
        shuffled_orders.append([question["question"] for question in items])

    summaries = play_game(
        path,
        input_fn=lambda _: next(responses),
        output_fn=lambda _: None,
        clock=lambda: next(clock_values),
        shuffle_fn=reverse_and_record,
    )

    assert len(summaries) == 2
    assert len(shuffled_orders) == 2
    assert shuffled_orders[0] == list(reversed([q["question"] for q in questions]))
    assert shuffled_orders[1] == shuffled_orders[0]


def test_play_game_uses_previous_miss_and_slow_time_for_next_round_weight(tmp_path):
    path = tmp_path / "questions.json"
    questions = [make_question(i) for i in range(5)]
    path.write_text(json.dumps({"questions": questions}), encoding="utf-8")
    responses = iter(["X"] + ["B"] * 4 + ["yes"] + ["B"] * 5 + ["no"])
    clock_values = iter(
        [0, 10, 20, 21, 30, 31, 40, 41, 50, 51]
        + [value for start in range(60, 70, 2) for value in (start, start + 1)]
    )
    output = []

    summaries = play_game(
        path,
        input_fn=lambda _: next(responses),
        output_fn=output.append,
        clock=lambda: next(clock_values),
        shuffle_fn=lambda items: items.reverse(),
    )

    assert len(summaries) == 2
    assert summaries[1].results[0].weight == 2
    assert "Question 1: Question 4? (2 point(s))" in "\n".join(output)
