# Open Verify Design

## Purpose

Open Verify is a vendor-neutral, open-source protocol and command-line tool for proof-carrying AI outputs. A proof bundle carries six inseparable parts:

`output = result + evidence + tests + constraints + confidence + traceability`

The project makes a result auditable and machine-checkable. It does not claim that a well-formed bundle makes every real-world statement true. Integrity, internal consistency, evidence coverage, and decision rules are mechanically checked; source authenticity and domain truth still require suitable external oracles.

## Chosen approach

Three shapes were considered:

1. A prose specification only. It is easy to adopt but cannot enforce integrity or decision semantics.
2. A portable schema plus a zero-dependency Python CLI and an Agent Skill. This gives humans, CI systems, and agents one shared contract and is the selected approach.
3. A full cryptographic attestation network with signing identities and transparency logs. It is stronger for supply-chain identity, but it adds key management and infrastructure before the core proof model is stable.

Version 1 implements option 2 and leaves signatures and public transparency logs as compatible future extensions.

## Public surface

The repository ships:

- `schema/open-verify-proof-v1.schema.json`: the normative JSON structure;
- `src/open_verify/`: a Python 3.10+ package with no runtime dependencies;
- `open-verify scaffold`: create a complete inconclusive draft bundle;
- `open-verify seal`: hash local evidence, build the trace chain, and freeze the bundle hash;
- `open-verify validate`: check structure, references, paths, digests, trace continuity, confidence, and decision consistency;
- `open-verify summary`: print a compact human-readable verdict;
- `open-verify hash`: calculate a SHA-256 digest;
- `skill/open-verify/SKILL.md`: a portable Agent Skill that teaches the workflow without tying it to a particular product;
- examples, invalid fixtures, CI, security guidance, and a proof bundle for the repository's own release.

## Proof bundle model

Every bundle contains:

- `subject`: identity and version of the artifact or answer;
- `result`: `PASS`, `FAIL`, or `INCONCLUSIVE`, a summary, and atomic claims;
- `evidence`: content-addressed local files or external references;
- `tests`: commands or checks, status, mandatory flag, oracle independence, and evidence links;
- `constraints`: declared limits and whether each was satisfied, violated, or remains unknown;
- `confidence`: level, optional score, rationale, measurable coverage, and named factors;
- `trace`: ordered events linked by SHA-256 hashes;
- `limitations`: known gaps stated explicitly;
- `integrity`: canonical bundle hash.

Identifiers use predictable prefixes: `claim-`, `evidence-`, `test-`, and `constraint-`. All references must resolve. Local evidence paths must be relative, remain within the verification root, exist, and match their declared digest and size.

## Decision rules

`PASS` is valid only when all claims are verified and supported, every mandatory test passes, all constraints are satisfied, at least one independent oracle exists, confidence is not insufficient, evidence digests match, the trace chain is intact, and the bundle hash matches.

`FAIL` requires an observed rejected claim, failed mandatory test, or violated constraint. `INCONCLUSIVE` is the honest state when evidence is missing, tests are invalid or incomplete, constraints are unknown, or confidence is insufficient.

Confidence is evidence-backed metadata, not a decorative probability. Declared coverage counts must match recomputed counts. Numeric scores, when present, must agree with the declared level. High confidence additionally requires complete coverage, a passing independent oracle, no limitations, and a valid sealed bundle.

## Data flow

1. Create a draft bundle with `scaffold` or by following the schema.
2. Execute checks and save raw receipts as evidence files.
3. Link each claim, test, and constraint to evidence identifiers.
4. Record ordered trace events.
5. Run `seal` to populate file digests, sizes, trace hashes, and the canonical bundle hash.
6. Run `validate --require-pass` as a release gate.
7. Publish the result and proof bundle together.

## Error and security behavior

Validation is read-only and deterministic. It rejects absolute paths, parent traversal, symlink escapes, duplicate identifiers, unresolved references, hash mismatches, impossible timestamps, inconsistent coverage, broken trace chains, contradictory decisions, and unsupported schema versions. Human-readable errors go to stderr; `--json` emits a stable machine-readable report. Exit codes are `0` for a valid accepted bundle, `1` for a valid non-passing bundle under `--require-pass`, and `2` for invalid input or verification errors.

`seal` is the only mutating command. It uses an atomic replace and refuses paths that escape the declared root. It never executes commands found in a proof bundle.

## Testing and acceptance

The implementation follows test-first development. Unit tests cover canonicalization, path safety, reference integrity, decision semantics, confidence consistency, trace chaining, and CLI exit codes. Integration tests exercise scaffold → evidence creation → seal → validate in a temporary directory. Invalid fixtures prove that unsupported passing decisions, tampered evidence, traversal, and broken trace events are rejected.

Release acceptance requires two clean validations, one same-workspace repeat, a clean isolated install, source and package secret scans, a complete skill-format check, reproducible test results, a frozen manifest, and a self-hosted release proof that passes `open-verify validate --require-pass`.

## Repository and publishing defaults

- License: Apache-2.0.
- Runtime: Python 3.10 or newer, standard library only at runtime.
- Documentation: English primary README plus a Chinese translation.
- CI: Linux with Python 3.10, 3.12, and 3.13.
- Privacy: no private paths, credentials, account identifiers, source configuration dumps, or hidden provenance.
- Brand posture: neutral language such as AI agent, executor, verifier, and consumer.

