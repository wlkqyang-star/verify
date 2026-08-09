from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from open_verify.validation import validate_bundle


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skill" / "open-verify" / "SKILL.md"


def public_text_files() -> list[Path]:
    suffixes = {".md", ".py", ".toml", ".json", ".yml", ".yaml", ".txt"}
    return [
        path
        for path in ROOT.rglob("*")
        if path.is_file()
        and path.suffix.lower() in suffixes
        and ".git" not in path.parts
        and "__pycache__" not in path.parts
    ]


class DistributionTests(unittest.TestCase):
    def test_release_contains_expected_public_files(self) -> None:
        required = {
            "README.md",
            "README.zh-CN.md",
            "LICENSE",
            "NOTICE",
            "CONTRIBUTING.md",
            "SECURITY.md",
            "CODE_OF_CONDUCT.md",
            "docs/specification.md",
            "docs/threat-model.md",
            "schema/open-verify-proof-v1.schema.json",
            "skill/open-verify/SKILL.md",
            "skill/open-verify/references/proof-contract.md",
            ".github/workflows/ci.yml",
        }

        missing = sorted(path for path in required if not (ROOT / path).is_file())

        self.assertEqual(missing, [])

    def test_skill_frontmatter_is_portable_and_discoverable(self) -> None:
        text = SKILL.read_text(encoding="utf-8")
        parts = text.split("---", 2)

        self.assertEqual(parts[1].strip().splitlines()[0], "name: open-verify")
        description = next(
            line.removeprefix("description: ")
            for line in parts[1].splitlines()
            if line.startswith("description: ")
        )
        self.assertTrue(description.startswith("Use when"))
        self.assertIn("evidence", description.lower())
        self.assertIn("confidence", description.lower())
        self.assertLessEqual(len(text.split()), 500)

    def test_evaluation_corpus_covers_pressure_and_success_cases(self) -> None:
        cases = json.loads((ROOT / "evals" / "cases.json").read_text(encoding="utf-8"))

        self.assertGreaterEqual(len(cases), 6)
        identifiers = {case["id"] for case in cases}
        self.assertTrue(
            {
                "unsupported-pass",
                "missing-evidence",
                "invalid-test",
                "unknown-constraint",
                "tampered-file",
                "valid-release",
            }
            <= identifiers
        )
        self.assertTrue(all("expected" in case and "prompt" in case for case in cases))

    def test_minimal_example_is_a_sealed_passing_bundle(self) -> None:
        example_root = ROOT / "examples" / "minimal"
        bundle = json.loads((example_root / "proof.json").read_text(encoding="utf-8"))

        report = validate_bundle(bundle, example_root, require_pass=True)

        self.assertTrue(report.valid, report.issues)
        self.assertTrue(report.accepted)

    def test_invalid_examples_are_rejected_for_the_named_reason(self) -> None:
        invalid_root = ROOT / "examples" / "invalid"
        expected_codes = {
            "unsupported-pass.json": "pass_with_unverified_claim",
            "dangling-reference.json": "unresolved_reference",
            "path-traversal.json": "unsafe_evidence_path",
        }

        for name, expected_code in expected_codes.items():
            with self.subTest(name=name):
                bundle = json.loads((invalid_root / name).read_text(encoding="utf-8"))
                report = validate_bundle(bundle, invalid_root)
                self.assertFalse(report.valid)
                self.assertIn(expected_code, {issue.code for issue in report.issues})

    def test_readme_quick_start_uses_all_core_commands(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")

        for command in ("scaffold", "seal", "validate", "summary", "hash"):
            self.assertIn(f"open-verify {command}", readme)
        self.assertIn(
            "result + evidence + tests + constraints + confidence + traceability",
            readme,
        )

    def test_pyproject_uses_spdx_without_legacy_license_classifier(self) -> None:
        metadata = (ROOT / "pyproject.toml").read_text(encoding="utf-8")

        self.assertIn('license = "Apache-2.0"', metadata)
        self.assertIn('license-files = ["LICENSE", "NOTICE"]', metadata)
        self.assertNotIn('"License ::', metadata)

    def test_public_text_has_no_private_paths_credentials_or_forbidden_branding(self) -> None:
        forbidden_brand = "co" + "dex"
        home_prefix = "/" + "Users" + "/"
        token_prefix = "s" + "k-"
        token_pattern = re.compile(rf"\b{re.escape(token_prefix)}[A-Za-z0-9_-]{{12,}}")
        findings: list[str] = []
        for path in public_text_files():
            content = path.read_text(encoding="utf-8", errors="ignore")
            lowered = content.lower()
            if forbidden_brand in lowered:
                findings.append(f"forbidden brand in {path.relative_to(ROOT)}")
            if home_prefix in content:
                findings.append(f"private absolute path in {path.relative_to(ROOT)}")
            if token_pattern.search(content):
                findings.append(f"credential-like token in {path.relative_to(ROOT)}")

        self.assertEqual(findings, [])


if __name__ == "__main__":
    unittest.main()
