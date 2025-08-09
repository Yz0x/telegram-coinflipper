# Telegram CoinFlip Matchmaker Bot

A fun Telegram bot that:
- Matches random users for a **coin toss duel** (best‑of‑1).
- Tracks **wins, losses**, **current streak**, **best streak**, and total **flips**.
- Provides **leaderboards** and **profiles**.
- Stores data in simple **JSON** files (per‑user file in `data/users/`).
- Auto‑creates all folders on first run.
- Clean, modular project layout that's **GitHub‑ready**.

> Built with `python-telegram-bot` (async, v20+ API).

## Features
- `/start` – welcome, create your profile
- `/help` – commands & help
- `/profile` – your stats
- `/flip` – solo coin flip (fun; increments flips only)
- `/matchme` – join matchmaking queue
- `/cancel` – leave queue
- `/leaderboard` – top winners
- `/streaks` – top current/best streaks
- `/stats` – global stats
- `/ping` – latency check

### Matchmaking logic
- Join with `/matchme`. When two users are queued, bot creates a **match**.
- Bot **flips** and picks the winner. Winner gets +1 win (streak +1), loser gets +1 loss (streak resets).
- Results are persisted to JSON immediately (atomic writes).

## Setup

1. **Python 3.10+** recommended.
2. Install deps:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy settings and put your token:
   ```bash
   cp config/settings.json.example config/settings.json
   # edit config/settings.json
   ```
4. Run:
   ```bash
   python -m bot
   ```

## Environment
- Single-process bot assumed. JSON storage uses atomic writes; fine for small hobby bots.
- If you plan to scale, migrate to SQLite/Postgres and add locks/transactions.

## Project Structure
```
bot/
  __init__.py
  __main__.py
  app.py
  commands.py
  core/
    __init__.py
    storage.py
    models.py
    matchmaking.py
    game.py
    scoreboard.py
  utils/
    __init__.py
    logger.py
    ids.py
config/
  settings.json.example
data/
  users/
  matches/
scripts/
  manage.py
requirements.txt
README.md
```

## Testing locally
- Use @BotFather to create a bot and token.
- Invite the bot to a group or DM it to try `/matchme` with a friend (or two accounts).
- For quick health check: `/ping` should respond with latency.

---

MIT License. Have fun!