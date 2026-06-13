# Pricing Models — How to Think About Pricing Agent Services

This kit is open source; it has no price. But teams who use it to *deliver*
agent-adoption work to others (internally or as a service) keep asking the same
question: how do you structure pricing for something that learns a business and
then acts on its behalf?

This is a vendor-neutral way to think about it. No dollar figures — the right
numbers depend entirely on your market, your costs, and your risk appetite.
What follows is the *shape* of a sound pricing model, not a price list.

---

## Price on two axes: data scale and autonomy level

Agent-adoption work scales along two roughly independent axes:

1. **Data scale** — how much data is ingested, embedded, kept current, and
   searched. This drives infrastructure cost (storage, embedding compute,
   vector index size) and ongoing sync cost.
2. **Autonomy level** — how much the system is trusted to *do*, not just
   report. Higher autonomy means more governance surface: audit, rollback,
   approval chains, monitoring, support responsiveness. This drives risk and
   support cost, not just compute.

A clean tier maps a data-scale band to an autonomy band. The three reference
[deployment tiers](deployment-guide.md) line up naturally:

| Tier | Data scale | Autonomy | What dominates the cost |
|------|-----------|----------|--------------------------|
| Single Node | small | manual approval only | almost nothing — local, no API |
| Small Team | medium | basic (earned T2 auto-actions) | infra + light support |
| Organization | large | full progressive autonomy | governance, support, SLA, infra |

---

## Separate one-time setup from ongoing support

Two distinct things are being sold, and conflating them is a common mistake:

- **Setup / consultation** is one-time, front-loaded effort: the elicitation
  engagement (the [consultation playbook](consultation-playbook.md)),
  infrastructure provisioning, initial import, and custom tool authoring. Price
  it as a project, scaled by the size and complexity of the engagement.
- **Ongoing support** is a recurring subscription: keeping the knowledge base
  current, monitoring autonomy, responding to issues within an agreed window,
  and periodic check-ins. Price it by the support responsiveness and the
  autonomy level you are standing behind.

Higher tiers justify a higher setup-to-subscription ratio because the
elicitation is deeper (more sessions, more specialists, more dialectic rounds)
and the deployment is more involved.

---

## What every tier should include, regardless of price

These are not premium features — they are the baseline that makes the offer
trustworthy at any price:

- **Trust-tier enforcement (T1–T4).** The governance model is not an upsell.
- **Append-only audit at T2+.** Reversibility and a clear record are table
  stakes.
- **A context file** describing exactly what the system knows.
- **Full data export at any time — no vendor lock-in.** If a customer can only
  leave by abandoning their knowledge base, you have priced in lock-in, and
  that is a tax you should not be charging.
- **A risk register** from the elicitation.

---

## Upgrade / downgrade should be painless

The whole point of "same architecture, different scale" is that a customer
does not re-buy or re-implement when they grow. Upgrades can take effect
immediately (prorate the difference); downgrades at the next cycle. Their
knowledge base carries over — no re-setup, no data loss. Usage metering can
*recommend* a tier change when usage patterns shift, but the customer decides.

---

## A note on framing

When you explain pricing, anchor it to the cost of *not* having governed
agents: a prevented incident, an automated report cycle, knowledge that
doesn't walk out the door when someone leaves. But keep the numbers honest and
specific to the customer in front of you. A generic ROI slide convinces no one
who has been burned by one before.
