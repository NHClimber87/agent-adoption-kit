from agent_adoption_kit import TrustTier, gate_action


def test_t1_read_only_auto_executes_without_audit():
    d = gate_action(TrustTier.READ_ONLY)
    assert d.allowed
    assert d.require_audit is False
    assert d.reason == "auto_execute"


def test_t2_light_write_auto_executes_but_audits():
    d = gate_action(TrustTier.LIGHT_WRITE)
    assert d.allowed
    assert d.require_audit is True


def test_t3_blocks_without_plan_then_allows_with_plan():
    blocked = gate_action(TrustTier.SIGNIFICANT_WRITE)
    assert not blocked
    assert "plan_required" in blocked.blockers

    allowed = gate_action(TrustTier.SIGNIFICANT_WRITE, has_plan=True)
    assert allowed.allowed
    assert allowed.require_audit is True


def test_t4_irreversible_requires_human_even_with_plan():
    no_approval = gate_action(TrustTier.IRREVERSIBLE, has_plan=True)
    assert not no_approval
    assert "human_approval_required" in no_approval.blockers

    approved = gate_action(
        TrustTier.IRREVERSIBLE, has_plan=True, human_approved=True
    )
    assert approved.allowed


def test_frozen_autonomy_blocks_auto_actions_but_allows_human_approved():
    frozen = gate_action(TrustTier.LIGHT_WRITE, autonomy_frozen=True)
    assert not frozen
    assert "autonomy_frozen" in frozen.blockers

    # A human-approved action gets through even when autonomy is frozen.
    human = gate_action(
        TrustTier.IRREVERSIBLE,
        has_plan=True,
        human_approved=True,
        autonomy_frozen=True,
    )
    assert human.allowed


def test_unknown_tier_fails_closed():
    d = gate_action(99)  # type: ignore[arg-type]
    assert not d.allowed
    assert d.require_audit is True
    assert "unknown_tier" in d.blockers


def test_decision_is_truthy():
    assert bool(gate_action(TrustTier.READ_ONLY)) is True
    assert bool(gate_action(TrustTier.IRREVERSIBLE)) is False
