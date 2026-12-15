"""Behavioural tests for `.github/actions/terraform-plan-lock/plan-lock.sh`.

The script is driven against a fake `aws` CLI backed by a directory, so the
race and failure paths (lost acquire, lock changing hands during a release,
AccessDenied) run without AWS. The fake mimics `aws s3api` just enough:
conditional put (`--if-none-match`), conditional delete (`--if-match`), and
awscli's `An error occurred (Code) ...` stderr format.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
from pathlib import Path

import pytest

from conftest import REPO_ROOT

SCRIPT = REPO_ROOT / ".github/actions/terraform-plan-lock/plan-lock.sh"

FAKE_AWS = r'''#!/usr/bin/env python3
import hashlib, json, os, sys
from pathlib import Path

store = Path(os.environ["FAKE_S3"])
args = sys.argv[1:]
assert args[0] == "s3api", args
op = args[1]
opts, positional, i = {}, [], 2
while i < len(args):
    if args[i].startswith("--"):
        opts[args[i][2:]] = args[i + 1]
        i += 2
    else:
        positional.append(args[i])
        i += 1
obj = store / opts["key"].replace("/", "__")

def die(code, op_name):
    print(f"An error occurred ({code}) when calling the {op_name} operation: {code}", file=sys.stderr)
    sys.exit(254)

def etag(data):
    return '"' + hashlib.md5(data).hexdigest() + '"'

mode = os.environ.get("FAKE_MODE", "")
if mode == "denied":
    die("AccessDenied", "Operation")

if op == "get-object":
    if not obj.exists():
        die("NoSuchKey", "GetObject")
    data = obj.read_bytes()
    Path(positional[0]).write_bytes(data)
    print(json.dumps({"ETag": etag(data)}))
elif op == "put-object":
    if mode == "race-put" and not obj.exists():
        obj.write_text(os.environ["FAKE_RACE_BODY"])  # another PR wins first
        die("PreconditionFailed", "PutObject")
    if opts.get("if-none-match") == "*" and obj.exists():
        die("PreconditionFailed", "PutObject")
    obj.write_bytes(Path(opts["body"]).read_bytes())
    print("{}")
elif op == "delete-object":
    raced = store / ".raced"
    if mode == "race-delete" and not raced.exists():
        raced.write_text("1")  # one-shot: the lock changes hands mid-release
        obj.write_text(os.environ["FAKE_RACE_BODY"])
    if not obj.exists():
        die("NoSuchKey", "DeleteObject")
    if "if-match" in opts and opts["if-match"] != etag(obj.read_bytes()):
        die("PreconditionFailed", "DeleteObject")
    obj.unlink()
    print("{}")
else:
    die("UnknownOp", op)
'''


@pytest.fixture
def env(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    aws = bin_dir / "aws"
    aws.write_text(FAKE_AWS)
    aws.chmod(0o755)
    store = tmp_path / "s3"
    store.mkdir()
    return {
        **os.environ,
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
        "FAKE_S3": str(store),
        "STATE_BUCKET": "bucket",
        "AWS_REGION": "us-east-1",
        "GITHUB_OUTPUT": str(tmp_path / "out"),
        "_store": str(store),
        "_out": str(tmp_path / "out"),
    }


def run(env, **inputs):
    e = dict(env)
    e.update({k.upper(): str(v) for k, v in inputs.items()})
    Path(env["_out"]).write_text("")
    proc = subprocess.run(
        ["bash", str(SCRIPT)], env=e, capture_output=True, text=True
    )
    out = dict(
        line.split("=", 1)
        for line in Path(env["_out"]).read_text().splitlines()
        if "=" in line
    )
    return proc, out


def lock_file(env):
    return Path(env["_store"]) / "terraform.tfstate.planlock"


def seed(env, pr, actor="alice"):
    lock_file(env).write_text(json.dumps({"pr": pr, "actor": actor}))


def test_acquire_takes_a_free_lock(env):
    proc, out = run(env, op="acquire", pr_number=7, actor="alice")
    assert proc.returncode == 0, proc.stderr
    assert out == {"status": "acquired", "holder": "7", "holder-actor": "alice"}
    assert json.loads(lock_file(env).read_text())["pr"] == 7


def test_acquire_again_by_holder_is_self(env):
    seed(env, 7)
    _, out = run(env, op="acquire", pr_number=7, actor="alice")
    assert out["status"] == "self"


def test_acquire_by_another_pr_reports_the_holder_and_changes_nothing(env):
    seed(env, 7, "alice")
    before = lock_file(env).read_text()
    _, out = run(env, op="acquire", pr_number=8, actor="bob")
    assert out == {"status": "other", "holder": "7", "holder-actor": "alice"}
    assert lock_file(env).read_text() == before


def test_acquire_that_loses_the_write_race_reports_the_winner(env):
    env["FAKE_MODE"] = "race-put"
    env["FAKE_RACE_BODY"] = json.dumps({"pr": 9, "actor": "carol"})
    proc, out = run(env, op="acquire", pr_number=8, actor="bob")
    assert proc.returncode == 0, proc.stderr
    assert out == {"status": "other", "holder": "9", "holder-actor": "carol"}


@pytest.mark.parametrize(
    "seeded,expected", [(None, "free"), (7, "self"), (9, "other")]
)
def test_check_never_writes(env, seeded, expected):
    if seeded:
        seed(env, seeded)
    _, out = run(env, op="check", pr_number=7)
    assert out["status"] == expected
    assert lock_file(env).exists() == bool(seeded)


def test_access_denied_is_an_error_never_free(env):
    env["FAKE_MODE"] = "denied"
    proc, out = run(env, op="check", pr_number=7)
    assert proc.returncode != 0
    assert "status" not in out
    assert "AccessDenied" in proc.stderr


def test_release_by_holder_deletes(env):
    seed(env, 7)
    _, out = run(env, op="release", pr_number=7)
    assert out["status"] == "released"
    assert not lock_file(env).exists()


def test_release_by_non_holder_is_a_no_op(env):
    seed(env, 9)
    proc, out = run(env, op="release", pr_number=7)
    assert proc.returncode == 0
    assert out["status"] == "other" and out["holder"] == "9"
    assert lock_file(env).exists()


def test_release_when_free_is_a_no_op(env):
    proc, out = run(env, op="release", pr_number=7)
    assert proc.returncode == 0 and out["status"] == "free"


def test_force_release_deletes_any_holder_with_no_pr_number(env):
    seed(env, 9)
    proc, out = run(env, op="release", force="true", pr_number="")
    assert proc.returncode == 0, proc.stderr
    assert out["status"] == "released"
    assert not lock_file(env).exists()


def test_release_without_pr_number_or_force_is_an_error(env):
    seed(env, 9)
    proc, _ = run(env, op="release", pr_number="")
    assert proc.returncode != 0
    assert lock_file(env).exists()


def test_release_never_deletes_a_lock_that_changed_hands_after_the_read(env):
    """The holder reads its own lock, then another PR re-takes it before the
    delete lands. The If-Match must reject the delete, and the retry must see
    the new holder and leave it alone."""
    seed(env, 7)
    env["FAKE_MODE"] = "race-delete"
    env["FAKE_RACE_BODY"] = json.dumps({"pr": 9, "actor": "carol"})
    proc, out = run(env, op="release", pr_number=7)
    assert proc.returncode == 0, proc.stderr
    assert out["status"] == "other" and out["holder"] == "9"
    assert json.loads(lock_file(env).read_text())["pr"] == 9


@pytest.mark.parametrize(
    "inputs",
    [
        {"op": "acquire", "pr_number": "7; rm -rf /", "actor": "a"},
        {"op": "acquire", "pr_number": "7", "actor": "a b"},
        {"op": "acquire", "pr_number": "7", "actor": ""},
        {"op": "check", "pr_number": ""},
        {"op": "bogus", "pr_number": "7"},
    ],
)
def test_bad_input_is_rejected_before_touching_s3(env, inputs):
    proc, _ = run(env, **inputs)
    assert proc.returncode != 0
    assert not lock_file(env).exists()


def test_custom_state_key_names_the_lock_object(env):
    proc, _ = run(env, op="acquire", pr_number=7, actor="alice", state_key="repo/terraform.tfstate")
    assert proc.returncode == 0, proc.stderr
    assert (Path(env["_store"]) / "repo__terraform.tfstate.planlock").exists()
