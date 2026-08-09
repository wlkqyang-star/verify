"""Structural and cross-field validation for Open Verify proof bundles."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

from .sealing import (
    compute_bundle_hash,
    compute_event_hash,
    hash_file,
    resolve_evidence_path,
)


REQUIRED_SECTIONS = (
    "schema_version",
    "subject",
    "result",
    "evidence",
    "tests",
    "constraints",
    "confidence",
    "trace",
    "limitations",
    "integrity",
)
ID_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
CONFIDENCE_RANGES = {
    "insufficient": (0.0, 0.3),
    "low": (0.3, 0.6),
    "medium": (0.6, 0.85),
    "high": (0.85, 1.0000000001),
}


@dataclass(frozen=True)
class ValidationIssue:
    code: str
    message: str
    path: str

    def to_dict(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message, "path": self.path}


@dataclass(frozen=True)
class ValidationReport:
    valid: bool
    accepted: bool
    decision: str | None
    issues: tuple[ValidationIssue, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "valid": self.valid,
            "accepted": self.accepted,
            "decision": self.decision,
            "issues": [issue.to_dict() for issue in self.issues],
        }


def _add(
    issues: list[ValidationIssue], code: str, message: str, path: str
) -> None:
    issues.append(ValidationIssue(code=code, message=message, path=path))


def _records(bundle: dict[str, Any], key: str) -> list[dict[str, Any]]:
    value = bundle.get(key, [])
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _refs(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def _collect_ids(
    records: Iterable[dict[str, Any]],
    section: str,
    prefix: str,
    issues: list[ValidationIssue],
    all_ids: set[str],
) -> set[str]:
    section_ids: set[str] = set()
    for index, record in enumerate(records):
        path = f"$.{section}[{index}].id"
        identifier = record.get("id")
        if not isinstance(identifier, str) or not ID_RE.fullmatch(identifier):
            _add(issues, "invalid_id", "identifier must use lowercase kebab-case", path)
            continue
        if not identifier.startswith(prefix):
            _add(issues, "invalid_id", f"identifier must start with {prefix}", path)
        if identifier in all_ids:
            _add(issues, "duplicate_id", f"duplicate identifier: {identifier}", path)
        all_ids.add(identifier)
        section_ids.add(identifier)
    return section_ids


def _check_reference_list(
    refs: Any,
    allowed: set[str],
    path: str,
    issues: list[ValidationIssue],
) -> None:
    if not isinstance(refs, list) or any(not isinstance(item, str) for item in refs):
        _add(issues, "invalid_type", "reference list must contain only strings", path)
        return
    for reference in refs:
        if reference not in allowed:
            _add(
                issues,
                "unresolved_reference",
                f"reference does not resolve: {reference}",
                path,
            )


def _check_required_types(bundle: dict[str, Any], issues: list[ValidationIssue]) -> None:
    expected = {
        "schema_version": str,
        "subject": dict,
        "result": dict,
        "evidence": list,
        "tests": list,
        "constraints": list,
        "confidence": dict,
        "trace": dict,
        "limitations": list,
        "integrity": dict,
    }
    for key, expected_type in expected.items():
        if key in bundle and not isinstance(bundle[key], expected_type):
            _add(
                issues,
                "invalid_type",
                f"{key} must be {expected_type.__name__}",
                f"$.{key}",
            )


def _check_coverage(
    claims: list[dict[str, Any]],
    tests: list[dict[str, Any]],
    constraints: list[dict[str, Any]],
    confidence: dict[str, Any],
    issues: list[ValidationIssue],
) -> None:
    coverage = confidence.get("coverage", {})
    if not isinstance(coverage, dict):
        _add(issues, "invalid_type", "coverage must be an object", "$.confidence.coverage")
        return

    expected = {
        "claims_supported": sum(
            1
            for claim in claims
            if claim.get("status") == "verified"
            and bool(_refs(claim.get("evidence_refs")) or _refs(claim.get("test_refs")))
        ),
        "claims_total": len(claims),
        "mandatory_tests_passed": sum(
            1
            for test in tests
            if test.get("mandatory") is True and test.get("status") == "pass"
        ),
        "mandatory_tests_total": sum(
            1 for test in tests if test.get("mandatory") is True
        ),
        "constraints_satisfied": sum(
            1 for constraint in constraints if constraint.get("status") == "satisfied"
        ),
        "constraints_total": len(constraints),
    }
    for name, expected_value in expected.items():
        if coverage.get(name) != expected_value:
            _add(
                issues,
                "coverage_mismatch",
                f"declared {name} must equal recomputed value {expected_value}",
                f"$.confidence.coverage.{name}",
            )


def _check_confidence(
    confidence: dict[str, Any],
    claims: list[dict[str, Any]],
    tests: list[dict[str, Any]],
    constraints: list[dict[str, Any]],
    limitations: Any,
    issues: list[ValidationIssue],
) -> None:
    level = confidence.get("level")
    if level not in CONFIDENCE_RANGES:
        _add(issues, "invalid_enum", "unknown confidence level", "$.confidence.level")
        return
    score = confidence.get("score")
    if score is not None:
        if isinstance(score, bool) or not isinstance(score, (int, float)):
            _add(issues, "invalid_type", "confidence score must be numeric", "$.confidence.score")
        else:
            lower, upper = CONFIDENCE_RANGES[level]
            if not lower <= float(score) < upper:
                _add(
                    issues,
                    "confidence_mismatch",
                    f"score {score} is outside the range for {level}",
                    "$.confidence.score",
                )

    if level == "high":
        supported = all(
            claim.get("status") == "verified"
            and bool(_refs(claim.get("evidence_refs")) or _refs(claim.get("test_refs")))
            for claim in claims
        )
        mandatory_pass = all(
            test.get("status") == "pass"
            for test in tests
            if test.get("mandatory") is True
        )
        constraints_pass = all(
            constraint.get("status") == "satisfied" for constraint in constraints
        )
        independent = any(
            test.get("status") == "pass"
            and isinstance(test.get("oracle"), dict)
            and test["oracle"].get("independent") is True
            for test in tests
        )
        if not (supported and mandatory_pass and constraints_pass and independent):
            _add(
                issues,
                "unsupported_high_confidence",
                "high confidence requires complete coverage and a passing independent oracle",
                "$.confidence.level",
            )
        if isinstance(limitations, list) and limitations:
            _add(
                issues,
                "unsupported_high_confidence",
                "high confidence requires an empty limitations list",
                "$.limitations",
            )


def _check_decision(
    decision: Any,
    claims: list[dict[str, Any]],
    tests: list[dict[str, Any]],
    constraints: list[dict[str, Any]],
    confidence: dict[str, Any],
    issues: list[ValidationIssue],
) -> None:
    if decision not in {"PASS", "FAIL", "INCONCLUSIVE"}:
        _add(issues, "invalid_enum", "decision must be PASS, FAIL, or INCONCLUSIVE", "$.result.decision")
        return

    if decision == "PASS":
        for index, claim in enumerate(claims):
            supported = bool(
                _refs(claim.get("evidence_refs")) or _refs(claim.get("test_refs"))
            )
            if claim.get("status") != "verified" or not supported:
                _add(
                    issues,
                    "pass_with_unverified_claim",
                    "PASS requires every claim to be verified and supported",
                    f"$.result.claims[{index}]",
                )
        for index, test in enumerate(tests):
            if test.get("mandatory") is True and test.get("status") != "pass":
                _add(
                    issues,
                    "pass_with_mandatory_test_not_passed",
                    "PASS requires every mandatory test to pass",
                    f"$.tests[{index}]",
                )
        for index, constraint in enumerate(constraints):
            if constraint.get("status") != "satisfied":
                _add(
                    issues,
                    "pass_with_unknown_constraint",
                    "PASS requires every constraint to be satisfied",
                    f"$.constraints[{index}]",
                )
        independent = any(
            test.get("status") == "pass"
            and isinstance(test.get("oracle"), dict)
            and test["oracle"].get("independent") is True
            for test in tests
        )
        if not independent:
            _add(
                issues,
                "pass_without_independent_oracle",
                "PASS requires at least one passing independent oracle",
                "$.tests",
            )
        if confidence.get("level") == "insufficient":
            _add(
                issues,
                "pass_with_insufficient_confidence",
                "PASS cannot carry insufficient confidence",
                "$.confidence.level",
            )

    if decision == "FAIL":
        observed_failure = (
            any(claim.get("status") == "rejected" for claim in claims)
            or any(
                test.get("mandatory") is True and test.get("status") == "fail"
                for test in tests
            )
            or any(
                constraint.get("status") == "violated" for constraint in constraints
            )
        )
        if not observed_failure:
            _add(
                issues,
                "fail_without_observed_failure",
                "FAIL requires a rejected claim, failed mandatory test, or violated constraint",
                "$.result.decision",
            )


def _check_evidence_integrity(
    evidence: list[dict[str, Any]],
    root: Path,
    decision: Any,
    issues: list[ValidationIssue],
) -> None:
    for index, record in enumerate(evidence):
        path = record.get("path")
        if isinstance(path, str):
            try:
                resolved = resolve_evidence_path(root, path)
            except ValueError as exc:
                _add(issues, "unsafe_evidence_path", str(exc), f"$.evidence[{index}].path")
                continue
            digest = record.get("sha256")
            size = record.get("size")
            if not isinstance(digest, str) or not isinstance(size, int):
                _add(
                    issues,
                    "unsealed_evidence",
                    "local evidence requires sha256 and size after sealing",
                    f"$.evidence[{index}]",
                )
                continue
            actual_digest, actual_size = hash_file(resolved)
            if actual_digest != digest:
                _add(
                    issues,
                    "evidence_digest_mismatch",
                    "local evidence digest does not match",
                    f"$.evidence[{index}].sha256",
                )
            if actual_size != size:
                _add(
                    issues,
                    "evidence_size_mismatch",
                    "local evidence size does not match",
                    f"$.evidence[{index}].size",
                )
        elif "uri" in record:
            if decision == "PASS" and not {
                "sha256",
                "size",
            }.issubset(record):
                _add(
                    issues,
                    "unsealed_evidence",
                    "PASS requires a digest and size for external evidence",
                    f"$.evidence[{index}]",
                )
        else:
            _add(
                issues,
                "missing_field",
                "evidence requires exactly one of path or uri",
                f"$.evidence[{index}]",
            )


def _check_trace_and_bundle_integrity(
    bundle: dict[str, Any],
    all_ids: set[str],
    decision: Any,
    issues: list[ValidationIssue],
) -> None:
    trace = bundle.get("trace")
    events = trace.get("events", []) if isinstance(trace, dict) else []
    if not isinstance(events, list):
        _add(issues, "invalid_type", "trace.events must be an array", "$.trace.events")
        events = []
    previous_hash: str | None = None
    for index, event in enumerate(events):
        if not isinstance(event, dict):
            _add(issues, "invalid_type", "trace event must be an object", f"$.trace.events[{index}]")
            continue
        if event.get("sequence") != index + 1:
            _add(
                issues,
                "trace_sequence_mismatch",
                "trace sequence must be contiguous and start at 1",
                f"$.trace.events[{index}].sequence",
            )
        if event.get("previous_hash") != previous_hash:
            _add(
                issues,
                "trace_chain_mismatch",
                "previous_hash does not match the prior event",
                f"$.trace.events[{index}].previous_hash",
            )
        for field in ("input_refs", "output_refs"):
            _check_reference_list(
                event.get(field),
                all_ids,
                f"$.trace.events[{index}].{field}",
                issues,
            )
        event_hash = event.get("event_hash")
        if not isinstance(event_hash, str):
            _add(
                issues,
                "unsealed_trace",
                "trace event requires an event_hash after sealing",
                f"$.trace.events[{index}].event_hash",
            )
        elif event_hash != compute_event_hash(event):
            _add(
                issues,
                "event_hash_mismatch",
                "trace event hash does not match its content",
                f"$.trace.events[{index}].event_hash",
            )
        previous_hash = event_hash if isinstance(event_hash, str) else None

    integrity = bundle.get("integrity")
    bundle_hash = integrity.get("bundle_hash") if isinstance(integrity, dict) else None
    if isinstance(bundle_hash, str):
        if bundle_hash != compute_bundle_hash(bundle):
            _add(
                issues,
                "bundle_hash_mismatch",
                "bundle hash does not match canonical content",
                "$.integrity.bundle_hash",
            )
    elif decision == "PASS":
        _add(
            issues,
            "pass_without_seal",
            "PASS requires a sealed bundle hash",
            "$.integrity.bundle_hash",
        )


def validate_bundle(
    bundle: dict[str, Any], root: Path, require_pass: bool = False
) -> ValidationReport:
    """Validate structure and cross-field semantics without executing bundle content."""
    issues: list[ValidationIssue] = []
    if not isinstance(bundle, dict):
        issue = ValidationIssue("invalid_type", "bundle must be an object", "$")
        return ValidationReport(False, False, None, (issue,))

    for section in REQUIRED_SECTIONS:
        if section not in bundle:
            _add(issues, "missing_field", f"missing required field: {section}", f"$.{section}")
    _check_required_types(bundle, issues)
    if bundle.get("schema_version") != "1.0":
        _add(issues, "unsupported_schema", "schema_version must be 1.0", "$.schema_version")

    result = bundle.get("result") if isinstance(bundle.get("result"), dict) else {}
    claims = _records(result, "claims")
    evidence = _records(bundle, "evidence")
    tests = _records(bundle, "tests")
    constraints = _records(bundle, "constraints")
    confidence = bundle.get("confidence") if isinstance(bundle.get("confidence"), dict) else {}

    all_ids: set[str] = set()
    claim_ids = _collect_ids(claims, "result.claims", "claim-", issues, all_ids)
    evidence_ids = _collect_ids(evidence, "evidence", "evidence-", issues, all_ids)
    test_ids = _collect_ids(tests, "tests", "test-", issues, all_ids)
    constraint_ids = _collect_ids(constraints, "constraints", "constraint-", issues, all_ids)
    del claim_ids

    for index, claim in enumerate(claims):
        _check_reference_list(claim.get("evidence_refs"), evidence_ids, f"$.result.claims[{index}].evidence_refs", issues)
        _check_reference_list(claim.get("test_refs"), test_ids, f"$.result.claims[{index}].test_refs", issues)
        _check_reference_list(claim.get("constraint_refs"), constraint_ids, f"$.result.claims[{index}].constraint_refs", issues)
        if claim.get("status") not in {"verified", "rejected", "unresolved"}:
            _add(issues, "invalid_enum", "invalid claim status", f"$.result.claims[{index}].status")

    for index, test in enumerate(tests):
        _check_reference_list(test.get("evidence_refs"), evidence_ids, f"$.tests[{index}].evidence_refs", issues)
        if test.get("status") not in {"pass", "fail", "invalid", "not_run"}:
            _add(issues, "invalid_enum", "invalid test status", f"$.tests[{index}].status")

    for index, constraint in enumerate(constraints):
        _check_reference_list(constraint.get("evidence_refs"), evidence_ids, f"$.constraints[{index}].evidence_refs", issues)
        if constraint.get("status") not in {"satisfied", "violated", "unknown"}:
            _add(issues, "invalid_enum", "invalid constraint status", f"$.constraints[{index}].status")

    _check_coverage(claims, tests, constraints, confidence, issues)
    _check_confidence(confidence, claims, tests, constraints, bundle.get("limitations"), issues)
    decision = result.get("decision")
    _check_decision(decision, claims, tests, constraints, confidence, issues)
    _check_evidence_integrity(evidence, Path(root), decision, issues)
    _check_trace_and_bundle_integrity(bundle, all_ids, decision, issues)

    valid = not issues
    accepted = valid and decision == "PASS"
    if require_pass and valid and decision != "PASS":
        accepted = False
    return ValidationReport(valid, accepted, decision if isinstance(decision, str) else None, tuple(issues))
