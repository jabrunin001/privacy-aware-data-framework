# Architecture: Design Choices

## Deterministic tokens, not random tokens

Random tokens break joins. If `customers.email` becomes `tok_random_A` and `orders.email` becomes `tok_random_B`, the join is broken even though the underlying values are identical. Deterministic tokens (a sha256 of `pii_type || raw_value`) preserve join keys. Same email always becomes the same token.

The trade-off: deterministic tokens are vulnerable to dictionary attacks if the attacker has the vault. Real production deployments use HMAC with a key kept separately from the vault. This demo uses sha256 directly; the methodology is the same.

## Separate `tokenized` schema, not in-place replacement

The `raw` schema keeps the original PII. The `tokenized` schema is what every downstream consumer reads. dbt models point at `tokenized.*` and structurally can't see PII.

Why not just drop the raw schema after tokenization? Two reasons:
1. The DSR needs to look up a customer's PII values to call `vault.forget()`.
2. In real deployments, the raw schema lives in a more locked-down region (S3 with KMS, role-based access at the bucket level). Keeping it as a separate schema in the demo mirrors that separation.

## Policy as YAML, not code

The policy is declarative because it crosses domain boundaries — privacy officers, legal, and engineers all read and edit it. YAML is reviewable in a PR. Once it's code (Python functions), only engineers can change it.

The policy also gets versioned with the rest of the repo, which means a deletion bug introduced today is reproducible six months from now using `git blame` on the policy file.

## Dynamic local fallback lineage

To guarantee cross-platform execution on environments where Docker / Marquez is not installed (e.g. Windows without WSL), we implemented a custom OpenLineage emitter. It parses dbt's compiled execution metadata (`manifest.json` and `run_results.json`), converts it to the OpenLineage JSON spec, and logs it to a local `data/lineage/events.jsonl` file.

A Mermaid compiler (`scripts/visualize_lineage.py`) then reads these events and outputs a dynamic column-level flow diagram in `docs/lineage.md`. This delivers robust lineage tracking without any container overhead.

## What's intentionally missing

- **Right to data portability.** GDPR Article 20 — export the user's data in a structured format. Same lineage, same target-table walk, just emit instead of delete. Trivial to add; out of scope for the demo.
- **Right to rectification.** Same shape as DSR, but updates instead of deletes. Add in the next iteration.
- **Pseudonymization vs anonymization distinction.** Tokens are pseudonymous (reversible via vault). True anonymization (k-anonymity, differential privacy) is a different problem; this framework is about pseudonymous + reversible.
- **Cross-team access controls.** The policy declares `access_roles` but enforcement against a real auth system is out of scope.
- **Time-bound retention enforcement.** The policy declares `retention_days` but a cron-style "delete rows older than N days" runner isn't built.
