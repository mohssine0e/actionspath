"""Small job-dependency model for prediction exercises.

Only unconditional `needs` relationships are modeled. No GitHub runner,
expression, matrix or event behavior is implied by these results.
"""

from typing import Any


def predict_job_statuses(jobs: dict[str, Any], failed_jobs: list[str]) -> dict[str, str]:
    """Return final success/failed/skipped statuses for an unconditional DAG."""
    if not isinstance(jobs, dict) or not jobs:
        raise ValueError("Prediction needs at least one job")
    if not isinstance(failed_jobs, list) or not all(isinstance(item, str) for item in failed_jobs):
        raise ValueError("Failed jobs must be a list of job IDs")
    if set(failed_jobs) - set(jobs):
        raise ValueError("Failed job is not present in the graph")
    dependencies: dict[str, list[str]] = {}
    for job_id, definition in jobs.items():
        if not isinstance(job_id, str) or not isinstance(definition, dict):
            raise ValueError("Each job needs an ID and a mapping")
        if set(definition) - {"needs"}:
            raise ValueError("This model supports only unconditional needs relationships")
        needs = definition.get("needs", [])
        if isinstance(needs, str):
            needs = [needs]
        if not isinstance(needs, list) or not all(isinstance(item, str) and item in jobs for item in needs):
            raise ValueError("A job refers to an unknown dependency")
        dependencies[job_id] = needs

    remaining = set(jobs)
    statuses: dict[str, str] = {}
    while remaining:
        ready = [job_id for job_id in jobs if job_id in remaining
                 and all(parent in statuses for parent in dependencies[job_id])]
        if not ready:
            raise ValueError("Job graph has a cycle")
        for job_id in ready:
            if any(statuses[parent] != "success" for parent in dependencies[job_id]):
                statuses[job_id] = "skipped"
            elif job_id in failed_jobs:
                statuses[job_id] = "failed"
            else:
                statuses[job_id] = "success"
            remaining.remove(job_id)
    return statuses
