import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.services.progression_service import recommend_next_for_exercise


SETTINGS = {
    "exercise_name": "Жим лёжа",
    "normalized_name": "bench_press",
    "target_sets": 3,
    "min_reps": 8,
    "max_reps": 12,
    "weight_step": 2.5,
}


def sets(*items):
    return [
        {"set_number": index, "weight": weight, "reps": reps}
        for index, (weight, reps) in enumerate(items, start=1)
    ]


TEST_CASES = [
    {
        "name": "below minimum reps",
        "sets": sets((50, 8), (50, 8), (50, 7)),
        "expected_weight": 50,
        "target_contains": "8/8/8",
        "reason_contains": "below the minimum",
    },
    {
        "name": "within range add reps",
        "sets": sets((50, 10), (50, 9), (50, 8)),
        "expected_weight": 50,
        "target_contains": "10/9/9",
        "reason_contains": "add reps",
    },
    {
        "name": "all max reps",
        "sets": sets((50, 12), (50, 12), (50, 12)),
        "expected_weight": 52.5,
        "reason_contains": "upper rep target",
    },
    {
        "name": "exceeds max reps",
        "sets": sets((50, 13), (50, 12), (50, 12)),
        "expected_weight": 52.5,
        "reason_contains": "upper rep target",
    },
    {
        "name": "not enough sets",
        "sets": sets((50, 12), (50, 12)),
        "expected_weight": 50,
        "reason_contains": "Not enough target sets",
    },
    {
        "name": "bodyweight pull-ups",
        "settings": {
            "exercise_name": "Подтягивания",
            "normalized_name": "pull_ups",
            "target_sets": 3,
            "min_reps": 8,
            "max_reps": 12,
            "weight_step": 2.5,
        },
        "sets": sets((0, 10), (0, 9), (0, 8)),
        "expected_weight": 0,
        "reason_contains": "Bodyweight",
    },
    {
        "name": "bad technique",
        "sets": [
            {"set_number": 1, "weight": 50, "reps": 12, "technique": "bad"},
            {"set_number": 2, "weight": 50, "reps": 12},
            {"set_number": 3, "weight": 50, "reps": 12},
        ],
        "expected_weight": 50,
        "reason_contains": "Technique",
    },
]


def main():
    for case in TEST_CASES:
        settings = case.get("settings", SETTINGS)
        result = recommend_next_for_exercise(settings, case["sets"])
        print(case["name"])
        print(result)
        if result["recommended_weight"] != case["expected_weight"]:
            raise AssertionError(
                f"{case['name']}: expected weight {case['expected_weight']}, got {result['recommended_weight']}"
            )
        if case.get("target_contains") and case["target_contains"] not in result["target_reps_text"]:
            raise AssertionError(
                f"{case['name']}: target should contain {case['target_contains']!r}, got {result['target_reps_text']!r}"
            )
        if case["reason_contains"].lower() not in result["reason"].lower():
            raise AssertionError(
                f"{case['name']}: reason should contain {case['reason_contains']!r}, got {result['reason']!r}"
            )
        print()


if __name__ == "__main__":
    main()
