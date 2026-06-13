"""Handler validation for the sandboxed dynamic-tool registry.

The dynamic-tool registry lets an agent register a new tool at runtime: a
name, an input schema, and a shell *handler* command. The single most
important property is that a handler can never escape its sandbox or read a
secret. This module validates a handler string *before it is ever stored* and
expands parameters safely.

Two hard rules carried over from the reference spec:

1. Sandbox-first, not blocklist-of-strings. Handlers are meant to run in a
   restricted shell with an explicit PATH and no access to secret paths. This
   validator enforces the structural constraints that make that sandbox
   meaningful (no cd, no PATH edits, no redirects outside the scratch dir, no
   reads of ~/.ssh, ~/.gnupg, .env, etc.).
2. Parameterized execution, not string substitution. Parameters are passed as
   ``$PARAM_<name>`` environment variables, never templated with ``{{name}}``
   interpolation. ``expand_params`` builds the env mapping; it does not splice
   user values into the command string, which is what prevents shell
   injection.

Pure functions only. No subprocess is launched here — wiring a handler to an
actual restricted shell is the integrator's job and is intentionally out of
scope for this reference core.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, Mapping, Sequence


class HandlerValidationError(ValueError):
    """Raised when a handler command violates the sandbox policy."""


@dataclass(frozen=True)
class SandboxPolicy:
    """Structural rules a handler must satisfy before it can be stored."""

    # Substrings that must never appear (path-escape and secret reads).
    forbidden_substrings: Sequence[str] = field(
        default_factory=lambda: (
            "~/.ssh",
            "~/.gnupg",
            "/.ssh/",
            "/.gnupg/",
            ".env",
            "/etc/shadow",
            "/etc/passwd",
            "id_rsa",
            "id_ed25519",
        )
    )
    # Tokens (whole words) that are disallowed: shell escapes and PATH edits.
    forbidden_tokens: Sequence[str] = field(
        default_factory=lambda: ("cd", "export", "eval", "exec", "source", "sudo")
    )
    # The only directory a handler may redirect output into.
    scratch_dir: str = "./scratch"
    max_length: int = 2000


DEFAULT_SANDBOX = SandboxPolicy()

# A parameter name must be a safe identifier; this is also what we accept in
# $PARAM_<name> references inside a handler.
_PARAM_NAME_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_PARAM_REF_RE = re.compile(r"\$PARAM_([A-Za-z][A-Za-z0-9_]*)")
# A redirect to a file: > something  or  >> something. We allow redirects only
# into the scratch dir.
_REDIRECT_RE = re.compile(r">>?\s*(\S+)")


def validate_handler(
    handler: str,
    *,
    declared_params: Sequence[str] = (),
    policy: SandboxPolicy = DEFAULT_SANDBOX,
) -> None:
    """Validate a handler command string against ``policy``.

    Raises
    ------
    HandlerValidationError
        On any violation, with a human-readable reason. Returns ``None`` on
        success.
    """
    if not isinstance(handler, str) or not handler.strip():
        raise HandlerValidationError("handler must be a non-empty string")

    if len(handler) > policy.max_length:
        raise HandlerValidationError(
            f"handler exceeds max length of {policy.max_length} chars"
        )

    lowered = handler.lower()
    for bad in policy.forbidden_substrings:
        if bad.lower() in lowered:
            raise HandlerValidationError(f"handler references forbidden path: {bad!r}")

    tokens = re.split(r"[\s;|&()]+", handler)
    for tok in tokens:
        if tok in policy.forbidden_tokens:
            raise HandlerValidationError(f"handler uses forbidden token: {tok!r}")

    # PATH= reassignment (e.g. "PATH=/x cmd") is an escape vector.
    if re.search(r"\bPATH\s*=", handler):
        raise HandlerValidationError("handler may not modify PATH")

    # Redirects must stay inside the scratch dir.
    for match in _REDIRECT_RE.finditer(handler):
        target = match.group(1)
        if not _is_within_scratch(target, policy.scratch_dir):
            raise HandlerValidationError(
                f"handler redirects outside scratch dir: {target!r}"
            )

    # Every $PARAM_<name> reference must correspond to a declared param, and
    # every declared param name must itself be a safe identifier.
    declared = set(declared_params)
    for name in declared:
        if not _PARAM_NAME_RE.match(name):
            raise HandlerValidationError(f"invalid parameter name: {name!r}")

    referenced = set(_PARAM_REF_RE.findall(handler))
    undeclared = referenced - declared
    if undeclared:
        raise HandlerValidationError(
            "handler references undeclared params: " + ", ".join(sorted(undeclared))
        )


def expand_params(
    params: Mapping[str, object],
    *,
    policy: SandboxPolicy = DEFAULT_SANDBOX,
) -> Dict[str, str]:
    """Build the ``PARAM_<name>`` environment mapping for a call.

    This is the safe substitute for template interpolation. Values are passed
    to the (restricted) shell as environment variables; they are never spliced
    into the command string, so a value like ``"; rm -rf /"`` is inert.

    Returns a dict like ``{"PARAM_repo": "org/repo", "PARAM_pr_number": "42"}``.
    """
    env: Dict[str, str] = {}
    for name, value in params.items():
        if not _PARAM_NAME_RE.match(name):
            raise HandlerValidationError(f"invalid parameter name: {name!r}")
        if value is None:
            env[f"PARAM_{name}"] = ""
        elif isinstance(value, bool):
            env[f"PARAM_{name}"] = "true" if value else "false"
        elif isinstance(value, (int, float, str)):
            env[f"PARAM_{name}"] = str(value)
        else:
            raise HandlerValidationError(
                f"parameter {name!r} has unsupported type {type(value).__name__}"
            )
    return env


def _is_within_scratch(target: str, scratch_dir: str) -> bool:
    """True if a redirect target stays inside the scratch dir.

    Conservative string check (no filesystem access): rejects absolute paths,
    home expansion, and any ``..`` traversal.
    """
    if target.startswith("/") or target.startswith("~"):
        return False
    if ".." in target.split("/"):
        return False
    norm = target.lstrip("./")
    scratch = scratch_dir.lstrip("./").rstrip("/")
    return norm.startswith(scratch + "/") or norm == scratch
