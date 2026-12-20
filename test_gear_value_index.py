"""Live checks for gear_value_index: doctests, grade bands, weight invariants,
CLI markdown roundtrip. stdlib-only, python3 test_gear_value_index.py"""

import doctest
import json
import subprocess
import sys
import tempfile
import os

import gear_value_index as gvi

FAIL = []

# 1. module doctests
r = doctest.testmod(gvi, verbose=False)
print("doctests:", r)
if r.failed:
    FAIL.append("doctests failed")

# 2. grade bands land where the constants say
full = {
    "statement": "x",
    "service_life": {"years": 25, "failure_assumption": "daily shop use"},
    "parts": {"available": True, "published_prices": True},
    "warranty": {"coverage": "lifetime, excludes abuse", "exclusions_disclosed": True},
    "resale": {"retention": 0.7, "basis": "completed sold listings"},
    "cost_math": {"decade_cost": 40.0, "reproducible": True},
}
for expect, edit in (
    ("A", {}),
    ("B", {"resale": None,
           "cost_math": {"decade_cost": 40.0, "reproducible": False}}),
    ("C", {"resale": None, "cost_math": None,
           "warranty": {"coverage": "lifetime, excludes abuse",
                        "exclusions_disclosed": False},
           "parts": {"available": True, "published_prices": False}}),
    ("D", {"service_life": None, "parts": None, "warranty": None,
           "resale": None, "cost_math": None}),
):
    claim = dict(full)
    for k, v in edit.items():
        if v is None:
            claim.pop(k, None)
        else:
            claim[k] = v
    score, grade, breakdown, notes = gvi.grade_claim(claim)
    print("band", expect, "->", grade, score)
    if grade != expect:
        FAIL.append("band %s expected, got %s (score %s)" % (expect, grade, score))

# 3. weight invariant: perfect claim sums to 1.0, weights table sums to 1.0
score, grade, breakdown, notes = gvi.grade_claim(full)
if abs(score - 1.0) > 1e-9:
    FAIL.append("full claim score %s != 1.0" % score)
if abs(sum(gvi.WEIGHTS.values()) - 1.0) > 1e-9:
    FAIL.append("WEIGHTS table does not sum to 1.0")

# 4. audit + markdown roundtrip on a mixed batch
claims = [full,
          {"statement": "built like a tank", "parts": {"available": True,
           "published_prices": True}},
          {"statement": "warrantied forever",
           "service_life": {"years": 10, "failure_assumption": "weekends"},
           "warranty": {"coverage": "10 years", "exclusions_disclosed": False},
           "cost_math": {"decade_cost": 90.0, "reproducible": False}}]
report = gvi.audit(claims)
assert report["audited"] == 3
assert sum(report["grades"].values()) == 3
md = gvi.render_markdown(report)
assert "Gear value audit" in md and "Score" in md
print("audit ok:", report["grades"])

# 5. CLI roundtrip: claims.json -> md file
with tempfile.TemporaryDirectory() as d:
    cj = os.path.join(d, "claims.json")
    json.dump(claims, open(cj, "w"))
    out = os.path.join(d, "audit.md")
    subprocess.run([sys.executable, os.path.join(os.path.dirname(
        gvi.__file__), "gear_value_index.py"), cj, "--format", "md"],
        stdout=open(out, "w"), check=True)
    body = open(out).read()
    assert "built like a tank" in body, "CLI md lost a claim"
print("CLI roundtrip ok")

if FAIL:
    print("FAILURES:", FAIL)
    sys.exit(1)
print("ALL PASS")
