# Contributing

Thank you for improving Open Verify.

## Development setup

Use Python 3.10 or newer. Runtime code must stay within the standard library.

```bash
python -m pip install -e .
PYTHONPATH=src python -m unittest discover -s tests -v
```

## Change process

1. Open an issue for protocol or schema changes so compatibility can be discussed first.
2. Add a test that fails for the missing or incorrect behavior.
3. Implement the smallest compatible change.
4. Run the full suite and validate the minimal example.
5. Update the English and Chinese documentation when user-visible behavior changes.
6. Include exact test commands and results in the pull request.

Protocol changes must state their effect on existing proof bundles, canonicalization, hashes, decision semantics, and security assumptions. New fields require a schema and specification update. Do not weaken an existing validation rule under the same schema version.

## Pull request checklist

- Tests demonstrate the behavior and fail without the production change.
- Public files contain no credentials, personal paths, private identifiers, build caches, or generated metadata.
- Examples remain sealed and valid.
- Runtime dependency count remains zero, or the proposal explains why that invariant must change.
- Documentation distinguishes integrity from real-world truth.

By contributing, you agree that your contribution is licensed under Apache-2.0.
