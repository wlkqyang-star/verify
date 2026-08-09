---
name: open-verify
description: Use when an AI-produced result, artifact, analysis, release, benchmark, deployment, or completion claim must be auditable through evidence, tests, constraints, confidence, provenance, or a machine-checkable proof bundle.
---

# Open Verify

## Core principle

Carry the proof with the result:

`output = result + evidence + tests + constraints + confidence + traceability`

A proof bundle establishes integrity and consistency. It does not make weak evidence true. Prefer `INCONCLUSIVE` over an unsupported `PASS`.

## Workflow

1. Translate the requested outcome into atomic claims and explicit constraints. Record exact interfaces, thresholds, allowed operations, and required final state.
2. Identify the real target: artifact, version, command, runtime, working directory, and fresh evidence locations.
3. Run acceptance tests against the delivered or serialized target. Use an independently derived oracle when practical. Classify a test that ran and failed as `fail`; classify a setup failure before the target ran as `invalid`.
4. Save raw receipts. Give every evidence item a stable ID, capture time, source, relative path or URI, SHA-256 digest, and size.
5. Map each claim and constraint to evidence and tests. Unresolved references, unknown constraints, or missing mandatory tests force `INCONCLUSIVE`.
6. Derive confidence from coverage, freshness, oracle independence, variance, and known limitations. Never choose a score first and invent the rationale later.
7. Record ordered trace events, seal the bundle, and validate it. Publish the human result and proof bundle together.

Read [references/proof-contract.md](references/proof-contract.md) when authoring or reviewing a bundle.

## Decision gate

| Decision | Required state |
|---|---|
| `PASS` | All claims verified and supported; mandatory tests pass; constraints satisfied; independent oracle passes; hashes and trace validate |
| `FAIL` | A claim is rejected, a mandatory test fails, or a constraint is violated |
| `INCONCLUSIVE` | Evidence is missing, a test is invalid/not run, a constraint is unknown, or confidence is insufficient |

## Commands

```bash
open-verify scaffold proof.json --subject artifact --version 1.0.0
open-verify seal proof.json --root .
open-verify validate proof.json --root . --require-pass
open-verify summary proof.json --root .
```

## Example

For “prove this release is ready,” test a clean installed artifact twice, repeat once in place, preserve receipts, scan the package, map the claim to receipts, state limitations, seal, and require passing validation.

## Red flags

- Declaring success from file existence, a log phrase, or one zero exit code
- Reusing the executor’s assertion as the only oracle
- Treating infrastructure-invalid attempts as passing or failing product tests
- Omitting a difficult constraint instead of marking it unknown
- Assigning high confidence while coverage or limitations disagree
- Publishing a result without its evidence paths and trace

| Rationalization | Correction |
|---|---|
| “The command passed, so the result is correct.” | A wrapper exit code is not an independent oracle. |
| “The evidence can be added later.” | Until evidence resolves, the decision is `INCONCLUSIVE`. |
| “The hash proves the claim.” | A hash proves byte integrity, not source truth. |
