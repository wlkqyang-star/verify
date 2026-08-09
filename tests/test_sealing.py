from __future__ import annotations

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from open_verify.sealing import compute_bundle_hash, hash_file, seal_bundle
from open_verify.validation import validate_bundle


FIXTURE = Path(__file__).parent / "fixtures" / "valid-unsealed.json"


def passing_bundle(evidence_path: str = "evidence.txt") -> dict:
    bundle = json.loads(FIXTURE.read_text(encoding="utf-8"))
    bundle["result"] = {
        "decision": "PASS",
        "summary": "All release checks passed.",
        "claims": [
            {
                "id": "claim-release-ready",
                "statement": "The artifact is ready for release.",
                "status": "verified",
                "evidence_refs": ["evidence-test-output"],
                "test_refs": ["test-release-check"],
                "constraint_refs": ["constraint-public-data-only"],
            }
        ],
    }
    bundle["evidence"] = [
        {
            "id": "evidence-test-output",
            "type": "test-output",
            "description": "Release test receipt.",
            "captured_at": "2026-08-08T13:00:01Z",
            "path": evidence_path,
            "producer": "unittest",
        }
    ]
    bundle["tests"] = [
        {
            "id": "test-release-check",
            "name": "Release acceptance",
            "status": "pass",
            "mandatory": True,
            "command": "python -m unittest discover -s tests -v",
            "started_at": "2026-08-08T13:00:00Z",
            "finished_at": "2026-08-08T13:00:01Z",
            "exit_code": 0,
            "evidence_refs": ["evidence-test-output"],
            "oracle": {
                "kind": "test-suite",
                "independent": True,
                "description": "An independently derived behavior suite.",
            },
        }
    ]
    bundle["constraints"][0]["status"] = "satisfied"
    bundle["constraints"][0]["evidence_refs"] = ["evidence-test-output"]
    bundle["confidence"] = {
        "level": "high",
        "score": 0.95,
        "rationale": "All claims, mandatory tests, and constraints are covered.",
        "factors": ["complete-coverage", "independent-oracle"],
        "coverage": {
            "claims_supported": 1,
            "claims_total": 1,
            "mandatory_tests_passed": 1,
            "mandatory_tests_total": 1,
            "constraints_satisfied": 1,
            "constraints_total": 1,
        },
    }
    bundle["trace"]["events"] = [
        {
            "sequence": 1,
            "timestamp": "2026-08-08T13:00:01Z",
            "actor": "release-verifier",
            "action": "recorded release test receipt",
            "input_refs": [],
            "output_refs": ["evidence-test-output"],
            "previous_hash": None,
            "event_hash": None,
        }
    ]
    bundle["limitations"] = []
    bundle["integrity"] = {}
    return bundle


class SealingTests(unittest.TestCase):
    def test_hash_file_streams_real_file_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "receipt.txt"
            path.write_bytes(b"PASS\n")

            digest, size = hash_file(path)

            self.assertEqual(digest, hashlib.sha256(b"PASS\n").hexdigest())
            self.assertEqual(size, 5)

    def test_seal_populates_digests_trace_chain_and_bundle_hash_without_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "evidence.txt").write_text("PASS\n", encoding="utf-8")
            original = passing_bundle()
            before = copy.deepcopy(original)

            sealed = seal_bundle(original, root)

            self.assertEqual(original, before)
            self.assertEqual(sealed["evidence"][0]["size"], 5)
            self.assertRegex(sealed["evidence"][0]["sha256"], r"^[a-f0-9]{64}$")
            self.assertIsNone(sealed["trace"]["events"][0]["previous_hash"])
            self.assertRegex(sealed["trace"]["events"][0]["event_hash"], r"^[a-f0-9]{64}$")
            self.assertEqual(
                sealed["integrity"]["bundle_hash"], compute_bundle_hash(sealed)
            )
            report = validate_bundle(sealed, root, require_pass=True)
            self.assertTrue(report.valid, report.issues)
            self.assertTrue(report.accepted)

    def test_parent_traversal_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "root"
            root.mkdir()
            (Path(temporary) / "outside.txt").write_text("secret", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "escape"):
                seal_bundle(passing_bundle("../outside.txt"), root)

    def test_symlink_escape_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            root = base / "root"
            root.mkdir()
            outside = base / "outside.txt"
            outside.write_text("secret", encoding="utf-8")
            (root / "evidence.txt").symlink_to(outside)

            with self.assertRaisesRegex(ValueError, "escape"):
                seal_bundle(passing_bundle(), root)

    def test_tampered_evidence_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            evidence = root / "evidence.txt"
            evidence.write_text("PASS\n", encoding="utf-8")
            sealed = seal_bundle(passing_bundle(), root)
            evidence.write_text("FAIL\n", encoding="utf-8")

            report = validate_bundle(sealed, root, require_pass=True)

            self.assertIn("evidence_digest_mismatch", {item.code for item in report.issues})

    def test_tampered_trace_event_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "evidence.txt").write_text("PASS\n", encoding="utf-8")
            sealed = seal_bundle(passing_bundle(), root)
            sealed["trace"]["events"][0]["action"] = "rewritten action"

            report = validate_bundle(sealed, root, require_pass=True)

            self.assertIn("event_hash_mismatch", {item.code for item in report.issues})

    def test_tampered_bundle_field_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "evidence.txt").write_text("PASS\n", encoding="utf-8")
            sealed = seal_bundle(passing_bundle(), root)
            sealed["result"]["summary"] = "Changed after sealing."

            report = validate_bundle(sealed, root, require_pass=True)

            self.assertIn("bundle_hash_mismatch", {item.code for item in report.issues})


if __name__ == "__main__":
    unittest.main()
