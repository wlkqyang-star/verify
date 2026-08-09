from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "source_manifest.py"


class SourceManifestTests(unittest.TestCase):
    def test_manifest_is_sorted_deterministic_and_excludes_generated_state(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "z.txt").write_text("z\n", encoding="utf-8")
            (root / "a.txt").write_text("a\n", encoding="utf-8")
            (root / ".git").mkdir()
            (root / ".git" / "config").write_text("private", encoding="utf-8")
            (root / "proof").mkdir()
            (root / "proof" / "receipt.txt").write_text("generated", encoding="utf-8")
            (root / "__pycache__").mkdir()
            (root / "__pycache__" / "cache.pyc").write_bytes(b"cache")
            output = root / "proof" / "source-manifest.sha256"

            first = subprocess.run(
                [sys.executable, str(SCRIPT), str(root), "--output", str(output)],
                text=True,
                capture_output=True,
                check=False,
            )
            first_content = output.read_text(encoding="utf-8") if output.exists() else ""
            second = subprocess.run(
                [sys.executable, str(SCRIPT), str(root), "--output", str(output)],
                text=True,
                capture_output=True,
                check=False,
            )

            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertEqual(first_content, output.read_text(encoding="utf-8"))
            paths = [line.split("  ", 1)[1] for line in first_content.splitlines()]
            self.assertEqual(paths, ["a.txt", "z.txt"])


if __name__ == "__main__":
    unittest.main()
