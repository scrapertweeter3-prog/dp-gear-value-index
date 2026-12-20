"""gear_value_index: five-factor durability-claim grading for buy-it-for-life gear.

Public API:
    grade_claim(claim) -> (score, grade, breakdown, notes)
    audit(claims) -> report dict with summary
    render_markdown(report) -> str

Claim schema (all weights sum to 1.0):
    service_life  0.30  {"years": 20, "failure_assumption": "weekly use"}
    parts         0.25  {"available": true, "published_prices": true}
    warranty      0.20  {"coverage": "lifetime against defects",
                           "exclusions_disclosed": true}
    resale        0.15  {"retention": 0.6, "basis": "completed sold listings"}
    cost_math     0.10  {"decade_cost": 97.5, "reproducible": true}

Grades: A >= 0.85 (auditable), B >= 0.60, C >= 0.35, D < 0.35 (marketing fog).

>>> claim = {
...     "statement": "Stays in service for 20 years of weekly use",
...     "service_life": {"years": 20, "failure_assumption": "weekly use, motor brushes at year 8"},
...     "parts": {"available": True, "published_prices": True},
...     "warranty": {"coverage": "20 years against defects", "exclusions_disclosed": True},
...     "resale": {"retention": 0.55, "basis": "completed auction listings"},
...     "cost_math": {"decade_cost": 32.5, "reproducible": True},
... }
>>> score, grade, breakdown, notes = grade_claim(claim)
>>> grade
'A'
>>> round(score, 2)
1.0
>>> len(breakdown)
5
"""

from __future__ import annotations

import argparse
import json
import sys

WEIGHTS = {
    "service_life": 0.30,
    "parts": 0.25,
    "warranty": 0.20,
    "resale": 0.15,
    "cost_math": 0.10,
}
BANDS = (("A", 0.85, "auditable"), ("B", 0.60, "partial"),
         ("C", 0.35, "thin"), ("D", 0.0, "opaque"))


def _factor_service_life(f):
    if not isinstance(f, dict):
        return 0.0, "no service-life data"
    years = f.get("years")
    if not isinstance(years, (int, float)) or years <= 0:
        return 0.0, "no stated service life in years"
    base = min(1.0, years / 20.0)
    if not (f.get("failure_assumption") or "").strip():
        return min(0.5, base), "service life stated without a use/failure assumption"
    return base, ""


def _factor_parts(f):
    if not isinstance(f, dict):
        return 0.0, "no replacement-parts data"
    if not f.get("available"):
        return 0.0, "replacement parts not offered or not documented"
    if not f.get("published_prices"):
        return 0.5, "parts offered but prices not published"
    return 1.0, ""


def _factor_warranty(f):
    if not isinstance(f, dict):
        return 0.0, "no warranty wording"
    coverage = (f.get("coverage") or "").strip()
    if not coverage:
        return 0.0, "no warranty coverage stated"
    if not f.get("exclusions_disclosed"):
        return 0.5, "coverage stated but exclusions not disclosed"
    return 1.0, ""


def _factor_resale(f):
    if not isinstance(f, dict):
        return 0.0, "no resale data"
    ret = f.get("retention")
    if not isinstance(ret, (int, float)) or ret < 0:
        return 0.0, "no resale retention number"
    if not (f.get("basis") or "").strip():
        return 0.5, "retention number without a verifiable basis"
    return 1.0, ""


def _factor_cost_math(f):
    if not isinstance(f, dict):
        return 0.0, "no cost math"
    if not isinstance(f.get("decade_cost"), (int, float)):
        return 0.0, "no decade cost figure"
    if not f.get("reproducible"):
        return 0.5, "cost figure a reader cannot re-run"
    return 1.0, ""


_FACTORS = (
    ("service_life", _factor_service_life),
    ("parts", _factor_parts),
    ("warranty", _factor_warranty),
    ("resale", _factor_resale),
    ("cost_math", _factor_cost_math),
)


def grade_claim(claim):
    """Return (score, grade, breakdown, notes) for one product claim."""
    if not isinstance(claim, dict):
        raise TypeError("claim must be a dict")
    breakdown, notes = {}, []
    score = 0.0
    for name, fn in _FACTORS:
        val, note = fn(claim.get(name))
        breakdown[name] = round(val, 2)
        score += WEIGHTS[name] * val
        if note:
            notes.append(name + ": " + note)
    grade = next(g for g, floor, _label in BANDS if score >= floor)
    return round(score, 2), grade, breakdown, notes


def audit(claims):
    """Grade a list of claims; returns a report dict with a grade histogram."""
    rows, hist = [], {g: 0 for g, _f, _l in BANDS}
    for claim in claims:
        score, grade, breakdown, notes = grade_claim(claim)
        hist[grade] += 1
        rows.append({
            "statement": claim.get("statement", ""),
            "score": score,
            "grade": grade,
            "breakdown": breakdown,
            "notes": notes,
        })
    rows.sort(key=lambda r: r["score"], reverse=True)
    return {"audited": len(rows), "grades": hist, "claims": rows}


def render_markdown(report):
    """Render an audit report as a human-readable Markdown page."""
    lines = ["# Gear value audit", ""]
    lines.append("Audited %d claims." % report["audited"])
    hist = report["grades"]
    lines.append("Grades: " + ", ".join(
        "%s %d" % (g, hist[g]) for g, _f, _l in BANDS))
    for row in report["claims"]:
        lines += ["", "## %s" % (row["statement"] or "(untitled claim)"), ""]
        lines.append("Score %.2f, grade %s." % (row["score"], row["grade"]))
        lines.append("")
        lines.append("| factor | score |")
        lines.append("| --- | --- |")
        for name in WEIGHTS:
            lines.append("| %s | %.2f |" % (name, row["breakdown"][name]))
        if row["notes"]:
            lines += ["", "Notes:"] + ["- " + n for n in row["notes"]]
    return "\n".join(lines) + "\n"


def _main(argv=None):
    ap = argparse.ArgumentParser(description="Grade BIFL product claims.")
    ap.add_argument("claims_json", help="path to a JSON list of claim objects")
    ap.add_argument("--format", choices=("md", "json"), default="md")
    args = ap.parse_args(argv)
    with open(args.claims_json) as fh:
        claims = json.load(fh)
    report = audit(claims)
    if args.format == "json":
        print(json.dumps(report, indent=1))
    else:
        sys.stdout.write(render_markdown(report))


if __name__ == "__main__":
    _main()
