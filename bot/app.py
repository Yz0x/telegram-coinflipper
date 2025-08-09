import asyncio
import json
import os
from datetime import datetime

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes

from .core.storage import Storage
from .core.matchmaking import Matchmaker
from .core.game import coin_text
from .core.models import ensure_user_profile
from .commands import help_text, profile_text, leaderboard_text, streaks_text, stats_text
from .core.scoreboard import top_wins, top_current_streak, top_best_streak
from .utils.logger import setup_logging

APP_NAME = "CoinFlip Matchmaker Bot"

# Project root = parent of this 'bot' folder
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA_DIR = os.path.join(BASE_DIR, "data")
CONFIG_DIR = os.path.join(BASE_DIR, "config")
SETTINGS_PATH = os.path.abspath(os.path.join(CONFIG_DIR, "settings.json"))
SETTINGS_EXAMPLE_PATH = os.path.abspath(os.path.join(CONFIG_DIR, "settings.json.example"))

def ensure_dirs():
    os.makedirs(os.path.join(DATA_DIR, "users"), exist_ok=True)
    os.makedirs(os.path.join(DATA_DIR, "matches"), exist_ok=True)

def load_settings():
    if not os.path.exists(SETTINGS_PATH):
        if not os.path.exists(SETTINGS_EXAMPLE_PATH):
            os.makedirs(CONFIG_DIR, exist_ok=True)
            with open(SETTINGS_EXAMPLE_PATH, "w", encoding="utf-8") as f:
                json.dump({
                    "bot_token": "PUT_YOUR_TELEGRAM_BOT_TOKEN_HERE",
                    "owner_id": 123456789,
                    "match_timeout_seconds": 120,
                    "persist_interval_seconds": 5,
                    "log_level": "INFO"
                }, f, indent=2)
        raise FileNotFoundError(
            f"Missing settings.json. Copy {SETTINGS_EXAMPLE_PATH} to {SETTINGS_PATH} and set your token."
        )
    with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

# ── Commands ───────────────────────────────────────────────────────────────────

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    storage: Storage = context.bot_data["storage"]
    profile = ensure_user_profile(u)
    await storage.upsert_user(profile)
    await update.message.reply_text(
        "🎭 Welcome to CoinFlip Matchmaker!\n"
        "Use /matchme to queue up for a duel, or /flip to flip a coin.\n"
        "Type /help for all commands."
    )

async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(help_text(), parse_mode=ParseMode.MARKDOWN)

async def cmd_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    storage: Storage = context.bot_data["storage"]
    profile = await storage.get_user(u.id)
    if not profile:
        profile = ensure_user_profile(u)
        await storage.upsert_user(profile)
    await update.message.reply_text(profile_text(profile, u.full_name), parse_mode=ParseMode.MARKDOWN)

async def cmd_flip(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    storage: Storage = context.bot_data["storage"]
    profile = await storage.get_or_create_user(u)
    profile.flips += 1
    profile.last_seen = datetime.utcnow().isoformat()
    await storage.upsert_user(profile)
    await update.message.reply_text(f"🪙 {coin_text()}")

async def cmd_matchme(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    storage: Storage = context.bot_data["storage"]
    matchmaker: Matchmaker = context.bot_data["matchmaker"]
    profile = await storage.get_or_create_user(u)

    # Prevent spamming /matchme
    if matchmaker.is_queued(profile.user_id):
        await update.message.reply_text("ℹ️ You're already in the matchmaking queue.")
        return

    status = await matchmaker.enqueue(profile.user_id)
    if status == "already":
        await update.message.reply_text("ℹ️ You're already in the matchmaking queue.")
        return

    # Let them know they're queued
    await update.message.reply_text("⏳ Queued for a duel. I’ll notify you when matched.")

    # Try pairing AFTER this user joined. If no other user, nothing happens.
    pair = await matchmaker.try_pair()
    if not pair:
        return

    p1, p2 = pair
    match = await matchmaker.create_match(p1, p2)

    # Get profiles (may be None if user never /start'ed; handle names safely)
    u1 = await storage.get_user(p1)
    u2 = await storage.get_user(p2)
    name1 = (u1.username if u1 and u1.username else str(p1))
    name2 = (u2.username if u2 and u2.username else str(p2))

    # DM both users: matched
    await context.bot.send_message(p1, f"⚔️ Matched with {name2}. Resolving the duel...")
    await context.bot.send_message(p2, f"⚔️ Matched with {name1}. Resolving the duel...")

    # Resolve silently (no 'tossing' messages)
    await announce_and_resolve_match(context, match)


async def announce_and_resolve_match(context: ContextTypes.DEFAULT_TYPE, match):
    storage: Storage = context.bot_data["storage"]
    matchmaker: Matchmaker = context.bot_data["matchmaker"]

    res = await matchmaker.resolve_match(match)

    winner = await storage.get_user(res.winner_id)
    loser = await storage.get_user(res.loser_id)

    # Update stats
    winner.wins += 1
    winner.streak += 1
    if winner.streak > winner.best_streak:
        winner.best_streak = winner.streak
    loser.losses += 1
    loser.streak = 0
    await storage.upsert_user(winner)
    await storage.upsert_user(loser)

    # DM both users with the result (no tossing / random debug)
    w_name = winner.username or str(winner.user_id)
    l_name = loser.username or str(loser.user_id)
    msg = f"🏁 Result: *{w_name}* beat *{l_name}*."
    await context.bot.send_message(winner.user_id, msg, parse_mode=ParseMode.MARKDOWN)
    await context.bot.send_message(loser.user_id, msg, parse_mode=ParseMode.MARKDOWN)



async def cmd_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    matchmaker: Matchmaker = context.bot_data["matchmaker"]
    removed = await matchmaker.dequeue(u.id)
    await update.message.reply_text("✅ Left the queue." if removed else "ℹ️ You weren’t in the queue.")


async def cmd_leaderboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    storage: Storage = context.bot_data["storage"]
    top = await top_wins(storage, limit=10)
    await update.message.reply_text(leaderboard_text(top), parse_mode=ParseMode.MARKDOWN)

async def cmd_streaks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    storage: Storage = context.bot_data["storage"]
    cur = await top_current_streak(storage, limit=10)
    best = await top_best_streak(storage, limit=10)
    await update.message.reply_text(streaks_text(cur, best), parse_mode=ParseMode.MARKDOWN)

async def cmd_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    storage: Storage = context.bot_data["storage"]
    totals = await storage.global_totals()
    await update.message.reply_text(stats_text(totals), parse_mode=ParseMode.MARKDOWN)

async def cmd_ping(update: Update, context: ContextTypes.DEFAULT_TYPE):
    before = datetime.utcnow()
    m = await update.message.reply_text("pong")
    after = datetime.utcnow()
    delta = (after - before).total_seconds() * 1000
    await m.edit_text(f"🏓 {delta:.0f} ms")

# ── App builder (sync so run_polling works cleanly) ────────────────────────────

def build_application(settings):
    token = settings["bot_token"]
    setup_logging(settings.get("log_level", "INFO"))

    app = ApplicationBuilder().token(token).build()

    storage = Storage()
    matchmaker = Matchmaker(storage=storage, timeout_seconds=settings.get("match_timeout_seconds", 120))

    ensure_dirs()

    app.bot_data["storage"] = storage
    app.bot_data["matchmaker"] = matchmaker

    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("profile", cmd_profile))
    app.add_handler(CommandHandler("flip", cmd_flip))
    app.add_handler(CommandHandler("matchme", cmd_matchme))
    app.add_handler(CommandHandler("cancel", cmd_cancel))
    app.add_handler(CommandHandler("leaderboard", cmd_leaderboard))
    app.add_handler(CommandHandler("streaks", cmd_streaks))
    app.add_handler(CommandHandler("stats", cmd_stats))
    app.add_handler(CommandHandler("ping", cmd_ping))

    return app
