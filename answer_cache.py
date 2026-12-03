"""Remembers recent AI answers so a repeated question (for example a click on an example button) is served
instantly, without another model call and without using up the demo's hourly AI limit.

Only results that went through the AI step are stored, and only when that step finished cleanly
("answered" after the code checks and second opinion, or a deliberate "insufficient" refusal).
Errors, withheld answers and evidence-only results are never stored, so a temporary API problem is retried.
"""
import re
import threading
import time
from collections import OrderedDict

CACHEABLE = {"answered", "insufficient"}


def normalize_question(question):
    """Same question, different spacing, case or punctuation -> same key."""
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", question.lower())).strip()


class AnswerCache:
    def __init__(self, max_items=200, ttl_seconds=6 * 3600, clock=time.time):
        self.max_items = max_items
        self.ttl = ttl_seconds
        self.clock = clock
        self._items = OrderedDict()
        self._lock = threading.Lock()

    def get(self, question):
        key = normalize_question(question)
        with self._lock:
            item = self._items.get(key)
            if item is None:
                return None
            stored_at, result = item
            if self.clock() - stored_at > self.ttl:
                del self._items[key]
                return None
            self._items.move_to_end(key)
            return result

    def put(self, question, result):
        """Store a result that came from the AI step. Returns True if it was stored."""
        if not result or result.get("status") not in CACHEABLE:
            return False
        key = normalize_question(question)
        if not key:
            return False
        with self._lock:
            self._items[key] = (self.clock(), result)
            self._items.move_to_end(key)
            while len(self._items) > self.max_items:
                self._items.popitem(last=False)
        return True

    def __len__(self):
        return len(self._items)
