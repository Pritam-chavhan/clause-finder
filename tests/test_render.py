"""Tests for the answer page builder (render.py) on invented results. No model or API key needed.
Run from the project folder:   python tests/test_render.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from render import DISCLAIMER, source_info, to_markdown  # noqa: E402

SOURCES = str(ROOT / "sources.json")
results = []


def check(name, cond):
    results.append(cond)
    print(("PASS  " if cond else "FAIL  ") + name)


def clause(no="6.7.2", text="Rear and side margins shall be 3.0 mts for plots up to 100 sq.mt.", page=34, page_end=None,
           source="part_ii_planning.pdf", n_passages=1):
    return {"source": source, "clause_no": no, "title": "Rear & Other Side Margins", "text": text, "context": text,
            "page": page, "page_end": page_end or page, "n_passages": n_passages}


NO_INFO = {"concepts": [], "definitions": [], "terms": [], "missing_details": []}


def page(status="evidence_only", results_=None, info=None, **extra):
    res = {"question": "q", "info": info or NO_INFO, "results": results_ or [clause()], "status": status,
           "reason": "", "answer": None, "problems": []}
    res.update(extra)
    return to_markdown(res, sources_path=SOURCES)


# where each clause comes from
check("a known document is shown with its full title", "Planning Regulation" in page())
check("an unknown document falls back to its file name", "`other.pdf`" in page(results_=[clause(source="other.pdf")]))
check("source lookup ignores case", source_info("PART_II_PLANNING.PDF", [{"match": ["part_ii_planning"]}]) is not None)
check("a clause on one page says 'page 34'", "page 34" in page() and "pages 34" not in page())
check("a clause spanning two pages says 'pages 34-35'", "pages 34-35" in page(results_=[clause(page_end=35)]))

# the original text is shown, but long clauses are cut
long_text = "word " * 400
md = page(results_=[clause(text=long_text)])
check("a long clause is cut at 1500 characters and marked with …", "…" in md and long_text[:1500] in md and long_text not in md)
check("joined passages are labelled as joined", "passages from this clause, joined" in page(results_=[clause(n_passages=2)]))

# every status gets its own clear heading
md = page("unverified", problems=["number 6 not in clause 6.7.2"])
check("withheld answer lists the failed checks", "answer withheld" in md and "number 6 not in clause 6.7.2" in md)
md = page("insufficient", reason="Off topic.")
check("refusal shows the reason", "Not enough verified information" in md and "Off topic." in md)
check("model failure says the AI step failed", "AI explanation unavailable" in page("llm_error", problems=["quota"]))

ANSWER = {"direct_answer": "No.", "simple_explanation": "Leave 3.0 mts at the rear.",
          "evidence": [{"clause": "6.7.2", "quote": "Rear and side margins shall be 3.0 mts"}],
          "by_clause": [{"clause": "6.7.2", "says": "Sets the rear margin."}], "check_next": ["your plot area"]}
md = page("answered", answer=ANSWER)
check("an answer is labelled AI-generated", "AI-generated" in md)
check("an answer lists the clauses it used", "Clauses used: 6.7.2" in md)
check("the AI answer appears before the original text",
      md.index("Plain-language answer") < md.index("Original regulation text"))

# what the system understood
info = {"concepts": ["Setback"], "definitions": [("Setback", "Open space around a building.")], "terms": ["margin"],
        "missing_details": ["plot size"]}
md = page(info=info)
check("the general explanation is marked as not from the regulation", "not from the regulation" in md)
check("missing details are listed", "plot size" in md)

check("the disclaimer is on every page",
      all(DISCLAIMER in page(s, answer=ANSWER) for s in ("answered", "insufficient", "evidence_only", "llm_error", "unverified")))
md = to_markdown({"question": "q", "info": NO_INFO, "results": [clause()], "status": "evidence_only", "reason": "",
                  "answer": None, "problems": []}, sources_path="no_such_file.json")
check("a missing sources file does not crash the page; it falls back to the file name", "`part_ii_planning.pdf`" in md)

failed = results.count(False)


def test_all_checks_pass():
    """Lets pytest run this file: every check above must have passed."""
    assert failed == 0, f"{failed} check(s) failed"


if __name__ == "__main__":
    print(f"\n{len(results) - failed}/{len(results)} passed")
    sys.exit(1 if failed else 0)
