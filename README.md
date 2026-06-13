# Agent Adoption Kit

**A reference architecture, a consultation playbook, and a small runnable
governance core for helping an organization adopt AI agents safely.**

Most "enterprise AI" advice stops at the demo. The hard part isn't getting an
agent to *do* something — it's deciding, deterministically and defensibly, what
it's allowed to do, proving it earned the right to do more, and being able to
stop it cold when it goes wrong. This kit is about that hard part.

It has two halves:

- **Docs** — a vendor-neutral reference architecture, deployment guide,
  consultation/knowledge-elicitation playbook, and pricing-model guidance.
- **Code** — a dependency-free Python reference implementation of the
  governance primitives the docs describe, with tests. You wrap these in your
  own MCP server / orchestrator; the decision logic is already done and proven.

It is built around the [Model Context Protocol](https://modelcontextprotocol.io)
(an open standard), but the governance ideas are protocol-agnostic.

> This is a reference kit, not a hosted product. There is nothing to buy. Take
> the parts you need.

---

## Why this exists (the credibility)

Two patterns here are load-bearing, and both were borrowed deliberately from
work that paid for them:

- **The Nygard circuit breaker.** Progressive autonomy is only safe if it can
  stop itself. The breaker (closed → open → half-open) is straight out of
  Michael Nygard's *Release It!* — the canonical treatment of fail-fast,
  self-protecting systems. Repeated auto-action failures trip it; autonomy
  freezes; the system comes back to a human.

- **The dual-condition exit gate.** A process is done only when **both** an
  automatic signal **and** an explicit human sign-off agree. This was distilled
  from the autonomous-dev-loop pattern in the open-source
  [`ralph-claude-code`](https://github.com/) project (repeated-failure halt +
  progressive trust + a completion gate that needs more than the machine's own
  say-so). It is the single rule that separates "the machine said it's done"
  from "it's actually done."

The reference data layer assumes **Postgres + pgvector** for vectors, an
**object store** for archival, and a **pluggable embedding provider** (local
model or any hosted API) — no single cloud or model vendor is baked in.

---

## What's in the box

```
.
├── README.md
├── LICENSE                      # MIT
├── .env.example                 # copy to .env; all values are placeholders
├── pyproject.toml               # packaging; the core has zero runtime deps
├── src/agent_adoption_kit/
│   ├── trust.py                 # T1–T4 deterministic trust gate
│   ├── circuit_breaker.py       # Nygard circuit breaker for autonomy
│   └── tool_registry.py         # sandbox validation for a dynamic tool registry
├── tests/                       # network-free unit tests for all of the above
└── docs/
    ├── trust-architecture.md    # the governance core (start here)
    ├── consultation-playbook.md # knowledge-elicitation method
    ├── deployment-guide.md      # three reference deployment tiers
    ├── pricing-models.md        # how to think about pricing agent services
    └── why-and-how.md           # vendor-neutral problem/approach explainer
```

---

## The trust model in 30 seconds

| Tier | Action class | Behavior | Audit |
|------|--------------|----------|-------|
| **T1** | Read-only | Auto-execute | — |
| **T2** | Light write | Auto-execute | Logged |
| **T3** | Significant write | Requires a plan/intent | Logged |
| **T4** | Irreversible | Human approval — no auto-execution | Immutable |

The gate **fails closed**: unknown tier, missing plan, missing approval, or a
tripped breaker all block the action. Autonomy is *earned* via a ratchet over
demonstrated agreement, never granted by a settings checkbox. Full model in
[`docs/trust-architecture.md`](docs/trust-architecture.md).

---

## Quickstart (the code)

Requires Python 3.9+.

```bash
git clone <repo-url> agent-adoption-kit
cd agent-adoption-kit

python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

pytest -q            # 26 network-free tests
```

Use it:

```python
from agent_adoption_kit import TrustTier, gate_action, CircuitBreaker

breaker = CircuitBreaker(failure_threshold=3, cooldown_seconds=300)

# A significant write needs a plan, and is blocked if autonomy is frozen.
decision = gate_action(
    TrustTier.SIGNIFICANT_WRITE,
    has_plan=True,
    autonomy_frozen=breaker.autonomy_frozen,
)

if decision.allowed:
    try:
        do_the_action()
        breaker.record_success()
    except Exception:
        breaker.record_failure()   # 3 in a row -> autonomy freezes
else:
    print("blocked:", decision.reason)   # e.g. "plan_required"
```

Validating a runtime-registered tool handler before you ever store it:

```python
from agent_adoption_kit import validate_handler, expand_params

# Raises HandlerValidationError on any sandbox escape (cd, PATH edits,
# secret-path reads, redirects outside ./scratch, undeclared params).
validate_handler(
    "gh pr checks $PARAM_pr_number --repo $PARAM_repo --json state",
    declared_params=["pr_number", "repo"],
)

# Params become env vars, never spliced into the command string —
# so "; rm -rf /" is inert, not executable.
env = expand_params({"repo": "org/repo", "pr_number": 42})
# {"PARAM_repo": "org/repo", "PARAM_pr_number": "42"}
```

---

## Quickstart (the docs)

Read in this order:

1. [`docs/why-and-how.md`](docs/why-and-how.md) — the problem and the
   deploy → elicit → operate approach.
2. [`docs/trust-architecture.md`](docs/trust-architecture.md) — the governance
   core (maps 1:1 to the code).
3. [`docs/consultation-playbook.md`](docs/consultation-playbook.md) — how to
   run a knowledge-elicitation engagement.
4. [`docs/deployment-guide.md`](docs/deployment-guide.md) — three reference
   deployment tiers.
5. [`docs/pricing-models.md`](docs/pricing-models.md) — pricing structure,
   if you deliver this as a service.

---

## Knobs / configuration

All runtime config is via environment variables; copy
[`.env.example`](.env.example) to `.env`. **Never commit a real `.env`.**

| Variable | Default | What it controls |
|----------|---------|------------------|
| `AAK_TIER` | `team` | Deployment tier: `single` / `team` / `org` |
| `AAK_TRANSPORT` | `http` | `stdio` (local) or `http` (Streamable HTTP) |
| `AAK_PORT` | `3100` | HTTP port |
| `AAK_DATA_DIR` | `./data` | Where keys, audit, and vectors live |
| `AAK_LOG_LEVEL` | `info` | `debug` / `info` / `warn` / `error` |
| `AAK_DB_TYPE` | `postgres` | Database connector |
| `AAK_DB_HOST` / `AAK_DB_PORT` | `localhost` / `5432` | Database location |
| `AAK_DB_NAME` / `AAK_DB_USER` | `adoption_kit` / `app` | Database identity |
| `AAK_DB_PASSWORD` | _(set in `.env`)_ | Database password — placeholder only |
| `AAK_EMBEDDING_PROVIDER` | `local` | `local` model or hosted `api` |
| `AAK_EMBEDDING_API_KEY` | _(set in `.env`)_ | Embeddings API key, if `api` |
| `AAK_API_KEY` | _(set in `.env`)_ | MCP endpoint auth key — generate your own |
| `AAK_BREAKER_FAILURE_THRESHOLD` | `3` | Consecutive failures that trip the breaker |
| `AAK_BREAKER_COOLDOWN_SECONDS` | `300` | How long the breaker stays open before a trial |

Code-level knobs (constructor / function arguments):

| Knob | Default | What it controls |
|------|---------|------------------|
| `CircuitBreaker(failure_threshold=...)` | `3` | Failures to trip |
| `CircuitBreaker(cooldown_seconds=...)` | `300` | Open → half-open cooldown |
| `gate_action(policy=...)` | `DEFAULT_TIER_POLICY` | Per-tier rules (model department ceilings) |
| `validate_handler(policy=...)` | `DEFAULT_SANDBOX` | Forbidden paths/tokens, scratch dir, max length |

---

## Scope

This is the *decision core* plus the *method*. It deliberately does **not**
ship: a running MCP server, an embedding pipeline, a database, or a shell
sandbox executor. Those are integration concerns specific to your stack. What's
here is the part that's easy to get subtly, dangerously wrong — the governance
logic — done as pure, tested functions you can drop into any of them.

---

## License

[MIT](LICENSE).
