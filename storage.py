"""
storage.py — File I/O layer for the Quiz Application
Handles reading questions from JSON and persisting player / score data.
"""

from __future__ import annotations
import json
import os
from typing import Dict, List, Optional

from models import Category, Player, Question, QuizResult


# ─── Paths ───────────────────────────────────────────────────────────────────

_BASE_DIR    = os.path.dirname(os.path.abspath(__file__))
QUESTIONS_FILE = os.path.join(_BASE_DIR, "questions.json")
SCORES_FILE    = os.path.join(_BASE_DIR, "scores.json")
PLAYERS_FILE   = os.path.join(_BASE_DIR, "players.json")


# ─── QuestionLoader ───────────────────────────────────────────────────────────

class QuestionLoader:
    """Reads question data from the JSON file and returns Category objects."""

    def __init__(self, path: str = QUESTIONS_FILE) -> None:
        self.path = path

    def load(self) -> Dict[str, Category]:
        """Return a dict mapping category name → Category."""
        if not os.path.exists(self.path):
            raise FileNotFoundError(f"Questions file not found: {self.path}")

        with open(self.path, "r", encoding="utf-8") as fh:
            raw: dict = json.load(fh)

        categories: Dict[str, Category] = {}
        for cat_name, questions_data in raw.items():
            category = Category(name=cat_name)
            for qd in questions_data:
                question = Question(
                    id=qd["id"],
                    question=qd["question"],
                    options=qd["options"],
                    answer=qd["answer"],
                    difficulty=qd["difficulty"],
                    points=qd["points"],
                )
                category.add_question(question)
            categories[cat_name] = category
        return categories


# ─── ScoreManager ─────────────────────────────────────────────────────────────

class ScoreManager:
    """Persists and retrieves QuizResult records."""

    def __init__(self, path: str = SCORES_FILE) -> None:
        self.path = path

    def _load_raw(self) -> List[dict]:
        if not os.path.exists(self.path):
            return []
        with open(self.path, "r", encoding="utf-8") as fh:
            return json.load(fh)

    def save_result(self, result: QuizResult) -> None:
        records = self._load_raw()
        records.append(result.to_dict())
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(records, fh, indent=2)

    def all_results(self) -> List[QuizResult]:
        return [QuizResult.from_dict(d) for d in self._load_raw()]

    def top_scores(self, n: int = 10) -> List[QuizResult]:
        results = self.all_results()
        return sorted(results, key=lambda r: r.score, reverse=True)[:n]

    def results_for_player(self, name: str) -> List[QuizResult]:
        return [r for r in self.all_results() if r.player_name == name]

    def results_for_category(self, category: str) -> List[QuizResult]:
        return [r for r in self.all_results() if r.category == category]


# ─── PlayerManager ────────────────────────────────────────────────────────────

class PlayerManager:
    """CRUD operations for Player records."""

    def __init__(self, path: str = PLAYERS_FILE) -> None:
        self.path = path

    def _load_raw(self) -> Dict[str, dict]:
        if not os.path.exists(self.path):
            return {}
        with open(self.path, "r", encoding="utf-8") as fh:
            return json.load(fh)

    def _save_raw(self, data: Dict[str, dict]) -> None:
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)

    def get_player(self, name: str) -> Optional[Player]:
        raw = self._load_raw()
        if name in raw:
            return Player.from_dict(raw[name])
        return None

    def save_player(self, player: Player) -> None:
        raw = self._load_raw()
        raw[player.name] = player.to_dict()
        self._save_raw(raw)

    def get_or_create(self, name: str) -> tuple[Player, bool]:
        """Return (player, created:bool)."""
        player = self.get_player(name)
        if player:
            return player, False
        player = Player(name=name)
        self.save_player(player)
        return player, True

    def all_players(self) -> List[Player]:
        return [Player.from_dict(d) for d in self._load_raw().values()]

    def leaderboard(self, n: int = 10) -> List[Player]:
        players = self.all_players()
        return sorted(players, key=lambda p: p.best_score, reverse=True)[:n]
