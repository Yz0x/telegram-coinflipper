from typing import List
from .core.models import UserProfile

def help_text() -> str:
    return (
        "🤖 *Commands*\n"
        "/start — create profile & intro\n"
        "/help — this help\n"
        "/profile — your stats\n"
        "/flip — solo coin flip (fun only)\n"
        "/matchme — join the match queue\n"
        "/cancel — leave the queue\n"
        "/leaderboard — top winners\n"
        "/streaks — top streaks\n"
        "/stats — global stats\n"
        "/ping — latency check\n"
    )

def profile_text(profile: UserProfile, display_name: str) -> str:
    return (
        f"👤 *{profile.username or display_name}*\n"
        f"ID: `{profile.user_id}`\n"
        f"Wins: {profile.wins} | Losses: {profile.losses}\n"
        f"Current Streak: {profile.streak} | Best Streak: {profile.best_streak}\n"
        f"Total Flips: {profile.flips}\n"
        f"First Seen: {profile.first_seen}\n"
        f"Last Seen: {profile.last_seen}\n"
    )

def leaderboard_text(users: List[UserProfile]) -> str:
    lines = ["🏆 *Top Winners*"]
    for i, p in enumerate(users, start=1):
        name = p.username or str(p.user_id)
        lines.append(f"{i}. {name} — {p.wins} W / {p.losses} L (best streak {p.best_streak})")
    return "\n".join(lines)

def streaks_text(current: List[UserProfile], best: List[UserProfile]) -> str:
    cur_lines = [f"{i}. {(p.username or p.user_id)} — {p.streak}" for i, p in enumerate(current, 1)]
    best_lines = [f"{i}. {(p.username or p.user_id)} — {p.best_streak}" for i, p in enumerate(best, 1)]
    return "\n".join(["🔥 *Current Streaks*"] + cur_lines + ["", "💎 *Best Streaks*"] + best_lines)

def stats_text(totals: dict) -> str:
    return (
        f"📊 *Global Stats*\n"
        f"Users: {totals['users']}\n"
        f"Matches: {totals['matches']}\n"
        f"Total Wins: {totals['wins']}\n"
        f"Total Losses: {totals['losses']}\n"
        f"Total Flips: {totals['flips']}"
    )