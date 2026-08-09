"""Content hashing, trace chaining, and proof bundle sealing."""

from __future__ import annotations

import copy
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .canonical import canonical_bytes, sha256_hex


def hash_file(path: Path) -> tuple[str, int]:
    """Return the SHA-256 digest and byte size of a regular file."""
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def resolve_evidence_path(root: Path, relative: str) -> Path:
    """Resolve an evidence path while preventing absolute paths and root escape."""
    candidate_path = Path(relative)
    if candidate_path.is_absolute():
        raise ValueError(f"evidence path must be relative and cannot escape root: {relative}")
    root_resolved = root.resolve()
    try:
        candidate = (root_resolved / candidate_path).resolve(strict=True)
    except OSError as exc:
        raise ValueError(f"evidence path does not exist: {relative}") from exc
    if not candidate.is_relative_to(root_resolved):
        raise ValueError(f"evidence path cannot escape root: {relative}")
    if not candidate.is_file():
        raise ValueError(f"evidence path is not a regular file: {relative}")
    return candidate


def compute_event_hash(event: dict[str, Any]) -> str:
    """Hash an event without its self-referential event_hash field."""
    payload = copy.deepcopy(event)
    payload.pop("event_hash", None)
    return sha256_hex(canonical_bytes(payload))


def compute_bundle_hash(bundle: dict[str, Any]) -> str:
    """Hash a bundle without its self-referential integrity.bundle_hash field."""
    payload = copy.deepcopy(bundle)
    integrity = payload.setdefault("integrity", {})
    if isinstance(integrity, dict):
        integrity.pop("bundle_hash", None)
    return sha256_hex(canonical_bytes(payload))


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def seal_bundle(bundle: dict[str, Any], root: Path) -> dict[str, Any]:
    """Return a sealed deep copy; never execute commands or mutate the input."""
    sealed = copy.deepcopy(bundle)
    evidence_records = sealed.get("evidence", [])
    if not isinstance(evidence_records, list):
        raise ValueError("evidence must be an array before sealing")
    for evidence in evidence_records:
        if not isinstance(evidence, dict):
            raise ValueError("each evidence item must be an object")
        relative = evidence.get("path")
        if isinstance(relative, str):
            digest, size = hash_file(resolve_evidence_path(root, relative))
            evidence["sha256"] = digest
            evidence["size"] = size
        elif "uri" in evidence and not {
            "sha256",
            "size",
        }.issubset(evidence):
            raise ValueError("external evidence requires a caller-supplied sha256 and size")

    trace = sealed.get("trace")
    if not isinstance(trace, dict) or not isinstance(trace.get("events"), list):
        raise ValueError("trace.events must be an array before sealing")
    previous_hash: str | None = None
    for expected_sequence, event in enumerate(trace["events"], start=1):
        if not isinstance(event, dict):
            raise ValueError("each trace event must be an object")
        if event.get("sequence") != expected_sequence:
            raise ValueError("trace event sequence must be contiguous and start at 1")
        event["previous_hash"] = previous_hash
        event["event_hash"] = compute_event_hash(event)
        previous_hash = event["event_hash"]

    integrity = sealed.setdefault("integrity", {})
    if not isinstance(integrity, dict):
        raise ValueError("integrity must be an object before sealing")
    integrity["sealed_at"] = _utc_now()
    integrity["bundle_hash"] = compute_bundle_hash(sealed)
    return sealed
