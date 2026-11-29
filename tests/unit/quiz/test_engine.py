"""Tests for quiz engine."""

import pytest
from unittest.mock import patch, MagicMock

from actionspath.quiz.engine import QuizEngine, QuizResult
from actionspath.content.loader import load_chapter


def test_prediction_pilot_accepts_equivalent_order_and_rejects_independent_job():
    question = next(q for q in load_chapter(2)["quiz"]["questions"] if q["type"] == "predict_execution")
    engine = QuizEngine(2, {"questions": [question]})
    assert engine._validate_answer(question, "package, deploy")
    assert engine._validate_answer(question, "deploy package")
    assert not engine._validate_answer(question, "package, lint")
    assert "independent" in engine._pilot_feedback(question, "package, lint").lower()
    assert "missed" in engine._pilot_feedback(question, "package").lower()


def test_log_diagnosis_pilot_requires_cause_and_direct_repair():
    question = next(q for q in load_chapter(3)["quiz"]["questions"] if q["type"] == "log_diagnosis")
    engine = QuizEngine(3, {"questions": [question]})
    assert engine._validate_answer(question, "b,c")
    assert engine._validate_answer(question, "B C")
    assert not engine._validate_answer(question, "B,B")
    assert not engine._validate_answer(question, "A,C")
    assert "root cause fits" in engine._pilot_feedback(question, "B,B").lower()


@pytest.mark.parametrize("chapter,question_id,right,wrong", [
    (2, "ch02-predict-independent-branch", "compile,integration,report", "compile,unit,report"),
    (2, "ch02-choose-minimal-edge", "A", "D"),
    (2, "ch02-predict-two-failures", "release,preview,package", "release,preview,package,archive"),
    (2, "ch02-recover-dependent-notification", "A", "B"),
    (2, "ch02-predict-release-path", "compile,unit,docs,site,artifact,site_index", "compile,unit,docs,site"),
    (3, "ch03-diagnose-runner-key-level", "B,A", "A,A"),
    (3, "ch03-follow-first-failure", "A", "B"),
    (3, "ch03-diagnose-working-directory", "A,B,C", "A,A,C"),
    (3, "ch03-preserve-failing-test", "A", "B"),
    (3, "ch03-diagnose-artifact-path", "A,C,B", "A,A,B"),
])
def test_new_quiz_cases_accept_intended_reasoning_and_reject_plausible_error(
    chapter, question_id, right, wrong
):
    question = next(q for q in load_chapter(chapter)["quiz"]["questions"] if q["id"] == question_id)
    engine = QuizEngine(chapter, {"questions": [question]})
    assert engine._validate_answer(question, right)
    assert not engine._validate_answer(question, wrong)


def test_required_pilot_question_cannot_be_replaced_or_skipped_for_mastery():
    question = next(q for q in load_chapter(2)["quiz"]["questions"] if q["type"] == "predict_execution")
    engine = QuizEngine(2, {"passing_score": 70, "questions": [question]})
    with patch("actionspath.quiz.engine.get_error_bank_questions", return_value=[
        {"id": "old-error", "question": "Old mistake", "type": "true_false", "correct": True, "points": 10}
    ]):
        engine.prepare_questions(error_bank_percent=100)
    assert engine.questions[0]["id"] == question["id"]
    engine.total_points = 10
    engine.skip_question()
    assert engine.get_summary()["passed"] is False
    assert engine.get_summary()["required_passed"] is False


def test_recalled_question_from_other_chapter_does_not_become_required_for_mastery():
    current = {"id": "current", "question": "Current", "type": "true_false", "correct": True, "points": 10}
    recalled = {"id": "recalled", "question": "Recalled", "type": "true_false", "correct": True,
                "points": 10, "required_for_mastery": True, "_question_key": "2:recalled"}
    engine = QuizEngine(3, {"questions": [current]})
    with patch("actionspath.quiz.engine.get_error_bank_questions", return_value=[recalled]):
        engine.prepare_questions(error_bank_percent=100)
    assert engine.questions[0]["id"] == "recalled"
    assert engine.questions[0]["required_for_mastery"] is False


def test_old_five_question_pilot_attempt_restarts_after_quiz_expansion():
    content = load_chapter(2)
    engine = QuizEngine(2, content["quiz"])
    old_keys = [f"2:{question['id']}" for question in content["quiz"]["questions"][:5]]
    assert not engine.prepare_questions(question_keys=old_keys)


def test_transfer_log_feedback_distinguishes_evidence_from_repair():
    question = next(q for q in load_chapter(3)["quiz"]["questions"]
                    if q["id"] == "ch03-diagnose-artifact-path")
    engine = QuizEngine(3, {"questions": [question]})
    assert "evidence" in engine._pilot_feedback(question, "A,A,B").lower()
    assert "repair" in engine._pilot_feedback(question, "A,C,A").lower()
    assert "cause, evidence, repair" in engine._pilot_feedback(question, "A,B").lower()


@pytest.fixture
def sample_quiz_data():
    """Sample quiz data for testing."""
    return {
        "passing_score": 70,
        "questions": [
            {
                "type": "multiple_choice",
                "question": "What is a Pod?",
                "options": [
                    "A single container",
                    "The smallest deployable unit",
                    "A node",
                    "A namespace",
                ],
                "correct": 1,
                "explanation": "A Pod is the smallest deployable unit in K8s.",
                "points": 5,
            },
            {
                "type": "true_false",
                "question": "Pods can contain multiple containers.",
                "correct": True,
                "explanation": "Yes, pods can have multiple containers.",
                "points": 5,
            },
            {
                "type": "command_challenge",
                "question": "List all pods in the cluster.",
                "expected_contains": "kubectl get pods",
                "alternatives": ["kubectl get po", "kubectl get pods -A"],
                "hint": "Use kubectl get",
                "explanation": "kubectl get pods lists all pods.",
                "points": 10,
            },
            {
                "type": "fill_yaml",
                "question": "What status shows a healthy node?",
                "yaml_template": "STATUS: ____",
                "expected": "Ready",
                "explanation": "Ready indicates a healthy node.",
                "points": 10,
            },
        ],
    }


class TestQuizEngineInit:
    """Tests for QuizEngine initialization."""

    def test_init_basic(self, sample_quiz_data):
        """Test basic initialization."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)

        assert engine.chapter == 1
        assert len(engine.original_questions) == 4
        assert engine.passing_score == 70
        assert engine.current_index == 0
        assert engine.total_points == 0
        assert engine.hints_used == 0

    def test_init_empty_quiz(self):
        """Test initialization with empty quiz data."""
        engine = QuizEngine(chapter=1, quiz_data={})

        assert len(engine.original_questions) == 0
        assert engine.passing_score == 70  # Default

    def test_init_custom_passing_score(self):
        """Test initialization with custom passing score."""
        quiz_data = {"passing_score": 80, "questions": []}
        engine = QuizEngine(chapter=1, quiz_data=quiz_data)

        assert engine.passing_score == 80


class TestPrepareQuestions:
    """Tests for prepare_questions method."""

    def test_prepare_without_error_bank(self, sample_quiz_data):
        """Test prepare questions without error bank."""
        with patch("actionspath.quiz.engine.get_error_bank_questions", return_value=[]):
            engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
            engine.prepare_questions(error_bank_percent=20)

            assert len(engine.questions) == 4
            assert engine.max_points == 30  # 5 + 5 + 10 + 10

    def test_prepare_with_error_bank(self, sample_quiz_data):
        """Test prepare questions with error bank questions."""
        error_question = {
            "type": "multiple_choice",
            "question": "Error bank question",
            "options": ["A", "B", "C", "D"],
            "correct": 0,
            "points": 5,
        }

        with patch(
            "actionspath.quiz.engine.get_error_bank_questions",
            return_value=[error_question],
        ):
            engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
            engine.prepare_questions(error_bank_percent=20)

            # Should have replaced 1 question (20% of 4 = ~1)
            assert len(engine.questions) == 4
            # At least one question should be from error bank
            assert len(engine._error_bank_indices) >= 1


class TestMultipleChoice:
    """Tests for multiple choice validation."""

    def test_correct_answer(self, sample_quiz_data):
        """Test correct multiple choice answer."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)

        result = engine.check_answer("B")  # correct is index 1

        assert result.correct is True
        assert result.points_earned == 5
        assert engine.total_points == 5

    def test_wrong_answer(self, sample_quiz_data):
        """Test wrong multiple choice answer."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)

        result = engine.check_answer("A")  # Wrong

        assert result.correct is False
        assert result.points_earned == 0
        assert engine.total_points == 0

    def test_case_insensitive(self, sample_quiz_data):
        """Test case insensitive answer."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)

        result = engine.check_answer("b")  # Lowercase

        assert result.correct is True

    def test_invalid_letter(self, sample_quiz_data):
        """Test invalid answer letter."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)

        result = engine.check_answer("E")  # Invalid

        assert result.correct is False


class TestTrueFalse:
    """Tests for true/false validation."""

    def test_true_answer_correct(self, sample_quiz_data):
        """Test correct true answer."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)
        engine.current_index = 1  # True/false question

        # Test various true formats
        for answer in ["A", "a", "True", "true", "T", "t", "Yes", "yes", "Y", "y"]:
            engine.answers = {}  # Reset
            engine.total_points = 0
            result = engine.check_answer(answer)
            assert result.correct is True, f"Failed for answer: {answer}"

    def test_false_answer(self, sample_quiz_data):
        """Test false answer."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)
        engine.current_index = 1  # True/false question (correct is True)

        # False answers should be wrong
        for answer in ["B", "b", "False", "false", "F", "f", "No", "no", "N", "n"]:
            engine.answers = {}
            engine.total_points = 0
            result = engine.check_answer(answer)
            assert result.correct is False, f"Should be wrong for: {answer}"


class TestCommandChallenge:
    """Tests for command challenge validation."""

    def test_exact_match(self, sample_quiz_data):
        """Test exact command match."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)
        engine.current_index = 2  # Command challenge

        result = engine.check_answer("kubectl get pods")

        assert result.correct is True
        assert result.points_earned == 10

    def test_partial_match(self, sample_quiz_data):
        """Test command with additional flags."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)
        engine.current_index = 2

        result = engine.check_answer("kubectl get pods -n default")

        assert result.correct is True  # Contains expected

    def test_alternative_match(self, sample_quiz_data):
        """Test alternative command."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)
        engine.current_index = 2

        result = engine.check_answer("kubectl get po")

        assert result.correct is True  # Matches alternative

    def test_wrong_command(self, sample_quiz_data):
        """Test wrong command."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)
        engine.current_index = 2

        result = engine.check_answer("kubectl describe pods")

        assert result.correct is False


class TestFillYaml:
    """Tests for fill YAML validation."""

    def test_exact_match(self, sample_quiz_data):
        """Test exact value match."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)
        engine.current_index = 3  # Fill YAML question

        result = engine.check_answer("Ready")

        assert result.correct is True
        assert result.points_earned == 10

    def test_case_sensitive(self, sample_quiz_data):
        """YAML values must match their expected case."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)
        engine.current_index = 3

        result = engine.check_answer("ready")

        assert result.correct is False

    def test_with_whitespace(self, sample_quiz_data):
        """Test with leading/trailing whitespace."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)
        engine.current_index = 3

        result = engine.check_answer("  Ready  ")

        assert result.correct is True

    def test_wrong_value(self, sample_quiz_data):
        """Test wrong value."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)
        engine.current_index = 3

        result = engine.check_answer("NotReady")

        assert result.correct is False


class TestSkipQuestion:
    """Tests for skip_question method."""

    def test_skip_advances_index(self, sample_quiz_data):
        """Test that skip advances to next question."""
        with patch("actionspath.quiz.engine.save_to_error_bank"):
            engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
            engine.prepare_questions(error_bank_percent=0)

            assert engine.current_index == 0
            engine.skip_question()
            assert engine.current_index == 1

    def test_skip_awards_zero_points(self, sample_quiz_data):
        """Test that skip gives 0 points."""
        with patch("actionspath.quiz.engine.save_to_error_bank"):
            engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
            engine.prepare_questions(error_bank_percent=0)

            engine.skip_question()

            assert engine.total_points == 0
            assert 0 in engine.answers
            assert engine.answers[0]["correct"] is False

    def test_skip_saves_to_error_bank(self, sample_quiz_data):
        """Test that skip saves question to error bank."""
        with patch("actionspath.quiz.engine.save_to_error_bank") as mock_save:
            engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
            engine.prepare_questions(error_bank_percent=0)

            engine.skip_question()

            mock_save.assert_called_once()
            call_args = mock_save.call_args
            assert call_args[1]["chapter"] == 1
            assert call_args[1]["user_answer"] == "skipped"


class TestQuizCompletion:
    """Tests for quiz completion."""

    def test_is_complete_false(self, sample_quiz_data):
        """Test is_complete returns False when questions remain."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)

        assert engine.is_complete() is False

    def test_is_complete_true(self, sample_quiz_data):
        """Test is_complete returns True when all answered."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)
        engine.current_index = 4  # Past all questions

        assert engine.is_complete() is True

    def test_get_summary(self, sample_quiz_data):
        """Test get_summary returns correct stats."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)

        # Answer 2 questions correctly
        engine.check_answer("B")  # Correct (5 pts)
        engine.advance()
        engine.check_answer("A")  # Correct (5 pts)
        engine.advance()
        engine.current_index = 4  # Complete

        summary = engine.get_summary()

        assert summary["score"] == 10
        assert summary["max_score"] == 30
        assert summary["correct"] == 2
        assert summary["total"] == 4
        assert summary["percentage"] == 33  # 10/30 = 33%
        assert summary["passed"] is False  # < 70%

    def test_summary_distinguishes_retry_and_skip(self, sample_quiz_data):
        with patch("actionspath.quiz.engine.save_to_error_bank"):
            engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
            engine.prepare_questions(error_bank_percent=0)
            engine.record_wrong_answer("A")
            engine.record_wrong_answer("C")
            engine.check_answer("B")
            engine.advance()
            engine.skip_question()
            summary = engine.get_summary()
            assert summary["first_try_correct"] == 0
            assert summary["wrong_attempts"] == 2
            assert summary["retried_questions"] == 1
            assert summary["skipped_questions"] == 1
            assert summary["static_clues_shown"] == 1


class TestAIHints:
    """Tests for AI hint functionality."""

    def test_hint_without_gemini(self, sample_quiz_data):
        """Test AI hint when gemini not available."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)

        hint = engine.get_ai_hint()

        assert hint is None
        # Points should not be deducted when no gemini client
        assert engine.total_points == 0
        # hints_used should NOT increment since no hint was given
        assert engine.hints_used == 0

    def test_hint_deducts_points(self, sample_quiz_data):
        """Test AI hint deducts points only on success."""
        mock_gemini = MagicMock()
        mock_gemini.answer_question.return_value = "Try thinking about what kubectl get does."

        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data, gemini_client=mock_gemini)
        engine.prepare_questions(error_bank_percent=0)
        engine.total_points = 10  # Start with some points

        hint = engine.get_ai_hint()

        assert hint is not None
        assert engine.total_points == 8  # 10 - 2 penalty
        assert engine.hints_used == 1
        # Verify answer_question was called with correct params
        mock_gemini.answer_question.assert_called_once()

    def test_hint_failure_no_point_deduction(self, sample_quiz_data):
        """Test that points are NOT deducted when AI hint fails."""
        mock_gemini = MagicMock()
        mock_gemini.answer_question.return_value = None  # AI fails to respond

        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data, gemini_client=mock_gemini)
        engine.prepare_questions(error_bank_percent=0)
        engine.total_points = 10  # Start with some points

        hint = engine.get_ai_hint()

        assert hint is None
        # Points should NOT be deducted on failure
        assert engine.total_points == 10
        # hints_used should NOT increment on failure
        assert engine.hints_used == 0


class TestStatePersistence:
    """Tests for state save/restore."""

    def test_get_state_for_persistence(self, sample_quiz_data):
        """Test getting state for saving."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)
        engine.check_answer("B")  # Correct
        engine.advance()
        engine.hints_used = 2

        state = engine.get_state_for_persistence()

        assert state["current_index"] == 1
        assert state["total_points"] == 5
        assert state["hints_used"] == 2
        assert 0 in state["answers"]

    def test_restore_state(self, sample_quiz_data):
        """Test restoring from saved state."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)

        saved_state = {
            "current_index": 2,
            "answers": {0: {"answer": "B", "correct": True, "points": 5}},
            "total_points": 15,
            "hints_used": 1,
        }

        engine.restore_state(saved_state)

        assert engine.current_index == 2
        assert engine.total_points == 15
        assert engine.hints_used == 1
        assert 0 in engine.answers


class TestUnlimitedRetries:
    """Tests for unlimited retry functionality."""

    def test_retry_keeps_learning_but_not_first_try_points(self, sample_quiz_data):
        """A correct retry can advance without counting as first-try recall."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)

        # Wrong answer
        result1 = engine.check_answer("A")
        engine.record_wrong_answer("A")
        assert result1.correct is False
        assert engine.total_points == 0

        # Retry with correct answer
        result2 = engine.check_answer("B")
        assert result2.correct is True
        assert engine.total_points == 0

    def test_multiple_retries_no_first_try_points(self, sample_quiz_data):
        """Repeated attempts do not inflate quiz mastery score."""
        engine = QuizEngine(chapter=1, quiz_data=sample_quiz_data)
        engine.prepare_questions(error_bank_percent=0)

        # Multiple wrong answers
        engine.check_answer("A")
        engine.record_wrong_answer("A")
        engine.check_answer("C")
        engine.record_wrong_answer("C")
        engine.check_answer("D")
        engine.record_wrong_answer("D")

        # Finally correct
        result = engine.check_answer("B")
        assert result.correct is True
        assert engine.total_points == 0
