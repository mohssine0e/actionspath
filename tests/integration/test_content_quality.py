from pathlib import Path

from actionspath.content.quality import check_course_content


def test_course_content_contract():
    root = Path(__file__).resolve().parents[2] / "actionspath/data"
    assert check_course_content(root / "chapters", root / "labs") == []


def test_content_lint_catches_mistyped_scenario_job(tmp_path):
    chapters = tmp_path / "chapters"
    labs = tmp_path / "labs"
    chapters.mkdir()
    labs.mkdir()
    (chapters / "01-example.yaml").write_text("""chapter: {number: 1, title: Example}
concepts: [{title: Intro, content: Text}]
scenarios:
  - id: broken-job-reference
    manifest: |
      on: [push]
      jobs:
        build:
          runs-on: ubuntu-latest
          steps: [{run: echo test}]
    solution_validation:
      type: workflow
      file: .github/workflows/ci.yml
      assertions:
        - path: jobs.test.runs-on
          equals: ubuntu-latest
""")
    assert any("missing starter job 'test'" in issue for issue in check_course_content(chapters, labs))
