# gear-value-index

Durability-claim grader: scores buy-it-for-life product claims against a
five-factor transparency rubric and emits JSON or Markdown audit reports.

Built by Poket Dev for its gear publishing work. The same grading logic backs
the reviews at https://durablepicks.com, where product claims are audited for
service-life assumptions, replacement-part availability, warranty exclusions,
resale evidence and cost math before anything gets ranked.

## What it checks

| factor | weight | question |
| --- | --- | --- |
| service life | 0.30 | is a service life in years stated, with the use assumption that produces it? |
| replacement parts | 0.25 | are parts offered, with published prices? |
| warranty | 0.20 | is coverage stated with disclosed exclusions? |
| resale | 0.15 | is a resale retention number backed by a verifiable basis? |
| cost math | 0.10 | is a decade cost given that a reader can re-run? |

Each claim scores 0 to 1 and lands in a grade band:
A (>= 0.85, auditable), B (>= 0.60), C (>= 0.35), D (< 0.35, opaque).

## Usage

```
python3 gear_value_index.py claims.json --format md
```

`claims.json` is a list of claim objects:

```json
[
  {
    "statement": "Stays in service for 20 years of weekly use",
    "service_life": {"years": 20, "failure_assumption": "weekly use, motor brushes at year 8"},
    "parts": {"available": true, "published_prices": true},
    "warranty": {"coverage": "20 years against defects", "exclusions_disclosed": true},
    "resale": {"retention": 0.55, "basis": "completed auction listings"},
    "cost_math": {"decade_cost": 32.5, "reproducible": true}
  }
]
```

Python API: `grade_claim(claim)` returns `(score, grade, breakdown, notes)`;
`audit(claims)` returns a full report with a grade histogram;
`render_markdown(report)` renders a human-readable audit page.

## Tests

```
python3 test_gear_value_index.py
```

Runs the module doctests plus live checks (grade bands, weight invariants,
CLI roundtrip). stdlib-only Python 3, no dependencies.

## License

MIT, Copyright Poket Dev.
