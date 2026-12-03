"""Tests for the everyday-wording term map (concepts.py). No model or API key needed.
Run from the project folder:   python tests/test_concepts.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from concepts import CONCEPTS, FACTOR_PATTERNS, analyze_query, normalize  # noqa: E402

results = []


def check(name, cond):
    results.append(cond)
    print(("PASS  " if cond else "FAIL  ") + name)


def names(q):
    return analyze_query(q)["concepts"]


SETBACK = "Setback / margin (open space around the building)"

# everyday wording reaches the regulatory concept
check("'edge of my land' is understood as setback / margin", SETBACK in names("Can I build right up to the edge of my land?"))
check("setback question adds the word 'margin' to the search", "margin" in analyze_query("How close can I build to my neighbour?")["expanded"])
check("'how much of my land' is understood as ground coverage", "Ground coverage" in names("How much of my land can I cover with construction?"))
check("'add a floor' is understood as building height", "Building height" in names("Can I add a floor to my house?"))
check("'garage' is understood as parking", "Parking" in names("Can I build a garage next to my house?"))

# spelling mistakes are snapped to known words
check("misspelt 'boundry' is corrected to 'boundary'", "boundary" in normalize("how far from the boundry"))
check("misspelt word still finds the concept", SETBACK in names("how far from the boundry can I build"))
check("short words are never 'corrected'", normalize("can i add fsi") == "can i add fsi")

# questions outside the map are left alone
off = analyze_query("What is the income tax rate for salaried employees?")
check("unrelated question finds no concept", off["concepts"] == [])
check("unrelated question is searched unchanged", off["expanded"] == "What is the income tax rate for salaried employees?")

# missing details: asks for what is missing, not for what the user already gave
q = analyze_query("How far from the road must my house be?")
check("road question without numbers asks for road width", "road width" in q["missing_details"])
given = analyze_query("My plot is 200 sq m on a 12 m wide road. How far from the road must my house be?")
check("plot size given -> not asked again", "plot size" not in given["missing_details"])
check("road width given -> not asked again", "road width" not in given["missing_details"])

# the map itself stays well-formed
check("every concept has triggers, terms, a definition and known factors",
      all(c["triggers"] and c["terms"] and c["definition"] and all(f in FACTOR_PATTERNS for f in c["factors"])
          for c in CONCEPTS))
check("no trigger phrase is listed twice inside one concept",
      all(len(c["triggers"]) == len(set(c["triggers"])) for c in CONCEPTS))

failed = results.count(False)


def test_all_checks_pass():
    """Lets pytest run this file: every check above must have passed."""
    assert failed == 0, f"{failed} check(s) failed"


if __name__ == "__main__":
    print(f"\n{len(results) - failed}/{len(results)} passed")
    sys.exit(1 if failed else 0)
