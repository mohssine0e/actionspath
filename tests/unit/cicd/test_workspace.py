"""Unit tests for WorkspaceManager."""

from pathlib import Path
import tempfile
import pytest

from actionspath.cicd.workspace import WorkspaceManager


def test_create_workspace_initializes_structure_and_git():
    with tempfile.TemporaryDirectory() as tmp:
        wm = WorkspaceManager(base_dir=tmp)
        ws = wm.create_workspace("01", "intro")

        assert ws.exists()
        assert (ws / ".github" / "workflows").is_dir()
        assert (ws / ".git").is_dir()
        assert (ws / "README.md").is_file()


def test_workspace_resume_reset_and_cleanup_are_idempotent(tmp_path):
    wm = WorkspaceManager(base_dir=tmp_path / "workspaces")
    ws = wm.create_workspace(2, "practice", init_git=False)
    (ws / "README.md").write_text("learner edits")
    assert wm.create_workspace(2, "practice", init_git=False) == ws
    assert (ws / "README.md").read_text() == "learner edits"
    assert wm.create_workspace(2, "practice", init_git=False, force_clean=True) == ws
    assert "learner edits" not in (ws / "README.md").read_text()
    assert wm.clean_all_workspaces() == 1
    assert wm.clean_all_workspaces() == 0


def test_write_and_get_workflow():
    with tempfile.TemporaryDirectory() as tmp:
        wm = WorkspaceManager(base_dir=tmp)
        ws = wm.create_workspace("02", "syntax")
        content = "name: CI\non: push\njobs:\n  test:\n    runs-on: ubuntu-latest\n"

        wf_path = wm.write_workflow(ws, "ci.yml", content)
        assert wf_path.is_file()

        retrieved = wm.get_workflow(ws, "ci.yml")
        assert retrieved == content

        workflows = wm.list_workflows(ws)
        assert len(workflows) == 1
        assert workflows[0].name == "ci.yml"


def test_commit_changes():
    with tempfile.TemporaryDirectory() as tmp:
        wm = WorkspaceManager(base_dir=tmp)
        ws = wm.create_workspace("03", "commit_test")
        wm.write_workflow(ws, "deploy.yml", "name: Deploy\non: release\n")
        ok = wm.commit_changes(ws, "Add deploy workflow")
        assert ok is True


def test_clean_workspace():
    with tempfile.TemporaryDirectory() as tmp:
        wm = WorkspaceManager(base_dir=tmp)
        ws = wm.create_workspace("04", "clean_test")
        assert ws.exists()
        cleaned = wm.clean_workspace(ws)
        assert cleaned is True
        assert not ws.exists()


def test_workspace_rejects_escaping_identifiers_and_symlinks(tmp_path):
    wm = WorkspaceManager(base_dir=tmp_path / "workspaces")
    with pytest.raises(ValueError):
        wm.get_workspace_path("../../outside", "practice")
    with pytest.raises(ValueError):
        wm.get_workspace_path(1, "../outside")

    outside = tmp_path / "outside"
    outside.mkdir()
    sentinel = outside / "sentinel"
    sentinel.write_text("keep")
    wm.ensure_base_dir()
    wm.get_workspace_path(1, "practice").symlink_to(outside, target_is_directory=True)
    with pytest.raises(ValueError):
        wm.create_workspace(1, "practice", init_git=False)
    assert sentinel.read_text() == "keep"


def test_existing_workspace_cannot_redirect_starter_files(tmp_path):
    wm = WorkspaceManager(base_dir=tmp_path / "workspaces")
    ws = wm.get_workspace_path(1, "practice")
    ws.mkdir(parents=True)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "sentinel").write_text("keep")
    (ws / ".github").symlink_to(outside, target_is_directory=True)

    with pytest.raises(ValueError, match="symlinks"):
        wm.create_workspace(1, "practice", init_git=False)
    assert (outside / "sentinel").read_text() == "keep"
    assert not (outside / "workflows").exists()


def test_failed_workspace_reset_does_not_continue_writing(tmp_path, monkeypatch):
    wm = WorkspaceManager(base_dir=tmp_path / "workspaces")
    ws = wm.create_workspace(1, "practice", init_git=False)
    (ws / "README.md").write_text("learner edits")
    monkeypatch.setattr(wm, "clean_workspace", lambda _path: False)

    with pytest.raises(OSError, match="Could not reset"):
        wm.create_workspace(1, "practice", init_git=False, force_clean=True)
    assert (ws / "README.md").read_text() == "learner edits"


def test_workflow_paths_cannot_escape_workspace(tmp_path):
    wm = WorkspaceManager(base_dir=tmp_path / "workspaces")
    ws = wm.create_workspace(1, "practice", init_git=False)
    outside = tmp_path / "outside.yml"
    outside.write_text("keep")

    with pytest.raises(ValueError):
        wm.write_workflow(ws, "../../../outside.yml", "changed")
    with pytest.raises(ValueError):
        wm.get_workflow(ws, "../../../outside.yml")
    (ws / ".github/workflows/link.yml").symlink_to(outside)
    with pytest.raises(ValueError):
        wm.write_workflow(ws, "link.yml", "changed")
    with pytest.raises(ValueError):
        wm.get_workflow(ws, "link.yml")
    assert outside.read_text() == "keep"
    assert all(path.name != "link.yml" for path in wm.list_workflows(ws))


def test_cleanup_only_removes_own_workspaces(tmp_path):
    wm = WorkspaceManager(base_dir=tmp_path / "workspaces")
    own = wm.create_workspace(1, "practice", init_git=False)
    unrelated = wm.base_dir / "notes"
    unrelated.mkdir()
    outside = tmp_path / "chapter_other"
    outside.mkdir()
    (outside / "sentinel").write_text("keep")

    with pytest.raises(ValueError):
        wm.clean_workspace(outside)
    assert wm.clean_all_workspaces() == 1
    assert not own.exists()
    assert unrelated.exists()
    assert (outside / "sentinel").read_text() == "keep"
