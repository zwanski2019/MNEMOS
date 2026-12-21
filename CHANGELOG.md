# Changelog

Dates are commit dates. There are no tagged releases yet.

## Unreleased

### Added

- README in the house layout with a real offline scanner demo, CONTRIBUTING, SECURITY, issue forms, PR template and CI.
- `examples/offline_scan.py`: runs the deterministic scanner over the sandbox with no database or network.

### Fixed

- `packages/memory` now declares its `cryptography` dependency (used by the covenant module); `make install` also installs `httpx` for the gateway tests.

## 2026-07-27

### Added

- Memory core, gateway and the end-to-end recon cycle.
- CockroachDB Cloud Managed MCP Server config; cycle verified on CockroachDB Cloud.
- Raw artifact bodies stored in Amazon S3, content address in CockroachDB.
- Mission Control reads live CockroachDB instead of fixtures.
- Intelligence: confidence decay, regression detection, correlation and time travel.
- Accounts, a 5-day trial and a write-only paywall; sign-in page.
- Epistemic state per finding: confidence as a belief that updates.
- Cognition: the agent stops and escalates when it cannot proceed honestly.
- Accountability: every scan bound to a signed covenant receipt and a live scope grant.

### Fixed

- Status pill reads real spend instead of a hardcoded figure.
- Nav rail alignment; tests pinned away from the live cluster.

## 2026-07-06

### Added

- Repository initialised: Mission Control UI and monorepo scaffold.
- Build contract (`CLAUDE.md`), Vercel deploy config and the live demo link.

### Fixed

- Next.js bumped 15.1.6 → 15.5.20 and postcss pinned ≥ 8.5.10 to clear advisories.
