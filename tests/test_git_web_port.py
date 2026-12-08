from freehand import gitflow
from test_gitflow import repo
from test_workbench import git


def test_git_summary_preserves_the_https_host_port(tmp_path):
    repo(tmp_path)
    git(tmp_path, "remote", "add", "origin", "https://git.example.test:8443/team/project.git")
    summary = gitflow.summary(tmp_path, pr=False)
    assert summary["web"] == "https://git.example.test:8443/team/project"


def test_ssh_transport_port_is_not_used_as_a_web_port():
    remote = "ssh://git@git.example.test:2222/team/project.git"
    assert gitflow.web_url(remote) == "https://git.example.test/team/project"
