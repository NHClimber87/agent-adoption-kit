# Deployment Guide — Three Reference Tiers

This is a *reference architecture*, not a turnkey product. It describes three
deployment tiers that scale with data size and autonomy needs, using the same
governance model at every size. Pick the tier that matches your scale; the
trust architecture is identical across all three.

All configuration is via environment variables. Copy
[`../.env.example`](../.env.example) to `.env` and fill in your own values.
**Never commit a real `.env`.** Every secret below is a placeholder.

The stack is intentionally vendor-neutral: **Postgres + pgvector** for the
vector store, an **object store** (S3-compatible / MinIO / GCS) for archival,
and a **pluggable embedding provider** (a local model, or any hosted
embeddings API). Nothing here assumes a specific cloud or model vendor.

---

## Tier matrix

| | **Tier 1 — Single Node** | **Tier 2 — Small Team** | **Tier 3 — Organization** |
|---|---|---|---|
| Target | Solo / small data | Team, startup, agency | Mid-market to enterprise |
| Data scale | small (< ~5 GB) | medium (~5–100 GB) | large (100 GB – TB+) |
| Search | SQLite + FTS5 (BM25) | Postgres + pgvector + FTS5 | pgvector + HNSW + FTS5 |
| Embeddings | local model (no API cost) | pluggable: local or hosted API | self-hosted model + API fallback |
| Transport | stdio (local) | Streamable HTTP + API key | Streamable HTTP + JWT/API key |
| Deploy | single Docker container | Docker Compose | Kubernetes / Helm (HA) |
| Sync | periodic (cron) | configurable, more frequent | continuous (CDC / polling) |
| Autonomy | manual approval only | basic (earned T2 auto-actions) | full progressive autonomy |
| Audit | optional | append-only log | immutable log + object-store archival |

The point of the matrix: **same architecture, same trust model, different
scale.** You do not migrate to a different product as you grow.

---

## Prerequisites (all tiers)

- A runtime for your server (the reference primitives in this repo are Python;
  a production MCP server can be any language).
- Git.
- For Tier 2+: Docker / Docker Compose.
- For Tier 3: Kubernetes 1.28+, Helm 3.12+, an ingress controller, and
  cert-manager (or your own TLS).

---

## Tier 1 — Single Node (local or one VPS)

Smallest footprint. Runs on a Raspberry Pi 5, any small VPS, or a laptop. No
GPU required; embeddings run locally.

```bash
git clone <repo-url> agent-adoption-kit
cd agent-adoption-kit
cp .env.example .env        # then edit .env

# Local stdio mode (for an MCP client)
export AAK_TIER=single
export AAK_TRANSPORT=stdio
export AAK_DATA_DIR=./data
# start your server here
```

Single-container Docker is the recommended packaging for this tier:
a slim image, a mounted data volume, SQLite + FTS5 inside.

---

## Tier 2 — Small Team (Docker Compose + Postgres)

Adds a real vector store and a network transport.

```bash
cp .env.example .env        # set AAK_DB_PASSWORD, embedding settings, etc.
docker compose up -d
```

A typical Compose stack runs:

- the MCP server on an HTTP port (Streamable HTTP),
- **PostgreSQL** with the **pgvector** extension,
- optionally a cache/queue (e.g. Redis) for rate limiting.

Put a reverse proxy with TLS in front of it. Authenticate the MCP endpoint
with an API key supplied via the `X-API-Key` header.

### Environment variables (Tier 2 reference)

| Variable | Example default | Description |
|----------|-----------------|-------------|
| `AAK_TIER` | `team` | Deployment tier |
| `AAK_TRANSPORT` | `http` | `http` or `stdio` |
| `AAK_PORT` | `3100` | HTTP port |
| `AAK_DB_TYPE` | `postgres` | Database connector |
| `AAK_DB_HOST` | `localhost` | Database host |
| `AAK_DB_PORT` | `5432` | Database port |
| `AAK_DB_NAME` | `adoption_kit` | Database name |
| `AAK_DB_USER` | `app` | Database user |
| `AAK_DB_PASSWORD` | _(set in .env)_ | Database password |
| `AAK_EMBEDDING_PROVIDER` | `local` | `local` or `api` |
| `AAK_EMBEDDING_API_KEY` | _(set in .env)_ | Embeddings API key, if using a hosted provider |
| `AAK_DATA_DIR` | `./data` | Data dir for keys, audit, vectors |
| `AAK_LOG_LEVEL` | `info` | `debug` / `info` / `warn` / `error` |

---

## Tier 3 — Organization (Kubernetes / Helm)

For HA at scale. The Helm chart should provide a Deployment with liveness /
readiness probes, a Service, an HPA, a PVC, a Pod Disruption Budget, Secrets
for credentials, and an Ingress with TLS.

```bash
# Create secrets from your own values — never check these into git.
kubectl create secret generic adoption-kit-secrets \
  --from-literal=db-password="$AAK_DB_PASSWORD" \
  --from-literal=api-key="$AAK_API_KEY" \
  --from-literal=embedding-api-key="$AAK_EMBEDDING_API_KEY"

helm install adoption-kit ./chart \
  --set ingress.hosts[0].host=mcp.example.com
```

Reference values to tune:

```yaml
replicaCount: 3
autoscaling:
  enabled: true
  minReplicas: 2
  maxReplicas: 10
  targetCPUUtilizationPercentage: 70
resources:
  requests: { cpu: 500m, memory: 1Gi }
  limits:   { cpu: "2",  memory: 4Gi }
```

At this tier the audit log is immutable and archived to object storage, and
embeddings typically run on a dedicated self-hosted model with a hosted API as
fallback.

---

## Trust tiers (enforced at every deployment tier)

| Tier | Behavior |
|------|----------|
| T1 — Read-only | Auto-execute, no audit |
| T2 — Light write | Auto-execute, audit logged |
| T3 — Significant write | Requires a plan/intent |
| T4 — Irreversible | Human approval gate |

See [trust-architecture.md](trust-architecture.md) for the full model and the
reference implementation.

---

## Data export (no vendor lock-in)

Every tier supports full export. The knowledge base, audit log, and embeddings
are yours:

```bash
# Knowledge base
your-cli export --project my-project --format json

# Audit log (append-only JSONL)
cp data/audit/*.jsonl ./backup/

# Embeddings
cp data/vectors.db ./backup/
```

---

## Troubleshooting

- **Server won't start.** Check that `AAK_DATA_DIR` exists and is writable,
  and that an API key has been generated.
- **Rate limited.** Per-tier request budgets are configurable; raise the
  budget for the tier or back off.
- **Circuit breaker tripped (autonomy halted).** Three consecutive
  auto-action failures trip the breaker by default. Reset it with your
  breaker-reset tool or restart the server. See
  [trust-architecture.md](trust-architecture.md#the-circuit-breaker-the-safety-net).
