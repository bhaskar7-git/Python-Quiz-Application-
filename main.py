#!/usr/bin/env python3
"""
main.py — Entry point for the Quiz Application
Run:  python main.py
"""

from __future__ import annotations
import sys
import time
import select
import threading
from typing import Optional

from models import Player, QuizResult
from quiz_engine import QuizConfig, QuizSession, QuestionTimer
from storage import PlayerManager, QuestionLoader, ScoreManager
from display import (
    C, banner, bold, c, clear, display_answer_feedback, display_history,
    display_leaderboard, display_player_stats, display_question,
    display_result, display_review, display_timeout_feedback,
    error, header, info, rule, section, success, warning, OPTION_LETTERS,
    display_timer_bar,
)


# ─── Input helpers ────────────────────────────────────────────────────────────

def prompt(msg: str, default: str = "") -> str:
    try:
        val = input(c(C.CYAN, f"  ▶  {msg}: ")).strip()
        return val if val else default
    except (EOFError, KeyboardInterrupt):
        return default


def prompt_int(msg: str, lo: int, hi: int, default: Optional[int] = None) -> int:
    while True:
        raw = prompt(f"{msg} [{lo}–{hi}]", "" if default is None else str(default))
        if raw.isdigit() and lo <= int(raw) <= hi:
            return int(raw)
        error(f"Please enter a number between {lo} and {hi}.")


def prompt_choice(options: list, msg: str = "Choose") -> int:
    for i, opt in enumerate(options, 1):
        print(f"  {c(C.YELLOW, str(i) + '.')}  {opt}")
    return prompt_int(msg, 1, len(options)) - 1


def timed_input(time_limit: int) -> tuple[Optional[str], bool]:
    """
    Read a single line from stdin with a timeout.
    Returns (input_text | None, timed_out: bool).
    Works on POSIX (select). On Windows falls back to a thread approach.
    """
    if sys.platform == "win32":
        return _timed_input_thread(time_limit)
    return _timed_input_select(time_limit)


def _timed_input_select(time_limit: int) -> tuple[Optional[str], bool]:
    """POSIX: use select() to timeout on stdin."""
    start = time.time()
    result_container: list = []
    timed_out = False

    while True:
        elapsed = time.time() - start
        remaining = time_limit - elapsed
        if remaining <= 0:
            timed_out = True
            break

        display_timer_bar(remaining, time_limit)
        ready, _, _ = select.select([sys.stdin], [], [], 0.25)
        if ready:
            line = sys.stdin.readline().strip()
            result_container.append(line)
            break

    if timed_out:
        return None, True
    return result_container[0] if result_container else None, False


def _timed_input_thread(time_limit: int) -> tuple[Optional[str], bool]:
    """Windows fallback: background thread for input + timer."""
    result_container: list = []
    done_event = threading.Event()

    def _read():
        try:
            result_container.append(input())
        except Exception:
            result_container.append("")
        done_event.set()

    t = threading.Thread(target=_read, daemon=True)
    t.start()

    start = time.time()
    while not done_event.is_set():
        elapsed = time.time() - start
        remaining = time_limit - elapsed
        if remaining <= 0:
            return None, True
        display_timer_bar(remaining, time_limit)
        time.sleep(0.25)

    return result_container[0] if result_container else None, False


# ─── Quiz flow ────────────────────────────────────────────────────────────────

def run_quiz(player: Player, loader: QuestionLoader, score_mgr: ScoreManager, player_mgr: PlayerManager) -> None:
    categories = loader.load()
    cat_names  = list(categories.keys())

    header("START A QUIZ", f"Welcome, {player.name}!")

    # ── pick category ────────────────────────────────────────────────────────
    section("Choose a Category")
    for i, name in enumerate(cat_names, 1):
        cat = categories[name]
        print(f"  {c(C.YELLOW, str(i) + '.')}  {name:<15}  {c(C.DIM, str(cat))}")
    print(f"  {c(C.YELLOW, str(len(cat_names)+1) + '.')}  {c(C.MAGENTA, 'Random category')}")
    print()
    cat_choice = prompt_int("Select category", 1, len(cat_names) + 1) - 1
    if cat_choice == len(cat_names):
        import random
        cat_choice = random.randint(0, len(cat_names) - 1)
    chosen_category = categories[cat_names[cat_choice]]

    # ── pick difficulty ──────────────────────────────────────────────────────
    section("Choose Difficulty")
    difficulties = ["easy", "medium", "hard", "all"]
    diff_labels  = [
        f"Easy   — simple questions, 10 pts each, 20s timer",
        f"Medium — moderate questions, 20 pts each, 30s timer",
        f"Hard   — tough questions, 30 pts each, 45s timer",
        f"All    — mixed, 30s timer",
    ]
    diff_idx   = prompt_choice(diff_labels, "Select difficulty")
    difficulty = difficulties[diff_idx]

    # ── pick number of questions ─────────────────────────────────────────────
    available = len([q for q in chosen_category.questions
                     if difficulty == "all" or q.difficulty == difficulty])
    max_q = min(available, 10)
    if max_q == 0:
        error(f"No questions for difficulty '{difficulty}' in '{chosen_category.name}'.")
        return

    section("Number of Questions")
    num_q = prompt_int(f"How many questions? (max {max_q})", 1, max_q, min(5, max_q))

    # ── build & run session ──────────────────────────────────────────────────
    config  = QuizConfig(category=chosen_category.name, difficulty=difficulty, num_questions=num_q)
    session = QuizSession(player, chosen_category, config)
    session.start()

    header(f"QUIZ: {chosen_category.name.upper()}", f"{difficulty.upper()} · {num_q} questions · {config.time_limit}s per question")
    info("Type the letter of your answer (A / B / C / D) and press Enter.")
    info("The timer starts as soon as the question appears.")
    print()
    prompt("Press Enter to begin...", "")

    while not session.is_finished:
        q      = session.current_question
        clear()
        display_question(q, session.question_number, session.total_questions,
                         session.current_score, config.time_limit)

        # ── timed answer collection ──────────────────────────────────────────
        sys.stdout.write(c(C.BOLD + C.WHITE, "\n  Your answer (A/B/C/D): "))
        sys.stdout.flush()

        raw, timed_out = timed_input(config.time_limit)
        print()   # newline after timer bar

        if timed_out or raw is None:
            session.submit_answer(0, timed_out=True)
            display_timeout_feedback(q.correct_answer_text())
            continue

        raw = raw.strip().upper()
        if raw not in OPTION_LETTERS[:len(q.options)]:
            warning("Invalid input — marking as timed out.")
            session.submit_answer(0, timed_out=True)
            display_timeout_feedback(q.correct_answer_text())
            continue

        choice = OPTION_LETTERS.index(raw)
        correct, points = session.submit_answer(choice)
        display_answer_feedback(correct, q.correct_answer_text(), points)

    # ── perfect bonus ────────────────────────────────────────────────────────
    bonus = session.perfect_bonus()
    if bonus:
        print()
        print(c(C.BOLD + C.MAGENTA, f"  🏆  PERFECT SCORE BONUS!  +{bonus} points!"))
        player.total_score += bonus
        time.sleep(1.5)

    # ── save & display ───────────────────────────────────────────────────────
    result = session.finish()
    if bonus:
        result.score += bonus

    score_mgr.save_result(result)
    player_mgr.save_player(player)

    display_result(result)

    # ── review ───────────────────────────────────────────────────────────────
    ans = prompt("Show answer review? (y/n)", "n").lower()
    if ans == "y":
        display_review(session.answer_log)
        prompt("Press Enter to continue...", "")


# ─── Main menu ────────────────────────────────────────────────────────────────

MENU_OPTIONS = [
    "▶  Play Quiz",
    "📊 My Stats",
    "📜 My Game History",
    "🏆 Leaderboard",
    "❓ How to Play",
    "🚪 Quit",
]


def how_to_play() -> None:
    header("HOW TO PLAY")
    lines = [
        "1. Enter your name to create or load your player profile.",
        "2. From the main menu choose 'Play Quiz'.",
        "3. Pick a category, difficulty level, and number of questions.",
        "4. Each question has a time limit — answer before the clock runs out!",
        "5. Type the letter of your answer (A, B, C, or D) and hit Enter.",
        "6. Points vary by difficulty: Easy=10, Medium=20, Hard=30.",
        "7. Answer every question correctly for a +50 Perfect Score Bonus!",
        "8. Your best score, accuracy and history are saved automatically.",
        "9. Compete for the top spot on the Leaderboard!",
    ]
    for line in lines:
        print(f"  {c(C.CYAN, line)}")
    print()
    rule()
    prompt("Press Enter to return...", "")


def main() -> None:
    loader     = QuestionLoader()
    score_mgr  = ScoreManager()
    player_mgr = PlayerManager()

    clear()
    banner()
    rule()

    # ── login / register ─────────────────────────────────────────────────────
    print()
    name = ""
    while not name:
        name = prompt("Enter your name to begin").strip()
        if not name:
            error("Name cannot be empty.")

    player, created = player_mgr.get_or_create(name)
    print()
    if created:
        success(f"New player profile created for '{name}'. Welcome!")
    else:
        success(f"Welcome back, {name}!  Best score: {player.best_score}  Games: {player.total_games}")
    time.sleep(1)

    # ── main loop ─────────────────────────────────────────────────────────────
    while True:
        header("MAIN MENU", f"Player: {player.name}  |  Best: {player.best_score}  |  Games: {player.total_games}")
        section("What would you like to do?")
        choice = prompt_choice(MENU_OPTIONS, "Select option")

        if choice == 0:   # Play
            run_quiz(player, loader, score_mgr, player_mgr)

        elif choice == 1:  # My Stats
            player_mgr.save_player(player)   # flush latest
            display_player_stats(player)
            prompt("Press Enter to continue...", "")

        elif choice == 2:  # History
            history = score_mgr.results_for_player(player.name)
            display_history(history, player.name)
            prompt("Press Enter to continue...", "")

        elif choice == 3:  # Leaderboard
            leaders = player_mgr.leaderboard(10)
            display_leaderboard(leaders)
            prompt("Press Enter to continue...", "")

        elif choice == 4:  # How to play
            how_to_play()

        elif choice == 5:  # Quit
            clear()
            print()
            print(c(C.BOLD + C.CYAN, "  Thanks for playing!  See you next time. 👋"))
            print()
            sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
        print(c(C.DIM, "\n  Interrupted. Goodbye!"))
        sys.exit(0)
