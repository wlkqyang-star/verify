from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from open_verify.validation import validate_bundle


FIXTURE = Path(__file__).parent / "fixtures" / "valid-unsealed.json"


def load_bundle() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


class ValidationTests(unittest.TestCase):
    def test_honest_inconclusive_draft_is_structurally_valid(self) -> None:
        report = validate_bundle(load_bundle(), FIXTURE.parent)

        self.assertTrue(report.valid, report.issues)
        self.assertFalse(report.accepted)
        self.assertEqual(report.decision, "INCONCLUSIVE")

    def test_unresolved_reference_is_rejected(self) -> None:
        bundle = load_bundle()
        bundle["result"]["claims"][0]["evidence_refs"] = ["evidence-missing"]

        report = validate_bundle(bundle, FIXTURE.parent)

        self.assertFalse(report.valid)
        self.assertIn("unresolved_reference", {issue.code for issue in report.issues})

    def test_duplicate_identifier_is_rejected(self) -> None:
        bundle = load_bundle()
        duplicate = copy.deepcopy(bundle["tests"][0])
        bundle["tests"].append(duplicate)
        bundle["confidence"]["coverage"]["mandatory_tests_total"] = 2

        report = validate_bundle(bundle, FIXTURE.parent)

        self.assertFalse(report.valid)
        self.assertIn("duplicate_id", {issue.code for issue in report.issues})

    def test_declared_coverage_must_match_recomputed_counts(self) -> None:
        bundle = load_bundle()
        bundle["confidence"]["coverage"]["claims_total"] = 7

        report = validate_bundle(bundle, FIXTURE.parent)

        self.assertFalse(report.valid)
        self.assertIn("coverage_mismatch", {issue.code for issue in report.issues})

    def test_pass_cannot_hide_unresolved_claims_or_invalid_tests(self) -> None:
        bundle = load_bundle()
        bundle["result"]["decision"] = "PASS"
        bundle["confidence"]["level"] = "high"
        bundle["confidence"]["score"] = 0.95

        report = validate_bundle(bundle, FIXTURE.parent, require_pass=True)

        self.assertFalse(report.valid)
        codes = {issue.code for issue in report.issues}
        self.assertIn("pass_with_unverified_claim", codes)
        self.assertIn("pass_with_mandatory_test_not_passed", codes)
        self.assertIn("pass_with_unknown_constraint", codes)

    def test_confidence_score_must_match_level(self) -> None:
        bundle = load_bundle()
        bundle["confidence"]["score"] = 0.99

        report = validate_bundle(bundle, FIXTURE.parent)

        self.assertFalse(report.valid)
        self.assertIn("confidence_mismatch", {issue.code for issue in report.issues})

    def test_missing_required_section_is_rejected(self) -> None:
        bundle = load_bundle()
        del bundle["constraints"]

        report = validate_bundle(bundle, FIXTURE.parent)

        self.assertFalse(report.valid)
        self.assertIn("missing_field", {issue.code for issue in report.issues})


if __name__ == "__main__":
    unittest.main()
