# Open Verify Proof Bundle Specification 1.0

## 1. Status and scope

This document defines the semantic contract for Open Verify proof bundles. The JSON structure is normatively described by `schema/open-verify-proof-v1.schema.json`. Where the schema cannot express reference integrity, path containment, content hashing, cross-field coverage, or decision consistency, this document and the reference CLI define the required behavior.

The keywords MUST, MUST NOT, REQUIRED, SHOULD, SHOULD NOT, and MAY are normative.

## 2. Core invariant

A published output consists of:

`result + evidence + tests + constraints + confidence + traceability`

Removing any component produces an incomplete proof bundle. A bundle validates integrity and declared relationships; it does not guarantee that an external source is honest.

## 3. Top-level fields

| Field | Requirement |
|---|---|
| `schema_version` | MUST equal `1.0` |
| `subject` | MUST identify the evaluated object by name and version |
| `result` | MUST contain a decision, summary, and atomic claims |
| `evidence` | MUST be an array of content-addressable receipts or sources |
| `tests` | MUST record test status, mandatory flag, time, evidence, and oracle |
| `constraints` | MUST enumerate in-scope limits and their observed status |
| `confidence` | MUST state a level, rationale, factors, and exact coverage counts |
| `trace` | MUST identify the run, producer, and ordered events |
| `limitations` | MUST list known gaps; an empty array asserts none are known |
| `integrity` | MUST be an object and contains seal time and hash after sealing |

Identifiers MUST use lowercase kebab-case. Claim, evidence, test, and constraint identifiers MUST begin with `claim-`, `evidence-`, `test-`, and `constraint-` respectively. Identifiers MUST be unique across the entire bundle.

## 4. Claims and references

A claim status is `verified`, `rejected`, or `unresolved`. A verified claim counts as supported only when it references at least one evidence or test identifier. Every claim evidence, test, and constraint reference MUST resolve to the matching section. Test and constraint evidence references MUST resolve. Trace input and output references MAY point to any declared identifier and MUST resolve.

Duplicate and dangling identifiers are invalid even if the final decision would otherwise be unchanged.

## 5. Test attempts

Test status is:

- `pass`: the intended target ran and satisfied its oracle;
- `fail`: the intended target ran and violated its oracle;
- `invalid`: setup or infrastructure failed before valid target evidence was produced;
- `not_run`: the test has not executed.

Each test declares whether it is mandatory. `PASS` requires every mandatory test to have status `pass`. At least one passing test MUST have `oracle.independent: true`; independence means its expected result is not derived solely from the implementation’s own success assertion.

## 6. Constraints

A constraint status is `satisfied`, `violated`, or `unknown`. Constraints cover scope, safety, performance, resources, preservation, interfaces, and lifecycle when applicable. `PASS` requires every declared constraint to be `satisfied`. A relevant but unmeasured constraint MUST remain present with status `unknown`.

## 7. Confidence

Confidence MUST be derived after evidence and test mapping:

| Level | Optional score |
|---|---:|
| `insufficient` | 0.00 ≤ score < 0.30 |
| `low` | 0.30 ≤ score < 0.60 |
| `medium` | 0.60 ≤ score < 0.85 |
| `high` | 0.85 ≤ score ≤ 1.00 |

The validator recomputes `claims_supported`, `claims_total`, `mandatory_tests_passed`, `mandatory_tests_total`, `constraints_satisfied`, and `constraints_total`. Declared and recomputed values MUST match. High confidence additionally requires complete coverage, a passing independent oracle, and no declared limitations.

## 8. Decisions

`PASS` MUST satisfy all of the following:

1. Every claim is verified and supported.
2. Every mandatory test passes.
3. Every constraint is satisfied.
4. At least one passing oracle is independent.
5. Confidence is not insufficient.
6. Evidence, trace, and bundle integrity checks pass.

`FAIL` requires at least one rejected claim, failed mandatory test, or violated constraint. `INCONCLUSIVE` is valid for unresolved claims, invalid or unrun tests, unknown constraints, missing evidence, or insufficient confidence.

## 9. Local evidence safety

Local evidence `path` values MUST be relative to the verification root. Absolute paths, parent traversal, nonexistent files, non-files, and symlink targets outside the root are invalid. Sealing stores the SHA-256 digest and byte size. Validation recomputes both from the current file.

External `uri` evidence cannot be fetched or authenticated by the reference validator. Before a passing seal it MUST include a caller-supplied SHA-256 and size. Consumers decide whether the referenced source and digest are trustworthy.

## 10. Canonicalization and sealing

Canonical JSON uses UTF-8, lexicographically sorted object keys, compact separators, preserved Unicode, and rejects NaN or infinity.

For each event, `event_hash` is SHA-256 of the canonical event with `event_hash` omitted. Event sequence starts at 1 and is contiguous. The first `previous_hash` is null; each later value equals the preceding event hash.

`integrity.bundle_hash` is SHA-256 of the canonical complete bundle with only `integrity.bundle_hash` omitted. `sealed_at` remains in the hashed content.

## 11. CLI behavior

Validation MUST be read-only and MUST NOT execute commands stored in a bundle. Sealing MAY update the proof file and SHOULD use an atomic same-directory replacement.

For `validate`, exit code `0` means structurally and semantically valid. With `--require-pass`, a valid non-passing bundle returns `1`. Malformed JSON, invalid structure, unsafe paths, broken references, or integrity conflicts return `2`.

## 12. Extension and compatibility

Version 1 rejects unknown top-level schema properties. Future signing, trusted timestamp, transparency-log, or domain profile data requires a new compatible schema field or schema version. A consumer MUST reject unsupported schema versions rather than silently downgrade them.
