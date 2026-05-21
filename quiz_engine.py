"""
quiz_engine.py — Core quiz session logic with timed questions
"""

from __future__ import annotations
import random
import threading
import time
from typing import List, Optional, Tuple

from models import Category, Player, Question, QuizResult


# ─── Timer ────────────────────────────────────────────────────────────────────

class QuestionTimer:
    """
    Non-blocking countdown timer.
    Uses a background thread; the main thread polls `is_expired`.
    """

    def __init__(self, seconds: int) -> None:
        self.seconds = seconds
        self._start_time: Optional[float] = None
        self._expired = False
        self._stopped = False
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        self._start_time = time.time()
        self._expired = False
        self._stopped = False
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self) -> None:
        time.sleep(self.seconds)
        if not self._stopped:
            self._expired = True

    def stop(self) -> None:
        self._stopped = True

    @property
    def is_expired(self) -> bool:
        return self._expired

    @property
    def elapsed(self) -> float:
        if self._start_time is None:
            return 0.0
        return time.time() - self._start_time

    @property
    def remaining(self) -> float:
        if self._start_time is None:
            return float(self.seconds)
        remaining = self.seconds - self.elapsed
        return max(0.0, remaining)


# ─── QuizConfig ───────────────────────────────────────────────────────────────

class QuizConfig:
    """Settings for a quiz session."""

    DIFFICULTY_FILTER = {"easy", "medium", "hard", "all"}
    DEFAULT_TIME_LIMITS = {"easy": 20, "medium": 30, "hard": 45, "all": 30}

    def __init__(
        self,
        category: str,
        difficulty: str = "all",
        num_questions: int = 5,
        time_limit: Optional[int] = None,
        shuffle: bool = True,
    ) -> None:
        if difficulty not in self.DIFFICULTY_FILTER:
            raise ValueError(f"difficulty must be one of {self.DIFFICULTY_FILTER}")
        self.category = category
        self.difficulty = difficulty
        self.num_questions = num_questions
        self.time_limit = time_limit or self.DEFAULT_TIME_LIMITS[difficulty]
        self.shuffle = shuffle


# ─── QuizSession ──────────────────────────────────────────────────────────────

class QuizSession:
    """Manages one complete quiz run for a player."""

    def __init__(
        self,
        player: Player,
        category: Category,
        config: QuizConfig,
    ) -> None:
        self.player = player
        self.category = category
        self.config = config

        self._questions: List[Question] = self._prepare_questions()
        self._current_index: int = 0
        self._score: int = 0
        self._correct: int = 0
        self._timed_out: int = 0
        self._start_time: float = 0.0
        self._end_time: float = 0.0
        self._answer_log: List[dict] = []   # for post-game review

    # ── setup ──────────────────────────────────────────────────────────────

    def _prepare_questions(self) -> List[Question]:
        pool = self.category.questions
        if self.config.difficulty != "all":
            pool = [q for q in pool if q.difficulty == self.config.difficulty]
        if not pool:
            raise ValueError(
                f"No questions found for difficulty='{self.config.difficulty}' "
                f"in category='{self.category.name}'"
            )
        if self.config.shuffle:
            pool = random.sample(pool, min(len(pool), self.config.num_questions))
        else:
            pool = pool[: self.config.num_questions]
        return pool

    # ── session control ────────────────────────────────────────────────────

    def start(self) -> None:
        self._start_time = time.time()

    def finish(self) -> QuizResult:
        self._end_time = time.time()
        result = QuizResult(
            player_name=self.player.name,
            category=self.category.name,
            difficulty=self.config.difficulty,
            score=self._score,
            total_possible=sum(q.points for q in self._questions),
            correct_answers=self._correct,
            total_questions=len(self._questions),
            time_taken=round(self._end_time - self._start_time, 2),
            timed_out_count=self._timed_out,
        )
        self.player.update_stats(result)
        return result

    # ── question flow ──────────────────────────────────────────────────────

    @property
    def current_question(self) -> Optional[Question]:
        if self._current_index < len(self._questions):
            return self._questions[self._current_index]
        return None

    @property
    def question_number(self) -> int:
        return self._current_index + 1

    @property
    def total_questions(self) -> int:
        return len(self._questions)

    @property
    def is_finished(self) -> bool:
        return self._current_index >= len(self._questions)

    @property
    def current_score(self) -> int:
        return self._score

    def submit_answer(
        self, choice: int, timed_out: bool = False
    ) -> Tuple[bool, int]:
        """
        Record an answer and advance.
        Returns (correct: bool, points_earned: int).
        """
        q = self.current_question
        if q is None:
            raise RuntimeError("No current question to answer.")

        if timed_out:
            correct = False
            points = 0
            self._timed_out += 1
        else:
            correct = q.is_correct(choice)
            points = q.points if correct else 0
            if correct:
                self._correct += 1
                self._score += points

        self._answer_log.append(
            {
                "question": q.question,
                "your_answer": q.options[choice] if not timed_out else "⏰ Timed out",
                "correct_answer": q.correct_answer_text(),
                "correct": correct,
                "points_earned": points,
                "question_points": q.points,
            }
        )
        self._current_index += 1
        return correct, points

    @property
    def answer_log(self) -> List[dict]:
        return list(self._answer_log)

    # ── bonus scoring ──────────────────────────────────────────────────────

    def perfect_bonus(self) -> int:
        """Extra points if the player answered every question correctly."""
        if self._correct == self.total_questions and self.total_questions > 0:
            return 50
        return 0
