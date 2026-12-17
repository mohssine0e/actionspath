"""Quiz engine for kubepath."""

import re
from dataclasses import dataclass, field
from hashlib import sha256
from typing import Any, Optional

from actionspath.utils.progress import (
    get_error_bank_questions,
    save_to_error_bank,
    record_review_success,
)
from actionspath.learning.dependencies import predict_job_statuses


@dataclass
class QuizResult:
    """Result of checking an answer."""

    question_index: int
    correct: bool
    points_earned: int
    max_points: int
    user_answer: str
    explanation: str


class QuizEngine:
    """Engine for running interactive quizzes.

    Handles:
    - Question management with error bank mixing
    - Answer validation for authored quiz and pilot exercise types
    - AI hints (without revealing answers)
    - Score tracking
    - Progress persistence

    Example:
        engine = QuizEngine(chapter=1, quiz_data=quiz_data)
        engine.prepare_questions(error_bank_percent=20)

        while not engine.is_complete():
            question = engine.get_current_question()
            # Display question...
            result = engine.check_answer(user_input)
            if result.correct:
                engine.advance()
    """

    def __init__(
        self,
        chapter: int,
        quiz_data: dict[str, Any],
        gemini_client: Optional[Any] = None,
    ):
        """Initialize the quiz engine.

        Args:
            chapter: Chapter number for this quiz.
            quiz_data: Quiz dictionary from chapter YAML.
            gemini_client: Optional GeminiClient for AI hints.
        """
        self.chapter = chapter
        self.original_questions = []
        for question in quiz_data.get("questions", []):
            item = question.copy()
            stable_id = item.get("id") or sha256(item.get("question", "").encode()).hexdigest()[:12]
            item["_question_key"] = item.get("_question_key") or f"{chapter}:{stable_id}"
            self.original_questions.append(item)
        self.questions: list[dict[str, Any]] = []
        self.passing_score = quiz_data.get("passing_score", 70)
        self.gemini = gemini_client

        self.current_index = 0
        self.answers: dict[int, dict[str, Any]] = {}
        self.total_points = 0
        self.max_points = 0
        self.hints_used = 0
        self.ai_hint_penalty = 2

        # Track which questions came from error bank
        self._error_bank_indices: set[int] = set()
        self.wrong_attempts: dict[int, int] = {}

    def prepare_questions(self, error_bank_percent: int = 20, question_keys: Optional[list[str]] = None) -> bool:
        """Prepare questions by mixing in error bank questions.

        Args:
            error_bank_percent: Percentage of questions to take from error bank.
        """
        if question_keys:
            # A saved attempt from an older chapter version must not omit newly
            # authored questions. Normal review mixing keeps the same length.
            if len(question_keys) != len(self.original_questions):
                return False
            pool = {q["_question_key"]: q for q in self.original_questions}
            for item in get_error_bank_questions(count=100, exclude_chapter=self.chapter, due_only=False):
                key = item.get("_question_key")
                if key:
                    pool[key] = {**item, "_from_error_bank": True, "required_for_mastery": False}
            if all(key in pool for key in question_keys):
                self.questions = [pool[key] for key in question_keys]
                self._error_bank_indices = {i for i, q in enumerate(self.questions) if q.get("_from_error_bank")}
                self.max_points = sum(q.get("points", 0) for q in self.questions)
                return True
            return False

        # Start with original questions
        self.questions = list(self.original_questions)

        # Calculate how many error bank questions to include
        total = len(self.questions)
        error_count = max(1, int(total * error_bank_percent / 100)) if total > 0 and error_bank_percent > 0 else 0

        # Get error bank questions (excluding current chapter to avoid duplicates)
        error_questions = get_error_bank_questions(
            count=error_count,
            exclude_chapter=self.chapter,
        )

        if error_questions:
            import random

            # Replace random questions with error bank questions
            replaceable = [index for index, question in enumerate(self.questions)
                           if not question.get("required_for_mastery")]
            indices_to_replace = random.sample(replaceable, min(len(error_questions), len(replaceable)))

            for i, idx in enumerate(indices_to_replace):
                if i < len(error_questions):
                    # Mark as from error bank
                    error_q = error_questions[i].copy()
                    error_q["_from_error_bank"] = True
                    error_q["required_for_mastery"] = False
                    self.questions[idx] = error_q
                    self._error_bank_indices.add(idx)

        # Calculate max points
        self.max_points = sum(q.get("points", 0) for q in self.questions)
        return True

    def get_current_question(self) -> Optional[dict[str, Any]]:
        """Get the current question.

        Returns:
            Current question dict, or None if quiz is complete.
        """
        if self.current_index >= len(self.questions):
            return None
        return self.questions[self.current_index]

    def check_answer(self, answer: str) -> QuizResult:
        """Check if the answer is correct.

        Does NOT advance to next question - call advance() after correct answer.

        Args:
            answer: User's answer (A/B/C/D, command, or text value).

        Returns:
            QuizResult with correctness, points, and explanation.
        """
        question = self.get_current_question()
        if not question:
            return QuizResult(
                question_index=self.current_index,
                correct=False,
                points_earned=0,
                max_points=0,
                user_answer=answer,
                explanation="No question available.",
            )

        q_type = question.get("type", "multiple_choice")
        points = question.get("points", 0)
        explanation = question.get("explanation", "")

        correct = self._validate_answer(question, answer)
        earned = points if correct and not self.wrong_attempts.get(self.current_index) else 0

        if correct:
            # A retry teaches the answer but first-try score measures recall.
            if self.current_index not in self.answers:
                self.total_points += earned

            self.answers[self.current_index] = {
                "answer": answer,
                "correct": True,
                "points": earned,
            }

            # A due item may recur in its original chapter as well as in review.
            record_review_success(question.get("_question_key") or question.get("question", ""))

        return QuizResult(
            question_index=self.current_index,
            correct=correct,
            points_earned=earned,
            max_points=points,
            user_answer=answer,
            explanation=explanation if correct else self._pilot_feedback(question, answer),
        )

    def validate_answer_format(self, question: dict[str, Any], answer: str) -> Optional[str]:
        """Return a user-facing message when input is malformed for this type.

        A typo or wrong-format answer must not be graded as incorrect or added
        to the error bank.
        """
        raw = (answer or "").strip()
        if not raw:
            return "Enter an answer."
        q_type = question.get("type", "multiple_choice")
        if q_type == "multiple_choice":
            options = question.get("options", [])
            if not options:
                return "Enter an answer."
            upper = raw.upper()
            if len(upper) == 1 and "A" <= upper <= "Z":
                index = ord(upper) - ord("A")
                if 0 <= index < len(options):
                    return None
            if any(str(option).strip().lower() == raw.lower() for option in options):
                return None
            correct_raw = question.get("correct")
            if isinstance(correct_raw, str) and correct_raw.strip().lower() == raw.lower():
                return None
            letters = [chr(ord("A") + index) for index in range(len(options))]
            if len(letters) == 1:
                choices = "A"
            elif len(letters) == 2:
                choices = f"{letters[0]} or {letters[1]}"
            else:
                choices = f"{', '.join(letters[:-1])}, or {letters[-1]}"
            return f"Enter {choices} (or the exact option text)."
        if q_type == "true_false":
            if raw.upper() in ("A", "TRUE", "T", "YES", "Y", "B", "FALSE", "F", "NO", "N"):
                return None
            return "Enter A (True) or B (False)."
        if q_type in {"command_challenge", "fill_yaml"}:
            return None
        if q_type == "predict_execution":
            tokens = [token for token in re.split(r"[\s,]+", raw) if token]
            jobs = set(question.get("jobs", {}))
            unknown = {token for token in tokens if token.lower() != "none" and token not in jobs}
            if unknown:
                return f"Unknown job ID: {', '.join(sorted(unknown))}. Use IDs from the graph, or 'none'."
            return None
        if q_type == "log_diagnosis":
            parts = self._log_answer_parts(raw)
            has_evidence = bool(question.get("evidence_options"))
            expected_count = 3 if has_evidence else 2
            if len(parts) != expected_count:
                return ("Choose cause, evidence, repair letters, such as A,B,C."
                        if has_evidence else "Choose one cause letter and one repair letter, such as A,C.")
            option_groups = [question.get("cause_options", [])]
            if has_evidence:
                option_groups.append(question.get("evidence_options", []))
            option_groups.append(question.get("fix_options", []))
            for letter, options in zip(parts, option_groups):
                if len(letter) != 1 or not ("A" <= letter <= "Z") or ord(letter) - ord("A") >= len(options):
                    return ("Choose cause, evidence, repair letters, such as A,B,C."
                            if has_evidence else "Choose one cause letter and one repair letter, such as A,C.")
            return None
        return None

    def _validate_answer(self, question: dict[str, Any], answer: str) -> bool:
        """Validate answer based on question type.

        Args:
            question: Question dictionary.
            answer: User's answer.

        Returns:
            True if answer is correct.
        """
        q_type = question.get("type", "multiple_choice")
        answer = answer.strip()

        if q_type == "multiple_choice":
            return self._validate_multiple_choice(question, answer)
        elif q_type == "true_false":
            return self._validate_true_false(question, answer)
        elif q_type == "command_challenge":
            return self._validate_command_challenge(question, answer)
        elif q_type == "fill_yaml":
            return self._validate_fill_yaml(question, answer)
        elif q_type == "predict_execution":
            return self._validate_prediction(question, answer)
        elif q_type == "log_diagnosis":
            return self._validate_log_diagnosis(question, answer)

        return False

    @staticmethod
    def _prediction_answer(question: dict[str, Any]) -> set[str]:
        statuses = predict_job_statuses(question["jobs"], question.get("failed_jobs", []))
        return {job for job, status in statuses.items() if status == question["target_status"]}

    def _validate_prediction(self, question: dict[str, Any], answer: str) -> bool:
        selected = set(re.split(r"[\s,]+", answer.strip())) - {""}
        if selected == {"none"}:
            selected = set()
        return selected == self._prediction_answer(question)

    @staticmethod
    def _log_answer_parts(answer: str) -> list[str]:
        return [part.upper() for part in re.split(r"[\s,;/]+", answer.strip()) if part]

    def _validate_log_diagnosis(self, question: dict[str, Any], answer: str) -> bool:
        parts = self._log_answer_parts(answer)
        expected = [question["correct_cause"]]
        if question.get("evidence_options"):
            expected.append(question["correct_evidence"])
        expected.append(question["correct_fix"])
        return parts == expected

    def _pilot_feedback(self, question: dict[str, Any], answer: str) -> str:
        if question.get("type") == "predict_execution":
            selected = set(re.split(r"[\s,]+", answer.strip())) - {"", "none"}
            unknown = selected - set(question["jobs"])
            if unknown:
                return f"Unknown job ID: {', '.join(sorted(unknown))}. Use IDs from the graph."
            statuses = predict_job_statuses(question["jobs"], question.get("failed_jobs", []))
            expected = self._prediction_answer(question)
            extra = selected - expected
            if extra:
                job = sorted(extra)[0]
                status = statuses[job]
                if status == "success":
                    return f"{job} succeeds; an independent or successful branch is not skipped. Trace its own needs."
                return f"{job} ends as {status}, not {question['target_status']}. Trace its own needs."
            return f"You missed at least one {question['target_status']} job. Follow the needs chain one level further."
        if question.get("type") == "log_diagnosis":
            parts = self._log_answer_parts(answer)
            has_evidence = bool(question.get("evidence_options"))
            if len(parts) != (3 if has_evidence else 2):
                return ("Choose cause, evidence, repair letters, such as A,B,C."
                        if has_evidence else "Choose one cause letter and one repair letter, such as A,C.")
            if parts[0] != question["correct_cause"]:
                return "Recheck which command exited nonzero before choosing the root cause."
            if has_evidence and parts[1] != question["correct_evidence"]:
                return "The cause fits. Select the log evidence that directly supports it."
            return "The root cause fits. Choose a repair that directly addresses that failed command."
        return ""

    def _validate_multiple_choice(self, question: dict[str, Any], answer: str) -> bool:
        """Validate multiple choice answer.

        Supports:
        - Letter input: 'A', 'B', 'C', 'D'
        - 'correct' field as index (0-based int)
        - 'correct' field as text matching an option string in 'options'
        - 'correct' field as letter ('A', 'B', 'C', 'D')
        - Direct text input matching the correct answer

        Args:
            question: Question dict with 'options' and 'correct'.
            answer: User answer string.

        Returns:
            True if answer matches the correct option.
        """
        raw_answer = answer.strip()
        upper_answer = raw_answer.upper()
        options = question.get("options", [])
        correct_raw = question.get("correct")

        # Resolve correct_index (0-based) from question specification
        correct_index = -1
        if isinstance(correct_raw, int):
            correct_index = correct_raw
        elif isinstance(correct_raw, str):
            # Check if correct is a letter 'A'..'D'
            if correct_raw.upper() in ("A", "B", "C", "D") and len(correct_raw) == 1:
                correct_index = ord(correct_raw.upper()) - ord("A")
            else:
                # Find matching text in options
                for idx, opt in enumerate(options):
                    if str(opt).strip().lower() == correct_raw.strip().lower():
                        correct_index = idx
                        break

        # Check if user answered with a letter (A, B, C, D)
        if upper_answer in ("A", "B", "C", "D") and len(upper_answer) == 1:
            user_index = ord(upper_answer) - ord("A")
            if correct_index != -1:
                return user_index == correct_index
            if user_index < len(options) and str(correct_raw).strip().lower() == str(options[user_index]).strip().lower():
                return True

        # Check if user typed the literal correct text directly
        if str(correct_raw).strip().lower() == raw_answer.lower():
            return True

        # Check if user typed option text matching correct_index
        if correct_index != -1 and correct_index < len(options):
            if str(options[correct_index]).strip().lower() == raw_answer.lower():
                return True

        return False

    def _validate_true_false(self, question: dict[str, Any], answer: str) -> bool:
        """Validate true/false answer.

        Args:
            question: Question with 'correct' boolean.
            answer: User answer (A=True, B=False, or true/false).

        Returns:
            True if answer matches.
        """
        answer = answer.upper().strip()

        # Support both A/B and true/false
        if answer in ("A", "TRUE", "T", "YES", "Y"):
            user_answer = True
        elif answer in ("B", "FALSE", "F", "NO", "N"):
            user_answer = False
        else:
            return False

        return user_answer == question.get("correct", False)

    def _validate_command_challenge(self, question: dict[str, Any], answer: str) -> bool:
        """Validate command challenge answer.

        Args:
            question: Question with 'expected_contains' and optional 'alternatives'.
            answer: User's command.

        Returns:
            True if answer contains expected text or matches an alternative.
        """
        answer = answer.lower().strip()

        # Check main expected
        expected = question.get("expected_contains", "").lower()
        if expected and expected in answer:
            return True

        # Check alternatives
        # Only check if the alternative is contained in the user's answer
        # (allowing extra flags/arguments), NOT the reverse (which would
        # accept incomplete commands like "kubectl cluster" for "kubectl cluster-info")
        alternatives = question.get("alternatives", [])
        for alt in alternatives:
            if alt.lower() in answer:
                return True

        return False

    def _validate_fill_yaml(self, question: dict[str, Any], answer: str) -> bool:
        """Validate fill-in-the-blank YAML answer.

        Args:
            question: Question with 'expected' value.
            answer: User's answer.

        Returns:
            True if answer matches expected (case-insensitive).
        """
        expected = question.get("expected", "").strip().lower()
        return answer.strip() == question.get("expected", "").strip()

    def skip_question(self) -> None:
        """Skip the current question.

        Awards 0 points and adds question to error bank.
        """
        question = self.get_current_question()
        if not question:
            return

        # Record as skipped
        self.answers[self.current_index] = {
            "answer": "skipped",
            "correct": False,
            "points": 0,
            "skipped": True,
        }

        # Add to error bank (unless it came from error bank)
        if self.current_index not in self._error_bank_indices:
            save_to_error_bank(
                chapter=self.chapter,
                question_data=question,
                user_answer="skipped",
            )

        # Move to next question
        self.current_index += 1

    def advance(self) -> None:
        """Advance to the next question."""
        self.current_index += 1

    def get_ai_hint(self, question: Optional[dict[str, Any]] = None) -> Optional[str]:
        """Get an AI-generated hint for the current question.

        Costs ai_hint_penalty points (only deducted on success).

        Args:
            question: Optional question to get hint for (uses current if not provided).

        Returns:
            Hint text, or None if AI unavailable.
        """
        if not self.gemini:
            return None

        if question is None:
            question = self.get_current_question()

        if not question:
            return None

        # Build context for the AI
        q_type = question.get("type", "multiple_choice")
        q_text = question.get("question", "")

        context = f"Question type: {q_type}\nQuestion: {q_text}"

        if q_type == "multiple_choice":
            options = question.get("options", [])
            context += "\n\nOptions:"
            for i, opt in enumerate(options):
                context += f"\n  [{chr(65 + i)}] {opt}"

        elif q_type == "true_false":
            context += "\n\nOptions: [A] True  [B] False"

        elif q_type == "command_challenge":
            hint = question.get("hint", "")
            if hint:
                context += f"\n\nQuestion hint: {hint}"

        elif q_type == "fill_yaml":
            template = question.get("yaml_template", "")
            if template:
                context += f"\n\nYAML template:\n{template}"

        # Use the GeminiClient's answer_question method which handles
        # configuration and rate limits properly
        hint_text = self.gemini.answer_question(
            context_title="Quiz Question",
            context_content=context,
            learner_question=(
                "Give a concise 2-3 sentence hint that guides the learner without revealing the final answer. "
                "For command questions, show the command shape with placeholders, name the needed verb, resource, flag, or syntax pattern, "
                "and do not provide the complete final command. For YAML questions, describe the field shape without giving the final value. "
                "For multiple choice, point toward the relevant concept without naming the correct option."
            ),
            section_type="quiz",
        )

        if hint_text:
            # Only deduct points and count hint if we got a successful response
            self.total_points = max(0, self.total_points - self.ai_hint_penalty)
            self.hints_used += 1
            return hint_text[:400]

        return None

    def is_complete(self) -> bool:
        """Check if quiz is complete.

        Returns:
            True if all questions have been answered.
        """
        return self.current_index >= len(self.questions)

    def get_summary(self) -> dict[str, Any]:
        """Get quiz summary statistics.

        Returns:
            Dictionary with score, max_score, correct count, passed status, etc.
        """
        correct_count = sum(1 for a in self.answers.values() if a.get("correct", False))
        percentage = int((self.total_points / self.max_points) * 100) if self.max_points > 0 else 0
        required_passed = all(
            self.answers.get(index, {}).get("correct", False)
            for index, question in enumerate(self.questions)
            if question.get("required_for_mastery")
        )
        passed = percentage >= self.passing_score and required_passed

        return {
            "score": self.total_points,
            "max_score": self.max_points,
            "correct": correct_count,
            "first_try_correct": sum(1 for i, a in self.answers.items() if a.get("correct") and not self.wrong_attempts.get(i)),
            "wrong_attempts": sum(self.wrong_attempts.values()),
            "retried_questions": sum(bool(self.wrong_attempts.get(i)) for i, a in self.answers.items() if a.get("correct")),
            "skipped_questions": sum(bool(a.get("skipped") or a.get("answer") == "skipped") for a in self.answers.values()),
            "static_clues_shown": sum(max(0, count - 1) for count in self.wrong_attempts.values()),
            "total": len(self.questions),
            "percentage": percentage,
            "passed": passed,
            "required_passed": required_passed,
            "hints_used": self.hints_used,
            "question_keys": [q.get("_question_key", "") for q in self.questions],
            "hint_penalty_total": self.hints_used * self.ai_hint_penalty,
            "error_bank_questions": len(self._error_bank_indices),
        }

    def restore_state(self, state: dict[str, Any]) -> None:
        """Restore quiz state from saved progress.

        Args:
            state: Saved state dictionary with current_index, answers, etc.
        """
        self.current_index = state.get("current_index", 0)
        self.answers = {int(k): v for k, v in state.get("answers", {}).items()}
        self.total_points = state.get("total_points", 0)
        self.hints_used = state.get("hints_used", 0)
        self.wrong_attempts = {int(k): int(v) for k, v in state.get("wrong_attempts", {}).items()}

    def get_state_for_persistence(self) -> dict[str, Any]:
        """Get current state for saving to progress file.

        Returns:
            State dictionary suitable for JSON serialization.
        """
        return {
            "current_index": self.current_index,
            "answers": self.answers,
            "total_points": self.total_points,
            "hints_used": self.hints_used,
            "question_keys": [q.get("_question_key", "") for q in self.questions],
            "wrong_attempts": self.wrong_attempts,
        }

    def record_wrong_answer(self, answer: str) -> None:
        """Record a wrong answer and add question to error bank.

        Called when user gets a question wrong (not when they retry successfully).

        Args:
            answer: The wrong answer the user gave.
        """
        question = self.get_current_question()
        if not question:
            return
        self.wrong_attempts[self.current_index] = self.wrong_attempts.get(self.current_index, 0) + 1

        # Add to error bank (unless it came from error bank)
        if self.current_index not in self._error_bank_indices:
            save_to_error_bank(
                chapter=self.chapter,
                question_data=question,
                user_answer=answer,
            )
