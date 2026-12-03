"""Tests for the answer cache used by the web demo. No model or API key needed.
Run from the project folder:   python tests/test_answer_cache.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from answer_cache import AnswerCache, normalize_question  # noqa: E402

results = []


def check(name, cond):
    results.append(cond)
    print(("PASS  " if cond else "FAIL  ") + name)


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


ANSWERED = {"status": "answered", "answer": {"direct_answer": "No."}}
REFUSED = {"status": "insufficient", "answer": None}

clock = Clock()
cache = AnswerCache(max_items=2, ttl_seconds=60, clock=clock)

check("same question with different case, spacing and punctuation gives the same key",
      normalize_question("Can I add a FLOOR?") == normalize_question("  can i add a floor "))
check("an empty cache returns nothing", cache.get("Can I add a floor?") is None)

check("a checked answer is stored", cache.put("Can I add a floor?", ANSWERED))
check("the same question is served from the cache", cache.get("can i add a floor") is ANSWERED)
check("a deliberate refusal is stored too", cache.put("What is the income tax rate?", REFUSED))

for status in ("llm_error", "unverified", "evidence_only"):
    check(f"a result with status '{status}' is never stored", not cache.put(f"question {status}", {"status": status}))
check("an empty result is never stored", not cache.put("anything", None))
check("a question with no words is never stored", not cache.put("???", ANSWERED))

clock.now += 61
check("an old answer expires after the time limit", cache.get("Can I add a floor?") is None)

small = AnswerCache(max_items=2, ttl_seconds=60, clock=Clock())
small.put("first question", ANSWERED)
small.put("second question", ANSWERED)
small.get("first question")  # used recently, so it should be kept
small.put("third question", ANSWERED)
check("when full, the least recently used answer is dropped",
      small.get("second question") is None and small.get("first question") is ANSWERED and len(small) == 2)

failed = results.count(False)


def test_all_checks_pass():
    """Lets pytest run this file: every check above must have passed."""
    assert failed == 0, f"{failed} check(s) failed"


if __name__ == "__main__":
    print(f"\n{len(results) - failed}/{len(results)} passed")
    sys.exit(1 if failed else 0)
