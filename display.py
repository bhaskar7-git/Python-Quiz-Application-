"""
display.py — Terminal UI helpers (pure stdlib, no third-party deps)
"""

from __future__ import annotations
import os
import sys
import time
from typing import List, Optional

from models import Player, QuizResult


# ─── ANSI colour codes ────────────────────────────────────────────────────────

class C:
    RESET   = "\033[0m"
    BOLD    = "\033[1m"
    DIM     = "\033[2m"
    # foreground
    RED     = "\033[91m"
    GREEN   = "\033[92m"
    YELLOW  = "\033[93m"
    BLUE    = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN    = "\033[96m"
    WHITE   = "\033[97m"
    # background
    BG_BLUE    = "\033[44m"
    BG_GREEN   = "\033[42m"
    BG_RED     = "\033[41m"
    BG_YELLOW  = "\033[43m"
    BG_MAGENTA = "\033[45m"


def _supports_color() -> bool:
    return hasattr(sys.stdout, "isatty") and sys.stdout.isatty()


def c(color: str, text: str) -> str:
    if _supports_color():
        return f"{color}{text}{C.RESET}"
    return text


def bold(text: str) -> str:
    return c(C.BOLD, text)


def clear() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def width() -> int:
    try:
        return os.get_terminal_size().columns
    except Exception:
        return 80


def rule(char: str = "─", color: str = C.CYAN) -> None:
    print(c(color, char * width()))


def header(title: str, subtitle: str = "") -> None:
    clear()
    rule("═", C.BLUE)
    padding = (width() - len(title)) // 2
    print(c(C.BOLD + C.CYAN, " " * padding + title))
    if subtitle:
        sub_padding = (width() - len(subtitle)) // 2
        print(c(C.DIM + C.WHITE, " " * sub_padding + subtitle))
    rule("═", C.BLUE)
    print()


def section(title: str) -> None:
    print()
    print(c(C.BOLD + C.YELLOW, f"  ▶  {title}"))
    rule("─", C.DIM + C.WHITE)


def success(msg: str) -> None:
    print(c(C.GREEN, f"  ✓  {msg}"))


def error(msg: str) -> None:
    print(c(C.RED, f"  ✗  {msg}"))


def info(msg: str) -> None:
    print(c(C.CYAN, f"  ℹ  {msg}"))


def warning(msg: str) -> None:
    print(c(C.YELLOW, f"  ⚠  {msg}"))


# ─── Question display ─────────────────────────────────────────────────────────

OPTION_LETTERS = ["A", "B", "C", "D"]
DIFF_COLORS    = {"easy": C.GREEN, "medium": C.YELLOW, "hard": C.RED}


def display_question(
    question,          # models.Question
    q_num: int,
    total: int,
    score: int,
    time_limit: int,
) -> None:
    """Render the question header + options."""
    diff_color = DIFF_COLORS.get(question.difficulty, C.WHITE)

    print()
    # ── progress bar ────────────────────────────────────────────────────────
    filled = int((q_num - 1) / total * 30)
    bar = "█" * filled + "░" * (30 - filled)
    print(f"  {c(C.CYAN, bar)}  {c(C.WHITE, f'{q_num}/{total}')}")

    # ── meta row ────────────────────────────────────────────────────────────
    diff_badge = c(diff_color, f"[{question.difficulty.upper()}]")
    pts_badge  = c(C.MAGENTA, f"[{question.points} pts]")
    time_badge = c(C.YELLOW, f"[⏱ {time_limit}s]")
    score_badge = c(C.CYAN, f"[Score: {score}]")
    print(f"  {diff_badge}  {pts_badge}  {time_badge}  {score_badge}")

    # ── question text ────────────────────────────────────────────────────────
    print()
    print(c(C.BOLD + C.WHITE, f"  Q{q_num}. {question.question}"))
    print()

    # ── options ──────────────────────────────────────────────────────────────
    for i, opt in enumerate(question.options):
        letter = OPTION_LETTERS[i]
        print(f"    {c(C.BOLD + C.YELLOW, letter + '.')}  {opt}")
    print()
    rule("─", C.DIM)


def display_timer_bar(remaining: float, total: int) -> None:
    """Print an overwriting countdown bar."""
    pct    = remaining / total
    filled = int(pct * 20)
    bar    = "█" * filled + "░" * (20 - filled)

    if pct > 0.5:
        color = C.GREEN
    elif pct > 0.25:
        color = C.YELLOW
    else:
        color = C.RED

    sys.stdout.write(f"\r  {c(color, f'⏱  {bar}  {remaining:.0f}s remaining')}   ")
    sys.stdout.flush()


def display_answer_feedback(correct: bool, correct_text: str, points: int) -> None:
    print()
    if correct:
        print(c(C.BOLD + C.GREEN, f"  ✓  Correct!  +{points} points"))
    else:
        print(c(C.BOLD + C.RED, f"  ✗  Wrong!  Correct answer: {correct_text}"))
    time.sleep(1.2)


def display_timeout_feedback(correct_text: str) -> None:
    print()
    print(c(C.BOLD + C.RED, "  ⏰  Time's up!  No points awarded."))
    print(c(C.DIM, f"     Correct answer: {correct_text}"))
    time.sleep(1.5)


# ─── Result & Leaderboard ─────────────────────────────────────────────────────

_GRADE_COLORS = {
    "A+": C.GREEN, "A": C.GREEN, "B": C.CYAN,
    "C": C.YELLOW, "D": C.YELLOW, "F": C.RED,
}


def display_result(result: QuizResult) -> None:
    header("QUIZ COMPLETE!", f"Results for {result.player_name}")

    grade_color = _GRADE_COLORS.get(result.grade, C.WHITE)
    grade_str   = c(C.BOLD + grade_color, result.grade)

    rows = [
        ("Category",         result.category),
        ("Difficulty",       result.difficulty.upper()),
        ("Score",            f"{result.score} / {result.total_possible}"),
        ("Percentage",       f"{result.percentage}%"),
        ("Grade",            grade_str),
        ("Accuracy",         f"{result.accuracy}%  ({result.correct_answers}/{result.total_questions} correct)"),
        ("Time Taken",       f"{result.time_taken:.1f}s"),
        ("Timed Out",        str(result.timed_out_count)),
    ]

    print()
    for label, value in rows:
        label_str = c(C.CYAN, f"  {label:<15}")
        print(f"{label_str} {value}")
    print()
    rule()


def display_review(log: List[dict]) -> None:
    section("Review Your Answers")
    for i, entry in enumerate(log, 1):
        icon = c(C.GREEN, "✓") if entry["correct"] else c(C.RED, "✗")
        pts  = c(C.MAGENTA, f"+{entry['points_earned']}/{entry['question_points']}")
        q_text = entry["question"]
        print(f"\n  {icon}  {c(C.BOLD, f'Q{i}. {q_text}')}")
        print(f"     Your answer: {entry['your_answer']}")
        if not entry["correct"]:
            print(c(C.GREEN, f"     Correct answer: {entry['correct_answer']}"))
        print(f"     Points: {pts}")
    print()
    rule()


def display_player_stats(player: Player) -> None:
    header("PLAYER STATS", player.name)
    rows = [
        ("Games Played",  str(player.total_games)),
        ("Best Score",    str(player.best_score)),
        ("Avg Score",     str(player.average_score)),
        ("Total Score",   str(player.total_score)),
        ("Accuracy",      f"{player.accuracy}%"),
        ("Questions",     f"{player.total_correct}/{player.total_questions} correct"),
    ]
    for label, value in rows:
        print(f"  {c(C.CYAN, f'{label:<15}')} {value}")
    print()
    rule()


def display_leaderboard(players: List[Player], title: str = "GLOBAL LEADERBOARD") -> None:
    header(title)
    if not players:
        info("No player data yet. Be the first!")
        return

    # header row
    print(f"  {'#':<4} {c(C.BOLD, 'Player'):<20} {'Best':>8} {'Avg':>8} {'Accuracy':>10} {'Games':>6}")
    rule("─")
    medals = ["🥇", "🥈", "🥉"]
    for i, p in enumerate(players):
        rank   = medals[i] if i < 3 else f"{i+1:>2}."
        name   = c(C.BOLD + C.WHITE, f"{p.name:<18}")
        best   = c(C.YELLOW, f"{p.best_score:>8}")
        avg    = f"{p.average_score:>8.1f}"
        acc    = c(C.CYAN, f"{p.accuracy:>9.1f}%")
        games  = f"{p.total_games:>6}"
        print(f"  {rank:<4} {name} {best} {avg} {acc} {games}")
    print()
    rule()


def display_history(results: List[QuizResult], player_name: str) -> None:
    header("GAME HISTORY", player_name)
    if not results:
        info("No games played yet.")
        return

    recent = sorted(results, key=lambda r: r.timestamp, reverse=True)[:10]
    for r in recent:
        grade_color = _GRADE_COLORS.get(r.grade, C.WHITE)
        date  = r.timestamp[:10]
        cat   = c(C.CYAN, f"{r.category:<15}")
        score = c(C.YELLOW, f"{r.score:>5}/{r.total_possible:<5}")
        grade = c(C.BOLD + grade_color, f"{r.grade:<3}")
        diff  = c(DIFF_COLORS.get(r.difficulty, C.WHITE), f"{r.difficulty:<8}")
        print(f"  {date}  {cat}  {diff}  {score}  Grade: {grade}  {r.time_taken:.0f}s")
    print()
    rule()


def banner() -> None:
    art = r"""
   ██████╗ ██╗   ██╗██╗███████╗███████╗
  ██╔═══██╗██║   ██║██║╚══███╔╝╚══███╔╝
  ██║   ██║██║   ██║██║  ███╔╝   ███╔╝
  ██║▄▄ ██║██║   ██║██║ ███╔╝   ███╔╝
  ╚██████╔╝╚██████╔╝██║███████╗███████╗
   ╚══▀▀═╝  ╚═════╝ ╚═╝╚══════╝╚══════╝
    """
    if _supports_color():
        print(c(C.BOLD + C.CYAN, art))
    else:
        print(art)
    print(c(C.DIM, "  Interactive Knowledge Challenge  ·  v1.0"))
    print()
