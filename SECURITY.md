# Security Policy

## Supported versions

Security fixes are applied to the latest minor release. Until 1.0, compatibility may change only with an explicit schema-version decision.

## Reporting a vulnerability

Do not post exploit details in a public issue. Use the repository host’s private security advisory feature and include:

- affected version and command;
- a minimal proof bundle or reproduction;
- expected and observed behavior;
- impact on path containment, integrity, decision semantics, or data exposure;
- whether public disclosure is already known.

Maintainers should acknowledge a report within seven days, provide a triage decision within fourteen days, and coordinate disclosure after a fix is available. These are response targets, not a warranty.

## High-priority issues

- evidence path escape or unintended file disclosure;
- validation that executes bundle-supplied commands;
- a forged `PASS` accepted despite failed mandatory gates;
- digest, trace, or bundle-hash bypass;
- canonicalization differences that permit conflicting interpretations;
- publication of credentials or personal data in shipped examples or receipts.
