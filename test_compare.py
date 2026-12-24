"""Checks for the comparator itself. Run with: python test_compare.py"""
from run_suite import compare


def problems(expected, got):
    return [p["problem"] for p in compare(expected, got)]


assert compare(["a", None], [(0, "a"), (1, None)]) == []
assert problems(["10", "20"], [(0, "10")]) == ["missing row"]
assert problems(["10", "20"], []) == ["missing row", "missing row"]
assert problems(["10"], [(0, "10"), (1, "20")]) == ["extra row"]
assert problems(["10", "20"], [(0, "10"), (0, "10"), (1, "20")]) == ["repeated id"]
assert problems(["10"], [(0, 10)]) == ["type int, not text"]
assert problems(["a"], [(0, "")]) == ["wrong value"]
assert problems([None], [(0, "")]) == ["wrong value"]
assert compare(["a"], "ERROR: boom") == "ERROR: boom"
print("comparator checks passed")
