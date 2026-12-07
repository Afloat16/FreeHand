"""A remote's name is a configured identifier, and may itself contain slashes."""
import pytest

from freehand import gitflow
from test_workbench import git


@pytest.mark.parametrize("remote", ["origin", "team/origin"])
def test_summary_keeps_the_full_remote_name_and_default_branch(tmp_path, remote):
    git(tmp_path, "init", "-b", "main")
    git(tmp_path, "commit", "--allow-empty", "-m", "initial")
    git(tmp_path, "remote", "add", remote, "https://github.com/example/project.git")
    git(tmp_path, "update-ref", f"refs/remotes/{remote}/main", "HEAD")
    git(tmp_path, "symbolic-ref", f"refs/remotes/{remote}/HEAD", f"refs/remotes/{remote}/main")
    git(tmp_path, "branch", f"--set-upstream-to={remote}/main", "main")
    summary = gitflow.summary(tmp_path, pr=False)
    assert summary["upstream"] == f"{remote}/main"
    assert summary["remote"] == remote
    assert summary["default"] == "main"
    assert summary["web"] == "https://github.com/example/project"
    assert summary["quick"]["label"] == "Up to date"


def test_default_branch_removes_the_whole_remote_prefix(tmp_path):
    git(tmp_path, "init", "-b", "main")
    git(tmp_path, "commit", "--allow-empty", "-m", "initial")
    git(tmp_path, "symbolic-ref", "refs/remotes/team/origin/HEAD", "refs/remotes/team/origin/release/current")
    assert gitflow.default_branch(tmp_path, "team/origin") == "release/current"
