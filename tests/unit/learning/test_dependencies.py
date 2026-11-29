"""Deterministic graph model used by Chapter 2 prediction practice."""

import pytest

from actionspath.learning.dependencies import predict_job_statuses


def test_failed_prerequisite_skips_descendants_but_not_independent_jobs():
    jobs = {"build": {}, "lint": {}, "package": {"needs": ["build", "lint"]},
            "deploy": {"needs": "package"}}
    assert predict_job_statuses(jobs, ["build"]) == {
        "build": "failed", "lint": "success", "package": "skipped", "deploy": "skipped",
    }
    assert predict_job_statuses(jobs, []) == {job: "success" for job in jobs}


@pytest.mark.parametrize("jobs", [
    {"a": {"needs": "missing"}},
    {"a": {"needs": "b"}, "b": {"needs": "a"}},
    {"a": {"if": "always()"}},
])
def test_unsupported_or_invalid_graphs_fail_closed(jobs):
    with pytest.raises(ValueError):
        predict_job_statuses(jobs, [])
