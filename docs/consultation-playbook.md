# Consultation Playbook — Knowledge Elicitation

A vendor-neutral method for extracting an organization's real, working
knowledge into a structured, living knowledge base — and doing it in a way
that the organization actually trusts.

The method has four phases: **discovery interview → specialist dialectic →
convergence + sign-off → artifact generation**. The gold is the
dual-condition exit gate in phase 3.

This is a *method*, not a product. It is independent of which model, vector
store, or orchestrator you use.

---

## Before the session

- [ ] Scope confirmed (this determines how many sessions and specialists are
      reasonable).
- [ ] Read access to the relevant data sources arranged and tested.
- [ ] Domain context reviewed (industry, team size, known pain points).
- [ ] Key stakeholders identified — the people who actually know how the work
      gets done.
- [ ] Existing documentation and schema exports gathered, if any.

---

## Phase 1 — Discovery interview (30-60 min)

Open with broad questions and listen for the *shape* of each answer:

1. "What is the primary purpose of this system / function?"
2. "Who are the main users, and what roles do they have?"
3. "What are the most critical business rules?"
4. "What data flows between systems?"
5. "What keeps you up at night about this?"

**Classify as you listen:**

- **Definitive statements** → `canon`.
- **Hedged language** ("I think", "probably", "usually") → `uncertain`.
- **Contradictions** with an earlier claim → `conflict`.

Record every answer with its classification. A classifier can do the first
pass automatically; a human confirms the edge cases.

---

## Phase 2 — Specialist dialectic (30-45 min per domain)

After the interview, spin up specialist personas matched to the claim domains.
A typical engagement uses something like:

| Specialist | Focus | Deploy when |
|-----------|-------|-------------|
| Data Architect | Schema, relationships, constraints | Always |
| Security Analyst | Access control, auth, encryption | Always |
| Business Analyst | Workflows, rules, edge cases | Always |
| Domain Expert | Industry-specific knowledge | Larger engagements |
| Integration Engineer | External systems, APIs | Larger engagements |
| Devil's Advocate | Challenge assumptions | Once there are 5+ claims |

Then run **dialectic rounds**: specialists debate the recorded claims —
raising challenges, confirming ground truth, and flagging uncertainty.

> Imagine several sharp analysts debating what they learned from your team,
> challenging each other until they converge on what is actually true.

A response analyzer should detect when specialists are looping without making
progress, so rounds stop adding value rather than burning budget.

---

## Phase 3 — Convergence + sign-off (the gold)

Track a **convergence score** as rounds proceed:

- `< 0.5` — too many unresolved conflicts; run more rounds.
- `0.5 – 0.8` — good progress; focus follow-ups on `uncertain` / `conflict`
  claims.
- `≥ 0.8` — ready for sign-off.

### The dual-condition exit gate

The session is **not** complete until **both** are true:

1. Convergence score ≥ 0.8, **and**
2. The operator explicitly signs off.

Never skip the sign-off, even at a perfect convergence score. The automatic
signal says "the specialists agree"; the human sign-off says "and they agree
about the *right* thing." This single rule is what separates a knowledge base
people trust from one they quietly stop using.

---

## Phase 4 — Artifact generation

Once the gate is satisfied, generate the deliverables:

| Artifact | What it is |
|----------|-----------|
| Wiki | Organized knowledge base, by domain |
| Summary | Executive summary of findings |
| Governance map | Decision rights and approval flows |
| Workflow map | Business process documentation |
| Risk map | Conflicts and uncertainties, prioritized |

The wiki is **living** — it updates itself as the system continues to learn,
so "why did we decide to do it this way?" always has a current answer, and an
employee leaving does not take the institutional knowledge with them.

---

## Handling common situations

**Vague answers.** Ask for a specific case: "Walk me through one example."
Target `uncertain` claims with the follow-up generator. Bring in the Devil's
Advocate early.

**Conflicting stakeholders.** Do not resolve it yourself — record *both*
claims and let the dialectic surface the conflict. Consider a joint session.
The risk map flags whatever stays unresolved.

**"I don't know."** Mark it `uncertain`, not missing. Generate a follow-up and
suggest who might know.

**Technical vs. non-technical stakeholder.** With technical people, go into
schema, constraints, and edge cases. With non-technical people, stay on
business rules, workflows, and user stories — and translate. Guide the
conversation level explicitly.

---

## Post-session

Deliver the generated artifacts, the risk map with action items, and a context
file describing what the system now knows. Review the risk register together
and agree on mitigations.

During the engagement, identify a handful of custom tools/skills worth
authoring for this organization — schema-specific sync patterns, business-rule
validators, report generators, integration connectors. Author them at the
appropriate [trust tier](trust-architecture.md).

---

## Metrics that matter

| Metric | Target | Warning |
|--------|--------|---------|
| Convergence score | ≥ 0.8 | < 0.5 after 3 rounds |
| Canon claims | 60%+ of total | < 40% |
| Unresolved conflicts | < 5 | > 10 |
| Specialist coverage | All relevant domains | Missing a critical domain |
| Stakeholder confidence | Signed off | Reluctant to sign |

A reluctance to sign off is itself a signal: something in the knowledge base
is wrong or incomplete. Treat it as data, not as an obstacle.
