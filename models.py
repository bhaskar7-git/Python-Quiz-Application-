"""
models.py — Core data models for the Quiz Application
"""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


# ─── Question ────────────────────────────────────────────────────────────────

@dataclass
class Question:
    """Represents a single quiz question."""
    id: str
    question: str
    options: List[str]
    answer: int          # index into options
    difficulty: str      # "easy" | "medium" | "hard"
    points: int
    category: str = ""

    def is_correct(self, choice: int) -> bool:
        return choice == self.answer

    def correct_answer_text(self) -> str:
        return self.options[self.answer]

    def __str__(self) -> str:
        return f"[{self.difficulty.upper()}] {self.question}"


# ─── Category ────────────────────────────────────────────────────────────────

@dataclass
class Category:
    """Holds all questions for a specific topic."""
    name: str
    questions: List[Question] = field(default_factory=list)

    def add_question(self, q: Question) -> None:
        q.category = self.name
        self.questions.append(q)

    def count_by_difficulty(self, difficulty: str) -> int:
        return sum(1 for q in self.questions if q.difficulty == difficulty)

    def total_possible_points(self) -> int:
        return sum(q.points for q in self.questions)

    def __len__(self) -> int:
        return len(self.questions)

    def __str__(self) -> str:
        return (
            f"{self.name} — {len(self)} questions "
            f"(easy:{self.count_by_difficulty('easy')} "
            f"medium:{self.count_by_difficulty('medium')} "
            f"hard:{self.count_by_difficulty('hard')})"
        )


# ─── Player ───────────────────────────────────────────────────────────────────

@dataclass
class Player:
    """Represents a quiz participant."""
    name: str
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    total_games: int = 0
    total_score: int = 0
    best_score: int = 0
    total_correct: int = 0
    total_questions: int = 0

    # ── derived ──────────────────────────────────────────────────────────────
    @property
    def accuracy(self) -> float:
        if self.total_questions == 0:
            return 0.0
        return round(self.total_correct / self.total_questions * 100, 1)

    @property
    def average_score(self) -> float:
        if self.total_games == 0:
            return 0.0
        return round(self.total_score / self.total_games, 1)

    def update_stats(self, result: "QuizResult") -> None:
        self.total_games += 1
        self.total_score += result.score
        self.total_correct += result.correct_answers
        self.total_questions += result.total_questions
        if result.score > self.best_score:
            self.best_score = result.score

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "created_at": self.created_at,
            "total_games": self.total_games,
            "total_score": self.total_score,
            "best_score": self.best_score,
            "total_correct": self.total_correct,
            "total_questions": self.total_questions,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "Player":
        return cls(**d)


# ─── QuizResult ───────────────────────────────────────────────────────────────

@dataclass
class QuizResult:
    """Stores the outcome of a completed quiz session."""
    player_name: str
    category: str
    difficulty: str
    score: int
    total_possible: int
    correct_answers: int
    total_questions: int
    time_taken: float          # seconds
    timed_out_count: int
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    @property
    def accuracy(self) -> float:
        if self.total_questions == 0:
            return 0.0
        return round(self.correct_answers / self.total_questions * 100, 1)

    @property
    def percentage(self) -> float:
        if self.total_possible == 0:
            return 0.0
        return round(self.score / self.total_possible * 100, 1)

    @property
    def grade(self) -> str:
        p = self.percentage
        if p >= 90:
            return "A+"
        if p >= 80:
            return "A"
        if p >= 70:
            return "B"
        if p >= 60:
            return "C"
        if p >= 50:
            return "D"
        return "F"

    def to_dict(self) -> dict:
        return {
            "player_name": self.player_name,
            "category": self.category,
            "difficulty": self.difficulty,
            "score": self.score,
            "total_possible": self.total_possible,
            "correct_answers": self.correct_answers,
            "total_questions": self.total_questions,
            "time_taken": self.time_taken,
            "timed_out_count": self.timed_out_count,
            "timestamp": self.timestamp,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "QuizResult":
        return cls(**d)
