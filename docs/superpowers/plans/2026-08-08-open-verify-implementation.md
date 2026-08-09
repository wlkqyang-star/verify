# Open Verify Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a GitHub-ready, vendor-neutral proof bundle specification, validator CLI, portable Agent Skill, examples, tests, and self-verifying release record.

**Architecture:** A zero-runtime-dependency Python package validates a normative JSON Schema plus stronger cross-field semantics. Canonical JSON and SHA-256 bind local evidence, ordered trace events, and the final bundle. Documentation and the Agent Skill use the same six-part output contract.

**Tech Stack:** Python 3.10+, `unittest`, `argparse`, `json`, `hashlib`, JSON Schema Draft 2020-12, GitHub Actions.

## Global Constraints

- Public content contains no private paths, credentials, account identifiers, or product-specific branding.
- Runtime dependencies are limited to the Python standard library.
- The output contract always contains result, evidence, tests, constraints, confidence, and traceability.
- A structurally valid record is not presented as proof that its evidence is truthful.
- Production behavior is written only after a failing test demonstrates the missing behavior.
- Release license is Apache-2.0.

---

### Task 1: Proof model and semantic validator

**Files:**
- Create: `tests/test_validation.py`
- Create: `tests/fixtures/valid-unsealed.json`
- Create: `src/open_verify/__init__.py`
- Create: `src/open_verify/canonical.py`
- Create: `src/open_verify/validation.py`
- Create: `schema/open-verify-proof-v1.schema.json`

**Interfaces:**
- Produces: `canonical_bytes(value: object) -> bytes`, `sha256_hex(data: bytes) -> str`, `validate_bundle(bundle: dict, root: Path, require_pass: bool = False) -> ValidationReport`.
- Produces: `ValidationIssue(code: str, message: str, path: str)` and `ValidationReport(valid: bool, accepted: bool, decision: str | None, issues: tuple[ValidationIssue, ...])`.

- [ ] **Step 1: Write failing tests for a complete valid unsealed bundle and unresolved references.**

  Assert that the valid fixture has no structural or semantic issues when integrity verification is disabled for drafts, and that a claim referencing `evidence-missing` produces `unresolved_reference`.

- [ ] **Step 2: Run `python -m unittest tests.test_validation -v` and confirm imports fail because `open_verify.validation` does not exist.**

- [ ] **Step 3: Implement canonical JSON, validation dataclasses, identifier collection, reference resolution, coverage recomputation, decision rules, confidence ranges, and safe relative-path resolution.**

- [ ] **Step 4: Run `PYTHONPATH=src python -m unittest tests.test_validation -v` and confirm all Task 1 tests pass.**

- [ ] **Step 5: Add the normative JSON Schema and test the fixture against required top-level keys, enums, identifier patterns, timestamp formats, and scalar bounds through the project validator.**

- [ ] **Step 6: Commit with `git commit -m "feat: define proof bundle validation model"`.**

### Task 2: Evidence hashing, trace chaining, and sealing

**Files:**
- Create: `tests/test_sealing.py`
- Create: `src/open_verify/sealing.py`
- Modify: `src/open_verify/validation.py`

**Interfaces:**
- Consumes: `canonical_bytes` and `sha256_hex`.
- Produces: `hash_file(path: Path) -> tuple[str, int]`, `compute_event_hash(event: dict) -> str`, `compute_bundle_hash(bundle: dict) -> str`, and `seal_bundle(bundle: dict, root: Path) -> dict`.

- [ ] **Step 1: Write failing tests that name the protected mutations: changed evidence bytes, parent traversal, symlink escape, changed trace ordering, and changed sealed bundle fields.**

- [ ] **Step 2: Run `PYTHONPATH=src python -m unittest tests.test_sealing -v` and confirm failure because sealing functions are missing.**

- [ ] **Step 3: Implement streaming file hashing, root containment checks, deterministic event hashes, canonical bundle hashing with the hash slot omitted, and immutable returned values.**

- [ ] **Step 4: Extend validation to compare evidence size/digest, trace `previous_hash`/`event_hash`, and `integrity.bundle_hash`.**

- [ ] **Step 5: Run `PYTHONPATH=src python -m unittest tests.test_validation tests.test_sealing -v` and confirm all tests pass.**

- [ ] **Step 6: Commit with `git commit -m "feat: seal evidence and trace chains"`.**

### Task 3: Command-line interface and end-to-end workflow

**Files:**
- Create: `tests/test_cli.py`
- Create: `src/open_verify/cli.py`
- Create: `src/open_verify/__main__.py`
- Create: `pyproject.toml`

**Interfaces:**
- Consumes: validation and sealing public functions.
- Produces: `main(argv: Sequence[str] | None = None) -> int` and commands `scaffold`, `seal`, `validate`, `summary`, and `hash`.

- [ ] **Step 1: Write failing subprocess tests for every command, including JSON output and exit codes 0, 1, and 2.**

- [ ] **Step 2: Run `PYTHONPATH=src python -m unittest tests.test_cli -v` and confirm failure because the CLI module is missing.**

- [ ] **Step 3: Implement a complete scaffold bundle, atomic JSON writes, non-mutating validation, compact summary output, hash output, and error routing.**

- [ ] **Step 4: Run the full temporary-directory workflow: scaffold, add an evidence receipt, seal, validate, tamper, and validate rejection.**

- [ ] **Step 5: Add package metadata and the `open-verify = open_verify.cli:main` console entry point.**

- [ ] **Step 6: Run `PYTHONPATH=src python -m unittest discover -s tests -v` and confirm the suite passes.**

- [ ] **Step 7: Commit with `git commit -m "feat: add open verify command line workflow"`.**

### Task 4: Portable skill, examples, documentation, and repository policy

**Files:**
- Create: `skill/open-verify/SKILL.md`
- Create: `skill/open-verify/references/proof-contract.md`
- Create: `evals/cases.json`
- Create: `tests/test_distribution.py`
- Create: `examples/minimal/proof.json`
- Create: `examples/minimal/evidence/check.txt`
- Create: `README.md`
- Create: `README.zh-CN.md`
- Create: `docs/specification.md`
- Create: `docs/threat-model.md`
- Create: `CONTRIBUTING.md`
- Create: `SECURITY.md`
- Create: `CODE_OF_CONDUCT.md`
- Create: `LICENSE`
- Create: `NOTICE`
- Create: `.gitignore`
- Create: `.github/workflows/ci.yml`

**Interfaces:**
- Consumes: CLI commands and proof schema.
- Produces: a skill directory compliant with the public Agent Skills format and a human onboarding path that reaches a passing verified example in under five commands.

- [ ] **Step 1: Write failing distribution tests for required release files, skill frontmatter, absence of private/forbidden patterns, example validity, and README commands.**

- [ ] **Step 2: Run the distribution test and confirm it fails because the release files and skill do not exist.**

- [ ] **Step 3: Write the minimal Agent Skill from the six-part output contract, decision gates, anti-self-certification rules, quick reference, and one complete example.**

- [ ] **Step 4: Add the evaluation corpus with unsupported-pass, missing-evidence, invalid-test, unknown-constraint, tampered-file, and valid-release scenarios.**

- [ ] **Step 5: Write the English and Chinese READMEs, normative specification, threat model, contribution/security/community policy, license, notice, ignore rules, and CI matrix.**

- [ ] **Step 6: Generate and seal the minimal example, then run every test and the skill format validator.**

- [ ] **Step 7: Commit with `git commit -m "docs: publish protocol skill and project guides"`.**

### Task 5: Self-verifying release and clean-state acceptance

**Files:**
- Create: `scripts/source_manifest.py`
- Create: `proof/open-verify-release.json`
- Create: `proof/source-manifest.sha256`
- Create: `proof/evidence/unit-tests.txt`
- Create: `proof/evidence/clean-install.txt`
- Create: `proof/evidence/privacy-scan.txt`
- Create: `proof/evidence/repeat-validation.txt`
- Create: `acceptance.json`

**Interfaces:**
- Consumes: the installed CLI and final repository tree.
- Produces: a frozen source manifest, evidence receipts, a passing release proof, and an independent acceptance record.

- [ ] **Step 1: Write the source manifest script test first and confirm failure before the script exists.**

- [ ] **Step 2: Implement a deterministic manifest that excludes `.git`, build caches, and generated acceptance receipts.**

- [ ] **Step 3: Run the complete test suite twice from clean copies and once again in the same workspace; save exact command receipts.**

- [ ] **Step 4: Install the project into a fresh virtual environment, invoke the console script from outside the source tree, and save the receipt.**

- [ ] **Step 5: Scan tracked content and the release archive for credential patterns, private absolute paths, forbidden branding, caches, and metadata files.**

- [ ] **Step 6: Generate the source manifest, construct and seal the release proof, and require `open-verify validate --require-pass` to accept it.**

- [ ] **Step 7: Create `acceptance.json` with target identity, exact contract, independent oracle, clean rerun, idempotence, artifact integrity, residual health, and authoritative result gates.**

- [ ] **Step 8: Build the release archive, test archive integrity, compare embedded hashes, and observe the repository for post-validation mutation.**

- [ ] **Step 9: Commit with `git commit -m "chore: freeze self-verifying release"` and tag `v0.1.0`.**

