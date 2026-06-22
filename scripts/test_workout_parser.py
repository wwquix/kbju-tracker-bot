import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.services.parser_service import parse_daily_text
from backend.services.workout_parser_service import parse_workout_text


def expected_sets(*items):
    return [
        {"set_number": index, "weight": float(weight), "reps": reps}
        for index, (weight, reps) in enumerate(items, start=1)
    ]


TEST_CASES = [
    {
        "text": "жим 80x8 80x8 80x7",
        "has_workout": True,
        "exercises": [("bench_press", expected_sets((80, 8), (80, 8), (80, 7)))],
    },
    {
        "text": "жим лежа 80 на 8 8 7",
        "has_workout": True,
        "exercises": [("bench_press", expected_sets((80, 8), (80, 8), (80, 7)))],
    },
    {
        "text": "присед 100x8x3",
        "has_workout": True,
        "exercises": [("squat", expected_sets((100, 8), (100, 8), (100, 8)))],
    },
    {
        "text": "тяга верхнего 60x12 60x11 60x10",
        "has_workout": True,
        "exercises": [("lat_pulldown", expected_sets((60, 12), (60, 11), (60, 10)))],
    },
    {
        "text": "треня: жим 80x8 80x8 80x7, присед 100x8x3",
        "has_workout": True,
        "exercises": [
            ("bench_press", expected_sets((80, 8), (80, 8), (80, 7))),
            ("squat", expected_sets((100, 8), (100, 8), (100, 8))),
        ],
    },
    {
        "text": "bench press 80x8 80x8 80x7",
        "has_workout": True,
        "exercises": [("bench_press", expected_sets((80, 8), (80, 8), (80, 7)))],
    },
    {
        "text": "вес 64",
        "has_workout": False,
        "exercises": [],
    },
    {
        "text": "2300 ккал б150 ж54 у223 вес 64",
        "has_workout": False,
        "exercises": [],
    },
    {
        "text": "2700 ккал б150 ж80 у330 вес 72.4 треня: жим 80x8 80x8 80x7",
        "has_workout": True,
        "exercises": [("bench_press", expected_sets((80, 8), (80, 8), (80, 7)))],
        "daily": {"calories": 2700, "protein": 150.0, "fat": 80.0, "carbs": 330.0, "body_weight": 72.4},
    },
    {
        "text": "подтягивания 10 9 8",
        "has_workout": True,
        "exercises": [("pull_ups", expected_sets((0, 10), (0, 9), (0, 8)))],
    },
]


def assert_case(index, case):
    result = parse_workout_text(case["text"])
    print(f"Case {index}: {case['text']}")
    print(result)

    if result["has_workout"] != case["has_workout"]:
        raise AssertionError(
            f"Case {index} has_workout expected {case['has_workout']}, got {result['has_workout']}"
        )

    if len(result["exercises"]) != len(case["exercises"]):
        raise AssertionError(
            f"Case {index} exercise count expected {len(case['exercises'])}, got {len(result['exercises'])}"
        )

    for exercise, (expected_name, expected_exercise_sets) in zip(result["exercises"], case["exercises"]):
        if exercise["normalized_name"] != expected_name:
            raise AssertionError(
                f"Case {index} exercise expected {expected_name}, got {exercise['normalized_name']}"
            )
        if exercise["sets"] != expected_exercise_sets:
            raise AssertionError(
                f"Case {index} sets expected {expected_exercise_sets}, got {exercise['sets']}"
            )

    if "daily" in case:
        daily_data = parse_daily_text(case["text"])["data"]
        for key, expected_value in case["daily"].items():
            if daily_data.get(key) != expected_value:
                raise AssertionError(
                    f"Case {index} daily {key} expected {expected_value}, got {daily_data.get(key)}"
                )

    print()


def main():
    for index, case in enumerate(TEST_CASES, start=1):
        assert_case(index, case)


if __name__ == "__main__":
    main()
