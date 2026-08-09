from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.test_sealing import passing_bundle


ROOT = Path(__file__).resolve().parents[1]


def run_cli(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(ROOT / "src")
    return subprocess.run(
        [sys.executable, "-m", "open_verify", *args],
        cwd=cwd or ROOT,
        env=environment,
        text=True,
        capture_output=True,
        check=False,
    )


class CliTests(unittest.TestCase):
    def test_scaffold_creates_complete_inconclusive_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "proof.json"

            result = run_cli(
                "scaffold",
                str(output),
                "--subject",
                "demo-artifact",
                "--version",
                "1.0.0",
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            bundle = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(bundle["result"]["decision"], "INCONCLUSIVE")
            self.assertEqual(bundle["confidence"]["level"], "insufficient")
            self.assertTrue(
                {"result", "evidence", "tests", "constraints", "confidence", "trace"}
                <= bundle.keys()
            )

    def test_scaffold_refuses_to_overwrite_without_force(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "proof.json"
            output.write_text("keep", encoding="utf-8")

            result = run_cli(
                "scaffold", str(output), "--subject", "demo", "--version", "1"
            )

            self.assertEqual(result.returncode, 2)
            self.assertEqual(output.read_text(encoding="utf-8"), "keep")

    def test_validate_json_distinguishes_valid_from_release_accepted(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "proof.json"
            scaffold = run_cli(
                "scaffold", str(output), "--subject", "demo", "--version", "1"
            )
            self.assertEqual(scaffold.returncode, 0, scaffold.stderr)

            valid = run_cli("validate", str(output), "--json")
            gated = run_cli("validate", str(output), "--json", "--require-pass")

            self.assertEqual(valid.returncode, 0, valid.stderr)
            self.assertFalse(json.loads(valid.stdout)["accepted"])
            self.assertEqual(gated.returncode, 1, gated.stderr)

    def test_seal_then_validate_passing_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            proof = root / "proof.json"
            (root / "evidence.txt").write_text("PASS\n", encoding="utf-8")
            proof.write_text(
                json.dumps(passing_bundle(), indent=2) + "\n", encoding="utf-8"
            )

            sealed = run_cli("seal", str(proof), "--root", str(root))
            validated = run_cli(
                "validate", str(proof), "--root", str(root), "--require-pass"
            )

            self.assertEqual(sealed.returncode, 0, sealed.stderr)
            self.assertEqual(validated.returncode, 0, validated.stderr)
            self.assertIn("PASS", validated.stdout)

    def test_summary_leads_with_decision_and_confidence(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            proof = Path(temporary) / "proof.json"
            run_cli("scaffold", str(proof), "--subject", "demo", "--version", "1")

            result = run_cli("summary", str(proof))

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(result.stdout.startswith("INCONCLUSIVE | valid"))
            self.assertIn("confidence=insufficient", result.stdout)

    def test_hash_prints_sha256_size_and_path(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "data.txt"
            path.write_text("hello\n", encoding="utf-8")

            result = run_cli("hash", str(path))

            self.assertEqual(result.returncode, 0, result.stderr)
            digest, size, shown_path = result.stdout.strip().split("  ", 2)
            self.assertRegex(digest, r"^[a-f0-9]{64}$")
            self.assertEqual(size, "6")
            self.assertEqual(shown_path, str(path))

    def test_invalid_json_returns_usage_error_code(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            proof = Path(temporary) / "proof.json"
            proof.write_text("{", encoding="utf-8")

            result = run_cli("validate", str(proof))

            self.assertEqual(result.returncode, 2)
            self.assertIn("invalid JSON", result.stderr)


if __name__ == "__main__":
    unittest.main()
