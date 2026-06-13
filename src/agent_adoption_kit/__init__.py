"""Agent Adoption Kit — reference primitives for safe organizational agent adoption.

This package is a small, dependency-free reference implementation of the
governance primitives described in `docs/trust-architecture.md`:

- Trust tiers (T1-T4) and the deterministic gate that decides whether an
  action may auto-execute, must be audited, must carry a plan, or must wait
  for a human.
- A Nygard-style circuit breaker for progressive autonomy: repeated
  auto-action failures trip the breaker and freeze autonomy until reset.
- A handler validator for the sandboxed dynamic-tool registry: it rejects
  handler commands that would escape the sandbox (cd, PATH edits, secret
  paths, redirects outside the scratch dir) before they are ever stored.

None of this performs network or shell I/O. It is the pure decision core you
would wrap in your own MCP server / orchestrator. See the docs for the full
reference architecture and the consultation playbook.
"""

from .trust import TrustTier, TrustDecision, gate_action, DEFAULT_TIER_POLICY
from .circuit_breaker import CircuitBreaker, BreakerState
from .tool_registry import (
    validate_handler,
    HandlerValidationError,
    expand_params,
    DEFAULT_SANDBOX,
    SandboxPolicy,
)

__all__ = [
    "TrustTier",
    "TrustDecision",
    "gate_action",
    "DEFAULT_TIER_POLICY",
    "CircuitBreaker",
    "BreakerState",
    "validate_handler",
    "HandlerValidationError",
    "expand_params",
    "DEFAULT_SANDBOX",
    "SandboxPolicy",
]

__version__ = "0.1.0"
