from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schema" / "open-verify-proof-v1.schema.json"


class SchemaTests(unittest.TestCase):
    def test_normative_schema_declares_complete_six_part_contract(self) -> None:
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertEqual(schema["$id"], "urn:open-verify:proof:v1")
        self.assertEqual(schema["properties"]["schema_version"]["const"], "1.0")
        self.assertTrue(
            {
                "result",
                "evidence",
                "tests",
                "constraints",
                "confidence",
                "trace",
            }.issubset(schema["required"])
        )
        self.assertEqual(
            schema["$defs"]["decision"]["enum"],
            ["PASS", "FAIL", "INCONCLUSIVE"],
        )

    def test_schema_required_sections_match_validator_contract(self) -> None:
        from open_verify.validation import REQUIRED_SECTIONS

        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

        self.assertEqual(set(schema["required"]), set(REQUIRED_SECTIONS))


if __name__ == "__main__":
    unittest.main()
