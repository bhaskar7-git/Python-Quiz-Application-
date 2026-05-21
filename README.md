# 🧠 Python Quiz Application

An interactive CLI quiz game with **score tracking**, **multiple categories**, **timed questions**, and full **OOP + file I/O** architecture.

---

## Features

| Feature | Detail |
|---|---|
| 🗂 **5 Categories** | Science, History, Technology, Geography, Mathematics |
| 🎯 **3 Difficulty Levels** | Easy (10 pts / 20s), Medium (20 pts / 30s), Hard (30 pts / 45s) |
| ⏱ **Timed Questions** | Per-question countdown with a live progress bar |
| 🏆 **Score Tracking** | Persistent player profiles & high scores |
| 📜 **Game History** | Last 10 games per player with grade & accuracy |
| 📊 **Leaderboard** | Top 10 players ranked by best score |
| 🎁 **Perfect Bonus** | +50 points for a perfect run |
| 💾 **File I/O** | JSON persistence for questions, players, and results |

---

## Project Structure

```
quiz_app/
├── main.py          # CLI entry point & menu system
├── models.py        # Data models: Question, Category, Player, QuizResult
├── quiz_engine.py   # Session logic, timer, scoring
├── storage.py       # File I/O: QuestionLoader, PlayerManager, ScoreManager
├── display.py       # Terminal UI helpers (ANSI colours, tables, banners)
├── questions.json   # Question bank (40 questions across 5 categories)
├── players.json     # Auto-created: player profiles
└── scores.json      # Auto-created: game results
```

---

## Requirements

- **Python 3.9+**  (uses `from __future__ import annotations`)
- **No third-party packages** — stdlib only

---

## Usage

```bash
cd quiz_app
python main.py
```

### Controls

| Input | Action |
|---|---|
| `A` / `B` / `C` / `D` | Select an answer |
| `Enter` | Confirm / navigate menus |
| `Ctrl+C` | Exit at any time |

---

## OOP Design

```
QuestionLoader  ──reads──▶  Category  ──contains──▶  Question
                                │
                                ▼
PlayerManager  ◀──creates──  Player
ScoreManager   ◀──records──  QuizResult
                                ▲
QuizSession  ──produces──────────┘
  │
  └── QuizConfig   (settings)
  └── QuestionTimer  (countdown)
```

---

## Scoring

| Difficulty | Points per question | Time limit |
|---|---|---|
| Easy | 10 | 20 s |
| Medium | 20 | 30 s |
| Hard | 30 | 45 s |

- ⏰ **Time out** → 0 points, question skipped  
- 🏆 **Perfect run** → +50 bonus points  
- Grades: A+ (≥90%), A (≥80%), B (≥70%), C (≥60%), D (≥50%), F (<50%)
