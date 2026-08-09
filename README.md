# Open Verify

**Proof-carrying AI outputs that travel with their own evidence and acceptance record.**

`result + evidence + tests + constraints + confidence + traceability`

[中文说明](README.zh-CN.md) · [Specification](docs/specification.md) · [Threat model](docs/threat-model.md) · [Agent Skill](skill/open-verify/SKILL.md)

## Why

AI systems often return a polished answer while leaving the consumer to guess what was checked, what was assumed, and how confident the result should be. Open Verify turns that hidden reasoning boundary into a portable JSON proof bundle and a deterministic release gate.

It checks:

- every result claim resolves to evidence or tests;
- mandatory tests and declared constraints agree with the decision;
- confidence agrees with measurable coverage;
- local evidence still matches its SHA-256 digest and size;
- ordered provenance events still form an intact hash chain;
- the canonical bundle has not changed since sealing.

It deliberately does **not** claim that a valid bundle makes an untrusted source truthful. Use domain oracles, signatures, trusted timestamps, or transparency logs when authenticity matters.

## Quick start

Requires Python 3.10 or newer. The installed CLI has no runtime dependencies.

```bash
python -m pip install .

open-verify scaffold proof.json --subject my-artifact --version 1.0.0
open-verify hash evidence/test-output.txt

# Run real acceptance checks, preserve receipts, and update proof.json.
open-verify seal proof.json --root .
open-verify validate proof.json --root . --require-pass
open-verify summary proof.json --root .
```

Try the shipped passing example:

```bash
open-verify validate examples/minimal/proof.json \
  --root examples/minimal --require-pass
```

## The proof bundle

| Part | Question it answers |
|---|---|
| Result | What exactly is claimed, and is the verdict `PASS`, `FAIL`, or `INCONCLUSIVE`? |
| Evidence | Which immutable receipts and sources support it? |
| Tests | What ran, against which target, and did an independent oracle pass? |
| Constraints | Which limits were satisfied, violated, or left unknown? |
| Confidence | How much coverage and independence justify the stated certainty? |
| Traceability | Who or what produced each step, in what order, and has it changed? |

The normative shape is [JSON Schema Draft 2020-12](schema/open-verify-proof-v1.schema.json). Cross-field rules enforced by the CLI are documented in the [specification](docs/specification.md).

## Decision semantics

- `PASS`: every claim is verified and supported; mandatory tests pass; every constraint is satisfied; an independent oracle passes; evidence and hashes validate.
- `FAIL`: at least one claim is rejected, mandatory test fails, or constraint is violated.
- `INCONCLUSIVE`: evidence is missing, a test is invalid or not run, a constraint is unknown, or confidence is insufficient.

Infrastructure failure before the test target runs is `invalid`, not a product failure. File existence, a log phrase, or a wrapper’s zero exit code is never sufficient on its own.

## Commands and exit codes

| Command | Purpose |
|---|---|
| `open-verify scaffold` | Create a complete, honestly inconclusive draft |
| `open-verify seal` | Hash local evidence, chain trace events, and freeze the bundle |
| `open-verify validate` | Check structure, references, decisions, paths, digests, and integrity |
| `open-verify summary` | Print a compact human verdict |
| `open-verify hash` | Calculate SHA-256 and byte size for one file |

`validate` returns `0` for a valid bundle, `1` when `--require-pass` receives a valid non-passing bundle, and `2` for malformed or inconsistent input.

## Portable Agent Skill

The repository includes a skill that follows the open Agent Skills directory format. Copy `skill/open-verify/` into any compatible agent’s skills directory. The skill is optional; the schema and CLI work independently.

## Repository layout

```text
src/open_verify/       zero-dependency CLI and validator
schema/                normative proof bundle schema
skill/open-verify/     portable workflow skill
examples/              sealed passing and invalid examples
evals/                 behavioral pressure cases
tests/                 unit, integration, and distribution tests
proof/                 this release's own proof bundle and receipts
```

## Development

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
python -m json.tool schema/open-verify-proof-v1.schema.json >/dev/null
```

The release proof is accepted only after clean reruns, an isolated installation, privacy scans, archive checks, and same-workspace idempotence checks.

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
