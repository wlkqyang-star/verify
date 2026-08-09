# Proof Contract Reference

## Bundle sections

| Section | Purpose | Minimum useful evidence |
|---|---|---|
| `subject` | Identifies what was evaluated | Name and version; artifact digest when available |
| `result` | States the decision and atomic claims | Each verified claim links to evidence or tests |
| `evidence` | Preserves receipts and sources | Stable ID, description, capture time, location, digest, size |
| `tests` | Records executable checks | Status, mandatory flag, timestamps, receipt links, oracle basis |
| `constraints` | Declares limits and boundaries | Satisfied, violated, or unknown with evidence links |
| `confidence` | Reports justified certainty | Coverage counts, factors, rationale, optional calibrated score |
| `trace` | Preserves ordered provenance | Actor, action, time, input/output references, hash chain |
| `limitations` | Exposes known gaps | Concrete scope or evidence gaps |
| `integrity` | Freezes canonical content | Seal time and bundle SHA-256 |

## Confidence ranges

| Level | Score range | Interpretation |
|---|---:|---|
| `insufficient` | 0.00–0.29 | Evidence cannot support the requested decision |
| `low` | 0.30–0.59 | Partial coverage or weak independence |
| `medium` | 0.60–0.84 | Strong scoped evidence with named limitations |
| `high` | 0.85–1.00 | Complete coverage, independent oracle, no known limitations |

A numeric score is optional. If supplied, it must fall inside the declared level’s range. Coverage values are recomputed by the validator.

## Reference rules

- Use lowercase kebab-case identifiers with type prefixes.
- Claims may reference `evidence-`, `test-`, and `constraint-` identifiers.
- Tests and constraints may reference `evidence-` identifiers.
- Trace input/output references may point to any declared identifier.
- Local evidence paths must be relative to the verification root. Absolute paths, parent traversal, missing files, and symlink escapes are invalid.
- External evidence must carry a caller-supplied digest and size before a passing seal.

## Integrity algorithm

Canonical JSON is UTF-8, key-sorted, compact JSON with non-ASCII characters preserved and non-finite numbers rejected.

For each trace event, compute SHA-256 over the canonical event with `event_hash` omitted. The first `previous_hash` is `null`; every later event points to the preceding event hash.

Compute the bundle hash over canonical JSON with `integrity.bundle_hash` omitted. The validator recomputes local evidence, event, and bundle hashes.

## Security boundary

Validation never runs a command embedded in the bundle. A valid bundle proves that declared bytes, links, coverage, and decision rules agree. It does not authenticate an external source, detect a coordinated falsehood, or replace domain-specific review. Add signatures, trusted timestamps, transparency logs, or reproducible external tests when identity and source authenticity matter.
