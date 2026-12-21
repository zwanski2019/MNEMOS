# Security policy

## Reporting a vulnerability

Report security issues in MNEMOS (for example a way to write to `findings` without the dedup and scope gates, a scope-guard bypass, a privilege that lets the app role rewrite `audit_log`, or an auth bypass in the gateway) through GitHub's [private vulnerability reporting](https://github.com/zwanski2019/MNEMOS/security/advisories/new). Please do not open a public issue.

Include the commit you tested, steps to reproduce against the local stack (`make db-up`), and the impact. Expect a first reply within a week.

## Scope

In scope: code and migrations in this repository and the Mission Control deployment. Out of scope: CockroachDB, AWS and other third-party services themselves; report those to their vendors.
