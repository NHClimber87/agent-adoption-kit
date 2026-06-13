# Trust Architecture — Progressive Autonomy, Gated

This is the governance core of the kit. An agent does not get to do more
because someone checked a box in settings. It gets to do more because a
**deterministic gate** classifies every action, and because it has
demonstrated competence at the level below. Autonomy is earned, never assumed.

A working reference implementation of everything on this page lives in
[`../src/agent_adoption_kit/`](../src/agent_adoption_kit/) — `trust.py`,
`circuit_breaker.py`, and `tool_registry.py` — with tests.

---

## The four trust tiers

| Tier | Name | Behavior | Audit |
|------|------|----------|-------|
| **T1** | Read-only | Auto-execute | Not required |
| **T2** | Light write | Auto-execute | Logged |
| **T3** | Significant write | Requires a plan/intent | Logged |
| **T4** | Irreversible | Requires human approval — no auto-execution, ever | Immutable log |

The classification of an action into a tier is the integrator's job (it
depends on your domain). The *gate* — what each tier is permitted to do — is
deterministic and fixed. See `gate_action()` in `trust.py`.

Two properties make the gate trustworthy:

1. **Fail closed.** An unknown tier, a missing required plan, or a missing
   required approval all block the action. Unknown is never treated as
   allowed.
2. **The kill switch is always available.** When the circuit breaker is open,
   autonomy is frozen: only human-approved actions get through, regardless of
   tier.

### Department-level trust ceilings

The tier policy is data, not code, so different parts of an organization can
cap autonomy differently. A finance function might refuse to let anything
above T2 auto-execute; an engineering function might allow T3. Pass a custom
policy table to `gate_action(..., policy=...)` to model this.

---

## The trust ratchet (progressive autonomy)

The system starts as a diligent reporter — it tells you everything and asks
about everything. It earns the right to act by demonstrating it understands
what you would have wanted done:

- **Early:** every write is surfaced for approval.
- **After N confirmed patterns** (the reference design uses ~30 confirmed
  decisions where the operator agreed with the recommendation), the system may
  auto-execute *those specific patterns* at T2.
- **Later:** it handles routine tasks proactively, within boundaries it
  earned.

Crucially, this is a ratchet over *demonstrated agreement*, not a timer. The
number, the patterns, and the blast-radius limits are all yours to set.

### Blast-radius limits

Even an earned auto-action should be bounded. The reference design caps
auto-actions so that no single one can modify more than a small number of
records or touch anything billing/payments-related, and makes every
auto-action reversible within a rollback window.

---

## The circuit breaker (the safety net)

Progressive autonomy is only safe if it can stop itself. A Nygard-style
circuit breaker watches auto-actions:

- **Closed** (healthy): auto-actions allowed.
- **Open** (tripped): after N consecutive failures (default 3), autonomy
  freezes. The system stops acting on its own and comes back to a human.
- **Half-open** (recovering): after a cooldown, one trial action is allowed.
  One success closes the breaker; one failure re-opens it.

This is engineering, not faith. See `circuit_breaker.py`. The pattern is
adapted from Michael Nygard's *Release It!* and from the repeated-failure halt
+ progressive-trust loop in the open-source `ralph-claude-code` autonomous dev
loop.

---

## The dual-condition exit gate

This pattern recurs everywhere autonomy or convergence is involved, and it is
worth stating on its own because it is the difference between "the machine
said it's done" and "it's actually done":

> A process is complete only when **both** an automatic signal **and** an
> explicit human sign-off are satisfied.

In the [consultation playbook](consultation-playbook.md) it shows up as
"convergence score ≥ 0.8 **AND** operator signs off." In autonomy it shows up
as "the pattern is confirmed **AND** it is within the earned tier." Never let
one condition alone close the gate.

---

## Audit and no vendor lock-in

- **Audit everything at T2+.** The audit log is **append-only**. No deletes,
  ever. At the enterprise scale this becomes an immutable trail with archival
  to object storage.
- **No vendor lock-in.** The knowledge base, embeddings, and tool definitions
  are the customer's. They can be exported in standard formats at any time.
  Build on open protocols so customers stay because it works, not because they
  are trapped.

---

## The sandboxed dynamic-tool registry

Agents can register new tools at runtime — a name, an input schema, and a
shell *handler*. Two hard rules keep this from being a security disaster:

1. **Sandbox-first, not a blocklist of strings.** Handlers are meant to run in
   a restricted shell with an explicit `PATH`, a hard timeout, and no access
   to secret paths (`~/.ssh`, `~/.gnupg`, `.env`, credential files). Output
   may only be redirected into a scratch directory.
2. **Parameterized execution, not string substitution.** Parameters are passed
   as `$PARAM_<name>` environment variables — never templated into the command
   string with `{{name}}` interpolation. A malicious parameter value like
   `"; rm -rf /"` becomes an inert environment-variable value instead of
   executable shell.

`tool_registry.validate_handler()` enforces rule 1 *before a handler is ever
stored*, and `expand_params()` implements rule 2. Wiring the validated handler
to an actual restricted shell is the integrator's job and is deliberately out
of scope for the reference core.

### Tool trust tiers and lifecycle

Dynamic tools have their own trust progression, separate from action tiers:

| Tier | Visibility | Approval |
|------|-----------|----------|
| **private** | Creator agent only | None |
| **shared** | All agents in the org | A designated reviewer role approves the handler |
| **promoted** | Converted to a first-class skill | Operator approves |

New tools default to **private**. A tool with a high, failure-free use count
is a candidate for promotion. Stale tools (unused for a set period) are
flagged and eventually archived.

A reference SQLite schema for the registry:

```sql
CREATE TABLE dynamic_tools (
  name          TEXT PRIMARY KEY,
  description   TEXT NOT NULL,
  input_schema  TEXT NOT NULL,                 -- JSON
  handler       TEXT NOT NULL,                 -- shell command using $PARAM_xxx
  tier          TEXT NOT NULL DEFAULT 'private', -- private|shared|promoted
  registered_by TEXT NOT NULL,
  approved_by   TEXT,
  registered_at TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at    TEXT NOT NULL DEFAULT (datetime('now')),
  use_count     INTEGER NOT NULL DEFAULT 0,
  failure_count INTEGER NOT NULL DEFAULT 0,
  last_used_at  TEXT,
  tags          TEXT NOT NULL DEFAULT '[]'      -- JSON array
);
```
