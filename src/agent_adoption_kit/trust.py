"""Deterministic trust-tier gate (T1-T4).

The trust model is the differentiator of this kit: an agent does not get to do
more because someone checked a box in settings. It gets to do more because a
deterministic gate classified the action, and (for write actions) because it
has demonstrated competence at the level below.

Tiers
-----
- T1 READ_ONLY        : auto-execute, no audit required.
- T2 LIGHT_WRITE      : auto-execute, but always audit-logged.
- T3 SIGNIFICANT_WRITE: requires a plan/intent before executing.
- T4 IRREVERSIBLE     : requires explicit human approval. No auto-execution.

Everything here is a pure function over plain data so it is trivial to test,
audit, and port. No I/O.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum
from typing import Dict


class TrustTier(IntEnum):
    """Trust tiers, ordered by required oversight (higher = more oversight)."""

    READ_ONLY = 1
    LIGHT_WRITE = 2
    SIGNIFICANT_WRITE = 3
    IRREVERSIBLE = 4


@dataclass(frozen=True)
class TierRule:
    """Policy for a single tier."""

    auto_execute: bool
    require_audit: bool
    require_plan: bool
    require_human_approval: bool


# Default policy. Conservative by construction: the moment an action is
# irreversible, a human must approve it. This mirrors the canonical table in
# docs/trust-architecture.md.
DEFAULT_TIER_POLICY: Dict[TrustTier, TierRule] = {
    TrustTier.READ_ONLY: TierRule(
        auto_execute=True,
        require_audit=False,
        require_plan=False,
        require_human_approval=False,
    ),
    TrustTier.LIGHT_WRITE: TierRule(
        auto_execute=True,
        require_audit=True,
        require_plan=False,
        require_human_approval=False,
    ),
    TrustTier.SIGNIFICANT_WRITE: TierRule(
        auto_execute=True,
        require_audit=True,
        require_plan=True,
        require_human_approval=False,
    ),
    TrustTier.IRREVERSIBLE: TierRule(
        auto_execute=False,
        require_audit=True,
        require_plan=True,
        require_human_approval=True,
    ),
}


@dataclass(frozen=True)
class TrustDecision:
    """Outcome of gating one action."""

    allowed: bool
    tier: TrustTier
    require_audit: bool
    reason: str
    blockers: tuple = field(default_factory=tuple)

    def __bool__(self) -> bool:  # allow `if decision:` ergonomics
        return self.allowed


def gate_action(
    tier: TrustTier,
    *,
    has_plan: bool = False,
    human_approved: bool = False,
    autonomy_frozen: bool = False,
    policy: Dict[TrustTier, TierRule] = DEFAULT_TIER_POLICY,
) -> TrustDecision:
    """Decide whether an action at ``tier`` may proceed right now.

    This is the single deterministic gate. It is intentionally "fail closed":
    an unknown tier, a missing required plan, a missing required approval, or a
    frozen-autonomy state all block the action.

    Parameters
    ----------
    tier:
        The classified trust tier of the action.
    has_plan:
        Whether the caller has supplied a plan/intent (required at T3+).
    human_approved:
        Whether a human has explicitly approved this action (required at T4).
    autonomy_frozen:
        Whether the autonomy circuit breaker is currently open. When True,
        only human-approved actions may proceed.
    policy:
        Tier rule table. Override to model department-level trust ceilings.
    """

    rule = policy.get(tier)
    if rule is None:
        return TrustDecision(
            allowed=False,
            tier=tier,
            require_audit=True,
            reason="unknown trust tier — failing closed",
            blockers=("unknown_tier",),
        )

    blockers = []

    if rule.require_plan and not has_plan:
        blockers.append("plan_required")

    if rule.require_human_approval and not human_approved:
        blockers.append("human_approval_required")

    # A tripped breaker freezes autonomy. The only thing that gets through a
    # frozen system is an action a human explicitly approved.
    if autonomy_frozen and not human_approved:
        blockers.append("autonomy_frozen")

    if blockers:
        return TrustDecision(
            allowed=False,
            tier=tier,
            require_audit=rule.require_audit,
            reason="; ".join(blockers),
            blockers=tuple(blockers),
        )

    return TrustDecision(
        allowed=True,
        tier=tier,
        require_audit=rule.require_audit,
        reason="auto_execute" if rule.auto_execute else "approved",
    )
