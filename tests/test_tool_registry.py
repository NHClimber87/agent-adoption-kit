import pytest

from agent_adoption_kit import (
    validate_handler,
    HandlerValidationError,
    expand_params,
)


def test_valid_handler_passes():
    # gh CLI example from the reference spec
    validate_handler(
        "gh pr checks $PARAM_pr_number --repo $PARAM_repo --json name,state",
        declared_params=["pr_number", "repo"],
    )


def test_rejects_cd():
    with pytest.raises(HandlerValidationError):
        validate_handler("cd /etc && ls", declared_params=[])


def test_rejects_path_modification():
    with pytest.raises(HandlerValidationError):
        validate_handler("PATH=/tmp/evil ls", declared_params=[])


def test_rejects_secret_path_reads():
    for bad in ("cat ~/.ssh/id_rsa", "cat /etc/passwd", "cat ./.env"):
        with pytest.raises(HandlerValidationError):
            validate_handler(bad, declared_params=[])


def test_rejects_redirect_outside_scratch():
    with pytest.raises(HandlerValidationError):
        validate_handler("echo hi > /etc/cron.d/evil", declared_params=[])
    with pytest.raises(HandlerValidationError):
        validate_handler("echo hi > ../escape.txt", declared_params=[])


def test_allows_redirect_into_scratch():
    validate_handler("echo hi > ./scratch/out.txt", declared_params=[])
    validate_handler("echo hi >> scratch/out.txt", declared_params=[])


def test_rejects_undeclared_param():
    with pytest.raises(HandlerValidationError):
        validate_handler("echo $PARAM_secret", declared_params=["repo"])


def test_rejects_eval_and_exec_and_sudo():
    for bad in ("eval $PARAM_x", "exec sh", "sudo rm -rf /"):
        with pytest.raises(HandlerValidationError):
            validate_handler(bad, declared_params=["x"])


def test_rejects_empty_handler():
    with pytest.raises(HandlerValidationError):
        validate_handler("   ", declared_params=[])


def test_expand_params_does_not_interpolate_values():
    # The malicious value never touches the command string; it becomes an env
    # var value, which is inert in a properly restricted shell.
    env = expand_params({"repo": "org/repo; rm -rf /", "pr_number": 42, "flag": True})
    assert env == {
        "PARAM_repo": "org/repo; rm -rf /",
        "PARAM_pr_number": "42",
        "PARAM_flag": "true",
    }


def test_expand_params_rejects_bad_name():
    with pytest.raises(HandlerValidationError):
        expand_params({"Bad-Name": "x"})


def test_expand_params_rejects_unsupported_type():
    with pytest.raises(HandlerValidationError):
        expand_params({"obj": {"nested": 1}})
