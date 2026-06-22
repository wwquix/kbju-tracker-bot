import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend.services.parser_service import parse_daily_text


TEST_CASES = [
    {
        "text": "замени сегодня кбжу на калории 1500 белки 150 жиры 55 угли 250",
        "expected": {"calories": 1500, "protein": 150.0, "fat": 55.0, "carbs": 250.0, "notes": None},
        "is_full_kbju": True,
        "is_update_intent": True,
        "errors": [],
    },
    {
        "text": "замени кбжу на 1550 калорий, 160 белка, 60гр жира, 174 углеводов",
        "expected": {"calories": 1550, "protein": 160.0, "fat": 60.0, "carbs": 174.0, "notes": None},
        "is_full_kbju": True,
        "is_update_intent": True,
        "errors": [],
    },
    {
        "text": "сегодня кбжу: 2200 калорий, 160белка 60жира 210 углеводов",
        "expected": {"calories": 2200, "protein": 160.0, "fat": 60.0, "carbs": 210.0, "notes": None},
        "is_full_kbju": True,
        "errors": [],
    },
    {
        "text": "1500 ккал б150 ж55 у250",
        "expected": {"calories": 1500, "protein": 150.0, "fat": 55.0, "carbs": 250.0},
        "is_full_kbju": True,
        "errors": [],
    },
    {
        "text": "кбжу 2600/140/70/310, вес 72,1",
        "expected": {
            "calories": 2600,
            "protein": 140.0,
            "fat": 70.0,
            "carbs": 310.0,
            "body_weight": 72.1,
        },
        "is_full_kbju": True,
        "errors": [],
    },
    {
        "text": "вес 63",
        "expected": {
            "body_weight": 63.0,
            "calories": None,
            "protein": None,
            "fat": None,
            "carbs": None,
        },
        "is_full_kbju": False,
        "errors": [],
    },
    {
        "text": "сон 7.5 настроение норм",
        "expected": {
            "sleep_hours": 7.5,
            "mood": "норм",
            "calories": None,
            "protein": None,
            "fat": None,
            "carbs": None,
        },
        "is_full_kbju": False,
        "errors": [],
    },
    {
        "text": "сегодня гулял и нормально ел",
        "expected": {
            "calories": None,
            "protein": None,
            "fat": None,
            "carbs": None,
            "body_weight": None,
            "sleep_hours": None,
            "mood": None,
        },
        "is_full_kbju": False,
        "errors": [],
    },
    {
        "text": "замени кбжу на калории 1500 белки 150",
        "expected": {"calories": 1500, "protein": 150.0, "fat": None, "carbs": None},
        "is_full_kbju": False,
        "is_update_intent": True,
        "errors": ["incomplete_kbju"],
    },
    {
        "text": "сегодня 2200 калорий 160 белка 60 жира 210 углеводов вес 63",
        "expected": {
            "calories": 2200,
            "protein": 160.0,
            "fat": 60.0,
            "carbs": 210.0,
            "body_weight": 63.0,
        },
        "is_full_kbju": True,
        "errors": [],
    },
    {
        "text": "2700 ккал б150 ж80 у330 вес 72.4 день норм",
        "expected": {
            "calories": 2700,
            "protein": 150.0,
            "fat": 80.0,
            "carbs": 330.0,
            "body_weight": 72.4,
            "notes": "день норм",
        },
        "is_full_kbju": True,
        "errors": [],
    },
    {
        "text": "сегодня 2800 калорий, белка 155, жиров 85, углей 340",
        "expected": {"calories": 2800, "protein": 155.0, "fat": 85.0, "carbs": 340.0},
        "is_full_kbju": True,
        "errors": [],
    },
    {
        "text": "2500 kcal, P170 F80 C260, weight 82.4",
        "expected": {
            "calories": 2500,
            "protein": 170.0,
            "fat": 80.0,
            "carbs": 260.0,
            "body_weight": 82.4,
        },
        "is_full_kbju": True,
        "errors": [],
    },
]


def assert_case(index, case):
    result = parse_daily_text(case["text"])
    data = result["data"]

    print(f"Case {index}: {case['text']}")
    print(result)

    for key, expected_value in case["expected"].items():
        actual_value = data.get(key)
        if actual_value != expected_value:
            raise AssertionError(
                f"Case {index} failed for {key}: expected {expected_value!r}, got {actual_value!r}"
            )

    for key in ("is_full_kbju", "is_update_intent", "errors"):
        if key in case and result[key] != case[key]:
            raise AssertionError(
                f"Case {index} failed for {key}: expected {case[key]!r}, got {result[key]!r}"
            )

    print()


def main():
    for index, case in enumerate(TEST_CASES, start=1):
        assert_case(index, case)


if __name__ == "__main__":
    main()
