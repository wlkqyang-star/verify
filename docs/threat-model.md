# Threat Model

## Security goal

Open Verify makes proof bundles tamper-evident, reference-complete, decision-consistent, and explicit about limitations. It is a verification envelope, not a universal truth oracle.

## Protected assets

- Integrity of local evidence receipts after sealing
- Integrity and ordering of trace events
- Integrity of the final canonical proof bundle
- Correct mapping between claims, tests, constraints, and evidence
- Honest distinction among passing, failing, invalid, and unrun tests
- Honest confidence and coverage reporting
- Containment of local evidence reads within a declared root

## Adversaries and failures in scope

| Threat | Control |
|---|---|
| Evidence bytes change after evaluation | SHA-256 and size are recomputed |
| A result references nonexistent evidence | All identifiers and references are resolved |
| A passing label hides failed or missing gates | Cross-field decision rules reject the bundle |
| A difficult constraint is silently ignored | Consumers require an explicit constraint contract before execution |
| Trace events are inserted, deleted, reordered, or edited | Sequence and chained event hashes are recomputed |
| Bundle fields change after sealing | Canonical bundle hash is recomputed |
| A path reads outside the evidence root | Absolute paths, traversal, and symlink escapes are rejected |
| A command in a bundle is malicious | Validation never executes embedded commands |
| An infrastructure setup failure is counted as a product result | Test status has a distinct `invalid` state |

## Out of scope for version 1

- Proving that a human, website, model, sensor, or external service told the truth
- Authenticating the identity of the producer
- Protecting a bundle against an attacker who can replace both artifact and trusted digest
- Guaranteeing reproducible behavior across undeclared environments
- Preventing collusion between executor and purported verifier
- Remote evidence availability or immutability
- Confidential evidence encryption or access control

Use digital signatures, hardware-backed identity, trusted timestamps, transparency logs, reproducible builds, independent organizations, or domain-specific audits when these risks matter.

## Trust decisions for consumers

Before accepting a valid bundle, a consumer should decide:

1. Whether the subject identity and digest match the intended target.
2. Whether the evidence producers and external sources are trusted.
3. Whether the selected tests cover the real contract and threat surface.
4. Whether the claimed independent oracle is actually independent.
5. Whether the confidence level is adequate for the decision’s risk.
6. Whether stated limitations require additional validation.

## Safe disclosure

Proof bundles often contain logs and command receipts. Remove secrets and personal data before publication, but do not disguise the origin or fabricate replacement provenance. Prefer minimal receipts that preserve the relevant assertion, timestamp, tool version, exit status, and digest.
