#!/usr/bin/env python3
"""Create a deterministic SHA-256 manifest for publishable source files."""

from __future__ import annotations

import argparse
import hashlib
import os
import tempfile
from pathlib import Path


EXCLUDED_PARTS = {
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".venv",
    "venv",
    "build",
    "dist",
    "proof",
}
EXCLUDED_NAMES = {"acceptance.json", ".DS_Store"}
EXCLUDED_SUFFIXES = {".pyc", ".pyo", ".tmp"}


def digest_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def included(relative: Path) -> bool:
    return (
        not any(part in EXCLUDED_PARTS for part in relative.parts)
        and relative.name not in EXCLUDED_NAMES
        and relative.suffix not in EXCLUDED_SUFFIXES
    )


def build_manifest(root: Path) -> str:
    root = root.resolve()
    entries: list[tuple[str, str]] = []
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"source manifest refuses symlink: {path.relative_to(root)}")
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        if included(relative):
            entries.append((relative.as_posix(), digest_file(path)))
    entries.sort()
    return "".join(f"{digest}  {name}\n" for name, digest in entries)


def write_atomic(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            "w",
            encoding="utf-8",
            dir=path.parent,
            prefix=f".{path.name}.",
            suffix=".tmp",
            delete=False,
        ) as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
            temporary_name = stream.name
        os.replace(temporary_name, path)
    finally:
        if temporary_name is not None and Path(temporary_name).exists():
            Path(temporary_name).unlink()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        manifest = build_manifest(args.root)
        write_atomic(args.output, manifest)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"error: {exc}\n")
    print(f"MANIFEST_FILES={len(manifest.splitlines())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
