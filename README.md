# MNEMOS

**An autonomous reconnaissance agent whose memory is the product.** It recalls every prior run from CockroachDB, refuses to write a finding it has already seen, and fails closed on scope, so a second scan of the same estate reports only what changed. Built for the **CockroachDB × AWS Hackathon: Build with Agentic Memory**.

[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](packages/memory/pyproject.toml)
[![CockroachDB vector index](https://img.shields.io/badge/CockroachDB-vector_index-6933FF.svg)](packages/memory/migrations)
[![AWS Bedrock + S3](https://img.shields.io/badge/AWS-Bedrock_%2B_S3-FF9900.svg)](#aws-services-used)
[![Next.js 15](https://img.shields.io/badge/Next.js-15-black.svg)](apps/web)
[![CI](https://github.com/zwanski2019/MNEMOS/actions/workflows/ci.yml/badge.svg)](https://github.com/zwanski2019/MNEMOS/actions/workflows/ci.yml)
[![Last commit](https://img.shields.io/github/last-commit/zwanski2019/MNEMOS)](https://github.com/zwanski2019/MNEMOS/commits/main)
[![GitHub stars](https://img.shields.io/github/stars/zwanski2019/MNEMOS?style=social)](https://github.com/zwanski2019/MNEMOS/stargazers)

[Features](#features) • [Install](#install) • [Usage](#usage) • [How it works](#how-it-works) • [Contributing](#contributing)

**Live console:** https://mnemos-mission-control.vercel.app

![The MNEMOS scanner on the offline sandbox, pass 1 and pass 2](assets/demo.svg)

<sub>Real output of [`examples/offline_scan.py`](examples/offline_scan.py): the deterministic scanner stage over the offline sandbox corpus, no database or network. Pass 2 re-observes everything from pass 1 plus one new bundle. In the full cycle (`make demo`), memory is what stops those repeats from becoming findings again.</sub>

Point any autonomous scanner at a target twice and it re-reports the same subdomain, the same leaked key, the same stale endpoint, because every run starts from zero. Security teams are not drowning in missed findings. They are drowning in duplicates.

MNEMOS inverts that. CockroachDB is not a sink at the end of the pipeline; it decides whether the agent is allowed to act at all. **Take the memory away and MNEMOS does not degrade gracefully: it stops.**

## Features

- **Recall before reason.** Before the analyst forms an opinion, it vector-searches `embeddings` and `findings` across every prior session for the target.
- **Dedup before write.** A fingerprint gate, then a vector-similarity gate, inside `commit_finding`, the only write path to `findings`. No call site can skip them.
- **Deny by default.** `check_scope` returns `False` on any error, including an unreachable database. Scope is immutable data in `scope_decisions`, not a config flag.
- **Append-only audit, enforced by the database.** The app role has `SELECT, INSERT` on `audit_log` and `scope_decisions`. No `UPDATE`, no `DELETE`.
- **Read-only analyst.** The LLM principal (`mnemos_analyst_ro`) is `SELECT`-only everywhere: it can recall memory but cannot write to it.
- **Cost ceiling per run,** read from the committed running total in `agent_runs`, not an in-process counter.
- **Operator accountability.** Every scan row carries NOT NULL foreign keys to a signed (Ed25519) covenant receipt and a scope grant with a mandatory expiry. See [`docs/security/operator-accountability.md`](docs/security/operator-accountability.md).
- **Epistemic state per finding.** Confidence is a belief updated in log-odds space from source reliability and evidence, separate from whether the issue still exists.
- **Memory-native intelligence.** Confidence decay (14-day half-life from last confirmation), regression detection when a fixed finding reappears, cross-target correlation, and point-in-time views.
- **Escalation as a success state.** When the agent cannot proceed honestly, the run stops as `escalated` for an operator to adjudicate, rather than producing confident output.
- **Honest console.** Mission Control reads live CockroachDB at request time through a `SELECT`-only role. When the database is unreachable it says `memory offline` instead of showing placeholder numbers.

## Install

You need Docker with Compose v2, Python 3.11+, [uv](https://docs.astral.sh/uv/), Node 20+ and pnpm.

```bash
git clone https://github.com/zwanski2019/MNEMOS
cd MNEMOS
cp .env.example .env
make install     # web + python workspaces
make db-up       # CockroachDB v25.3 + NATS + MinIO
make migrate     # idempotent schema + roles
```

No AWS account? Everything runs. With `MNEMOS_EMBEDDER=auto` and `MNEMOS_ANALYST=auto` (the default), MNEMOS probes AWS with one STS call and falls back to clearly labelled offline stand-ins if credentials are missing or rejected.

## Usage

**See it in 60 seconds**

```bash
make demo        # two passes over the same authorised sandbox
```

`make demo` runs the identical recon cycle twice. The second pass sees one genuinely new asset and an otherwise unchanged estate:

```
━━ 1 · first visit — nothing remembered yet ━━
    observations : 6
    written      : 6
    deduped      : 0

━━ 2 · second visit — same estate, one new bundle ━━
    observations : 10
    recalled     : 80   (prior context pulled from memory)
    written      : 4
    deduped      : 6    (blocked before write)

6 duplicate findings never reached the findings table.
They were stopped by a vector-similarity check against what pass 1 had
already written — recall from CockroachDB, not state held in this process.
```

Every number there is read back **out of CockroachDB** after the run. Nothing is accumulated in process memory, because the database *is* the agent's memory.

**Against CockroachDB Cloud**

The same command runs unchanged against a real cluster; only `DATABASE_URL` differs:

```bash
export DATABASE_URL='postgresql://user:pw@your-cluster.aws-eu-central-1.cockroachlabs.cloud:26257/mnemos?sslmode=verify-full'
make demo-cloud
```

Verified on **CockroachDB Cloud Basic, v26.2.1, AWS eu-central-1**: both migrations apply, `embeddings_vec` and `findings_vec` are created as distributed vector indexes, the append-only grants hold, and the full two-pass cycle completes in about 55 s.

**All targets**

| Target | What it does |
|---|---|
| `make install` | pnpm install + Python venv with the memory, recon and gateway packages |
| `make db-up` / `make db-down` | Local CockroachDB v25.3 (v25.2+ needed for vector indexing), NATS, MinIO |
| `make migrate` | Apply the memory schema and roles (idempotent) |
| `make demo` / `make demo-cloud` | Two-pass cycle, local or against CockroachDB Cloud + Bedrock |
| `make test` | Full suite, pinned to the local cluster by default |
| `make verify-invariants` | Prove the append-only, fail-closed and cost-ceiling guarantees from outside the app |
| `make gateway` | FastAPI gateway on :8080, OpenAPI at `/docs` |
| `make dev` | Mission Control on :3000 |
| `make lint` | Compile check of the Python packages |

The gateway's interesting responses are its refusals: `403` out of scope, `409` "memory already knew" (a success for the system), `402` when a write needs an active entitlement. Every `GET` is open; `POST /targets`, `/runs` and `/findings` need a session.

```
$ make verify-invariants
ERROR: user … does not have UPDATE privilege on relation scope_decisions
ERROR: user … does not have DELETE privilege on relation audit_log
```

**Configuration** (`.env`; nothing reads a secret from anywhere else)

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | CockroachDB DSN. Defaults to the local cluster. |
| `WEB_DATABASE_URL` | Read-only DSN (`mnemos_web_ro`) for Mission Control |
| `MNEMOS_EMBEDDER` | `bedrock` \| `offline` \| `auto` (default) |
| `MNEMOS_ANALYST` | `bedrock` \| `offline` \| `auto` (default) |
| `AWS_REGION`, `BEDROCK_*` | Bedrock model selection |
| `S3_ARTIFACT_BUCKET` | Bucket for content-addressed raw artifacts |
| `MNEMOS_COST_CEILING_USD` | Per-run halt threshold |

## How it works

```
scan → index → RECALL → reason → DEDUP → scope → write → audit
```

The ordering is the product, and it lives in one function ([`cycle.run_cycle`](packages/recon/mnemos_recon/cycle.py)) so there is one thing to review.

1. **Target + scope** are written to `targets` and `scope_decisions` in one transaction.
2. **Deterministic scanners** enumerate assets and parse JS bundles. No model in the hot path: the same bytes give the same observations, which is what makes dedup meaningful.
3. **Embed** every chunk with Bedrock Titan Text Embeddings V2 (1024-dim) into `embeddings`, behind CockroachDB's distributed vector index.
4. **RECALL** across `embeddings` and `findings` for every prior session of this target.
5. **DEDUP, then SCOPE, then WRITE**, all inside `commit_finding`.
6. **Audit**: `agent_runs` (tokens, cost, latency) and `audit_log` on every decision.

See [`ARCHITECTURE.md`](ARCHITECTURE.md) for the diagram.

### The four invariants

| Invariant | Enforced by | Proven by |
|---|---|---|
| Recall before reason, dedup before write | `commit_finding` re-runs both gates itself | `test_identical_finding_is_written_once`, `test_semantically_similar_finding_is_deduped` |
| Deny by default | `check_scope` returns `False` on any error, including an unreachable database | `test_unknown_host_is_denied`, `test_scope_guard_fails_closed_when_memory_is_unreachable` |
| Everything is audited | **CockroachDB privileges**: `SELECT, INSERT` only on `audit_log` and `scope_decisions` | `test_append_only_ledgers_reject_update_and_delete` |
| Cost ceiling per run | Read from the committed running total in `agent_runs` | `test_ceiling_is_read_from_the_database_not_the_process` |

From [`002_roles.sql`](packages/memory/migrations/002_roles.sql):

```sql
GRANT SELECT, INSERT ON TABLE scope_decisions TO mnemos_agent;
GRANT SELECT, INSERT ON TABLE audit_log       TO mnemos_agent;
```

An attacker or a bug holding the application's credentials still cannot rewrite the record of what the agent was allowed to do, or erase the evidence of what it did.

### CockroachDB tools used

- **Distributed Vector Indexing**: `embeddings_vec` and `findings_vec` (`vector_cosine_ops`, 1024-dim) carry cross-session recall and pre-write dedup. Remove the index and the agent has nothing to compare against.
- **Cloud Managed MCP Server**: how the analyst reads memory, read-only. Mirrored locally by the `mnemos_analyst_ro` role so dev and cloud have the same posture. Config in [`packages/mcp`](packages/mcp).
- **`ccloud` CLI**: provisions the cluster, applies migrations and configures the vector indexes, so `make demo-cloud` needs no console clicks.
- **Agent Skills Repo**: used during development for schema review and cluster operations (kept out of the repo by `.gitignore`).

Empirical notes from the live cluster: [`docs/security/cockroachdb-findings.md`](docs/security/cockroachdb-findings.md).

### AWS services used

- **Amazon Bedrock**: Claude as the analyst (`converse`), Titan Text Embeddings V2 for every vector CockroachDB indexes.
- **Amazon S3**: content-addressed raw artifacts. Bytes go to S3, the content address goes to CockroachDB next to the vectors and the audit trail. Keys are `artifacts/<sha[:2]>/<sha256>`, so the same bundle served from ten hosts is uploaded once. Buckets are created with public access blocked, SSE-AES256 and versioning. Verified end to end against a live bucket.
- **AWS Lambda**: the deterministic Go scanner core, event-driven off NATS (scaffolded).

> **Bedrock status.** The code path is written and probed on every run (`BedrockTitanEmbedder`, `BedrockAnalyst`). On the submission account every Bedrock on-demand quota was `0`, so the probe fails and the run degrades to the labelled offline stand-ins rather than dying mid-cycle. S3 is real AWS regardless. Raise the quota and `MNEMOS_EMBEDDER=bedrock MNEMOS_ANALYST=bedrock` needs no code change.

### Repo layout

```
apps/
  web/        Mission Control (Next.js 15)                  deployed
  gateway/    FastAPI: scope guard, dedup, audit, auth      built
  analyst/    Bedrock analyst notes                         built
packages/
  memory/     CRDB schema, migrations, vector ops, recall   built
  recon/      deterministic scanner, analyst, the cycle     built
  mcp/        CockroachDB Cloud Managed MCP config          built
services/
  scanner/    Go core → Lambda                              scaffolded
scripts/
  demo.py     the two-pass end-to-end                       built
tests/        invariant-first suite (most tests need the local cluster)
```

## Legal

MNEMOS is for authorised testing only. The demo ships an **offline fixture corpus** ([`sandbox.py`](packages/recon/mnemos_recon/sandbox.py)) standing in for an estate we own: the scanner parses it through the same code path it would use on a live host, but no packet leaves the machine. Pointing it at a real target requires an authorisation string, explicit allow rules in `scope_decisions` and a live scope grant first; with no allow rule, the agent can do nothing at all.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Security issues: [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)

## More tools by @zwanski2019

- [huntleash](https://github.com/zwanski2019/huntleash): scope firewall for AI hacking agents: live bug bounty scope enforced at the hook, the proxy and MCP
- [forkgap](https://github.com/zwanski2019/forkgap): find the forks, release branches and vendored copies a security fix never reached
- [patchsiblings](https://github.com/zwanski2019/patchsiblings): learn bug patterns from a repo's own security fixes and find the unfixed siblings at HEAD
- [racepwn](https://github.com/zwanski2019/racepwn): HTTP/2 single-packet race condition harness (last-byte sync)
- [ssrfmap](https://github.com/zwanski2019/ssrfmap): blind SSRF detection with Interactsh out-of-band callback correlation
- [subtak](https://github.com/zwanski2019/subtak): subdomain takeover verification scanner
- [routez](https://github.com/zwanski2019/routez): API route fuzzer with a recon playbook engine and web GUI
