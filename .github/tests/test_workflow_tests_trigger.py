"""Contract tests for when `workflow-tests.yml` starts.

A release-please PR changes only a `CHANGELOG.md` and the manifest. When it
starts a new major version, the `<component>/v<major>` tag doesn't exist until
`release-please.yml` runs after the merge, so `test_floating_tag_exists` can't
pass on the PR or on the push to `main`. The `paths` filters keep the workflow
from starting in both cases.
"""

from __future__ import annotations

import re

import pytest

from conftest import WORKFLOWS_DIR, load_yaml, trigger_block

TRIGGERS = trigger_block(load_yaml(WORKFLOWS_DIR / "workflow-tests.yml"))


def matches(pattern: str, path: str) -> bool:
    """Match one path against the subset of GitHub's filter syntax used here."""
    regex = {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*"}
    parts = re.split(r"(\*\*/|\*\*|\*)", pattern)
    return bool(re.fullmatch("".join(regex.get(p, re.escape(p)) for p in parts), path))


def starts(event: str, changed: list[str]) -> bool:
    """Return whether `event` starts the workflow for these changed files.

    GitHub applies the patterns in order, so the last match decides each file.
    One included file is enough to start the workflow.
    """

    def included(path: str) -> bool:
        result = False
        for pattern in TRIGGERS[event]["paths"]:
            if matches(pattern.removeprefix("!"), path):
                result = not pattern.startswith("!")
        return result

    return any(included(path) for path in changed)


@pytest.mark.parametrize("event", ["pull_request", "push"])
class TestContractTestsTrigger:
    def test_release_pr_does_not_start_the_tests(self, event):
        assert not starts(
            event,
            [
                ".github/actions/terraform-init/CHANGELOG.md",
                ".release-please-manifest.json",
            ],
        )

    @pytest.mark.parametrize(
        "path",
        [
            ".github/actions/terraform-init/action.yml",
            ".github/workflows/reusable-test-go.yml",
            ".github/tests/conftest.py",
        ],
    )
    def test_change_under_test_starts_the_tests(self, event, path):
        assert starts(event, [path])
        assert starts(event, [".github/actions/terraform-init/CHANGELOG.md", path])
