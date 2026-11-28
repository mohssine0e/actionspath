from pathlib import Path

from actionspath.content.quality import check_course_content


def test_course_content_contract():
    root = Path(__file__).resolve().parents[2] / "actionspath/data"
    assert check_course_content(root / "chapters", root / "labs") == []
