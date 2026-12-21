# Contributing to MNEMOS

Issues and pull requests are welcome, especially ones that make an invariant harder to break.

## Dev setup

Docker with Compose v2, Python 3.11+, [uv](https://docs.astral.sh/uv/), Node 20+ and pnpm.

```bash
git clone https://github.com/zwanski2019/MNEMOS
cd MNEMOS
cp .env.example .env
make install          # pnpm + .venv with packages/memory, packages/recon, apps/gateway
make db-up            # local CockroachDB, NATS, MinIO
make migrate
```

## Before you open a PR

```bash
make lint                 # compile check of the Python packages
make test                 # full suite against the LOCAL cluster
make verify-invariants
.venv/bin/python examples/offline_scan.py
pnpm lint                 # Mission Control
```

Without a running CockroachDB most tests skip; CI runs the database-free part and the offline scanner demo. Run `make test` locally against `make db-up` before you push.

`make test` is pinned to the local cluster on purpose: tests create and delete fixture targets. Never point it at a shared or demo cluster.

## Ground rules

- `commit_finding` stays the only write path to `findings`. New write paths need the dedup and scope gates and a test that proves it.
- Scope checks fail closed. Any error path in `check_scope` must return "deny".
- Grants on `audit_log` and `scope_decisions` stay `SELECT, INSERT`. A migration that adds `UPDATE` or `DELETE` there will not be merged.
- No model in the scanner hot path: the same bytes must give the same observations.
- Fixtures use the `*.mnemos.test` sandbox. Never commit real targets, keys or cluster DSNs.

Security issues go through [private vulnerability reporting](https://github.com/zwanski2019/MNEMOS/security/advisories/new). See [SECURITY.md](SECURITY.md).

By contributing you agree that your work is released under the [MIT license](LICENSE).
