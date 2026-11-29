"""Keep all test-created course state away from a learner's home directory."""

import pytest


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    """Apply to in-process CLI tests and their spawned CLI subprocesses."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
