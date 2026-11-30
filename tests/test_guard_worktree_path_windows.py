"""guard-worktree-path on Windows: git prints D:/repo, the session cwd is d:\\repo and Git Bash
writes /d/repo. All three spell the same folder, so a worktree under .claude/worktrees/ must be
allowed and one next to the repo still denied. Runs the Windows path rules on any OS via ntpath."""
import importlib.util
import ntpath
from pathlib import Path

import pytest

HOOK = Path(__file__).resolve().parent.parent / "hooks" / "guard-worktree-path.py"


@pytest.fixture
def guard():
    spec = importlib.util.spec_from_file_location("guard_worktree_path", HOOK)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.PATH, mod.WINDOWS = ntpath, True
    return mod


def root_from_git(guard):
    return lambda d: guard.repo_root("D:/cws-wcn-operations")  # what `git rev-parse --show-toplevel` prints


@pytest.mark.parametrize("cmd", [
    "git worktree add .claude/worktrees/issue-1-build -b issue-1 origin/main",
    "git worktree add /d/cws-wcn-operations/.claude/worktrees/issue-1-build -b issue-1",
    "git worktree add D:/cws-wcn-operations/.claude/worktrees/issue-1-build -b issue-1",
    "cd /d/cws-wcn-operations && git worktree add .claude/worktrees/issue-1-qa issue-1",
])
def test_inside_allowed_dir_is_allowed_whatever_the_spelling(guard, cmd):
    assert guard.check(cmd, "d:\\cws-wcn-operations", root_from_git(guard), {}) is None


@pytest.mark.parametrize("cmd", [
    "git worktree add ../cws-feature -b feature",
    "git worktree add /d/elsewhere/wt -b feature",
])
def test_outside_allowed_dir_is_still_denied(guard, cmd):
    assert guard.check(cmd, "d:\\cws-wcn-operations", root_from_git(guard), {}).startswith("Blocked")


def test_repo_root_from_inside_a_worktree(guard):
    assert guard.repo_root("D:/repo/.claude/worktrees/issue-1-build") == ntpath.normcase("d:\\repo")
