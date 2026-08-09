"""Command-line interface for Open Verify."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from .sealing import hash_file, seal_bundle
from .validation import ValidationReport, validate_bundle


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _slug(value: str) -> str:
    normalized = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return normalized or "subject"


def scaffold_bundle(subject: str, version: str, producer: str) -> dict[str, Any]:
    """Create an honest, complete draft that starts as INCONCLUSIVE."""
    now = _utc_now()
    return {
        "schema_version": "1.0",
        "subject": {"name": subject, "version": version},
        "result": {
            "decision": "INCONCLUSIVE",
            "summary": "Verification evidence has not been collected.",
            "claims": [
                {
                    "id": "claim-primary-result",
                    "statement": "The primary result satisfies its declared contract.",
                    "status": "unresolved",
                    "evidence_refs": [],
                    "test_refs": ["test-primary-acceptance"],
                    "constraint_refs": ["constraint-declared-scope"],
                }
            ],
        },
        "evidence": [],
        "tests": [
            {
                "id": "test-primary-acceptance",
                "name": "Primary acceptance test",
                "status": "not_run",
                "mandatory": True,
                "command": "",
                "started_at": now,
                "finished_at": now,
                "evidence_refs": [],
                "oracle": {
                    "kind": "unassigned",
                    "independent": False,
                    "description": "An independent oracle has not been selected.",
                },
            }
        ],
        "constraints": [
            {
                "id": "constraint-declared-scope",
                "statement": "The result remains within its declared scope and limits.",
                "status": "unknown",
                "evidence_refs": [],
            }
        ],
        "confidence": {
            "level": "insufficient",
            "score": 0.0,
            "rationale": "No acceptance evidence has been collected.",
            "factors": ["draft-state"],
            "coverage": {
                "claims_supported": 0,
                "claims_total": 1,
                "mandatory_tests_passed": 0,
                "mandatory_tests_total": 1,
                "constraints_satisfied": 0,
                "constraints_total": 1,
            },
        },
        "trace": {
            "run_id": f"run-{_slug(subject)}",
            "created_at": now,
            "producer": {"name": producer, "version": "1.0"},
            "events": [],
        },
        "limitations": ["Verification has not run."],
        "integrity": {},
    }


def _load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {path}: {exc.msg}") from exc
    except OSError as exc:
        raise ValueError(f"cannot read {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"proof bundle must be a JSON object: {path}")
    return value


def _write_json_atomic(path: Path, value: dict[str, Any], force: bool = True) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not force:
        raise ValueError(f"refusing to overwrite existing file: {path}")
    payload = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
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
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
            temporary_name = stream.name
        os.replace(temporary_name, path)
    finally:
        if temporary_name is not None and Path(temporary_name).exists():
            Path(temporary_name).unlink()


def _root_for(bundle_path: Path, root_argument: str | None) -> Path:
    return Path(root_argument).resolve() if root_argument else bundle_path.parent.resolve()


def _print_report(report: ValidationReport, as_json: bool) -> None:
    if as_json:
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
        return
    confidence = "unknown"
    print(
        f"{report.decision or 'UNKNOWN'} | "
        f"{'valid' if report.valid else 'invalid'} | "
        f"accepted={'yes' if report.accepted else 'no'} | issues={len(report.issues)}"
    )
    for issue in report.issues:
        print(f"- {issue.code} at {issue.path}: {issue.message}", file=sys.stderr)


def _cmd_scaffold(args: argparse.Namespace) -> int:
    output = Path(args.output)
    bundle = scaffold_bundle(args.subject, args.version, args.producer)
    _write_json_atomic(output, bundle, force=args.force)
    print(f"created {output}")
    return 0


def _cmd_seal(args: argparse.Namespace) -> int:
    bundle_path = Path(args.bundle)
    root = _root_for(bundle_path, args.root)
    sealed = seal_bundle(_load_json(bundle_path), root)
    report = validate_bundle(sealed, root)
    if not report.valid:
        _print_report(report, args.json)
        return 2
    _write_json_atomic(bundle_path, sealed)
    if args.json:
        print(json.dumps({"sealed": str(bundle_path), "integrity": sealed["integrity"]}, indent=2))
    else:
        print(f"sealed {bundle_path} {sealed['integrity']['bundle_hash']}")
    return 0


def _cmd_validate(args: argparse.Namespace) -> int:
    bundle_path = Path(args.bundle)
    bundle = _load_json(bundle_path)
    report = validate_bundle(bundle, _root_for(bundle_path, args.root), args.require_pass)
    _print_report(report, args.json)
    if not report.valid:
        return 2
    if args.require_pass and not report.accepted:
        return 1
    return 0


def _cmd_summary(args: argparse.Namespace) -> int:
    bundle_path = Path(args.bundle)
    bundle = _load_json(bundle_path)
    report = validate_bundle(bundle, _root_for(bundle_path, args.root))
    confidence = bundle.get("confidence", {}).get("level", "unknown")
    print(
        f"{report.decision or 'UNKNOWN'} | "
        f"{'valid' if report.valid else 'invalid'} | "
        f"confidence={confidence} | issues={len(report.issues)}"
    )
    for issue in report.issues:
        print(f"- {issue.code} at {issue.path}: {issue.message}", file=sys.stderr)
    return 0 if report.valid else 2


def _cmd_hash(args: argparse.Namespace) -> int:
    path = Path(args.path)
    if not path.is_file():
        raise ValueError(f"not a regular file: {path}")
    digest, size = hash_file(path)
    print(f"{digest}  {size}  {path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="open-verify",
        description="Create and validate proof-carrying AI output bundles.",
    )
    parser.add_argument("--version", action="version", version="open-verify 0.1.0")
    subparsers = parser.add_subparsers(dest="command", required=True)

    scaffold = subparsers.add_parser("scaffold", help="create an inconclusive draft")
    scaffold.add_argument("output")
    scaffold.add_argument("--subject", required=True)
    scaffold.add_argument("--version", required=True)
    scaffold.add_argument("--producer", default="open-verify-user")
    scaffold.add_argument("--force", action="store_true")
    scaffold.set_defaults(handler=_cmd_scaffold)

    seal = subparsers.add_parser("seal", help="hash evidence and freeze a bundle")
    seal.add_argument("bundle")
    seal.add_argument("--root")
    seal.add_argument("--json", action="store_true")
    seal.set_defaults(handler=_cmd_seal)

    validate = subparsers.add_parser("validate", help="validate a proof bundle")
    validate.add_argument("bundle")
    validate.add_argument("--root")
    validate.add_argument("--require-pass", action="store_true")
    validate.add_argument("--json", action="store_true")
    validate.set_defaults(handler=_cmd_validate)

    summary = subparsers.add_parser("summary", help="print a compact verdict")
    summary.add_argument("bundle")
    summary.add_argument("--root")
    summary.set_defaults(handler=_cmd_summary)

    hash_parser = subparsers.add_parser("hash", help="calculate a file digest")
    hash_parser.add_argument("path")
    hash_parser.set_defaults(handler=_cmd_hash)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
        return int(args.handler(args))
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
