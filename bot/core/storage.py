import asyncio
import json
import os
from dataclasses import asdict
from typing import List, Optional

from .models import UserProfile, Match
from ..utils.ids import new_match_id

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DATA_DIR = os.path.join(BASE_DIR, "data")
USERS_DIR = os.path.join(DATA_DIR, "users")
MATCHES_DIR = os.path.join(DATA_DIR, "matches")
LEADERBOARD_PATH = os.path.join(DATA_DIR, "leaderboard.json")

def _atomic_write(path: str, data: dict):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)

class Storage:
    def __init__(self):
        os.makedirs(USERS_DIR, exist_ok=True)
        os.makedirs(MATCHES_DIR, exist_ok=True)
        self._locks = {}
        self._global_lock = asyncio.Lock()

    def _lock_for(self, key: str) -> asyncio.Lock:
        if key not in self._locks:
            self._locks[key] = asyncio.Lock()
        return self._locks[key]

    async def get_user(self, user_id: int) -> Optional[UserProfile]:
        path = os.path.join(USERS_DIR, f"{user_id}.json")
        if not os.path.exists(path):
            return None
        async with self._lock_for(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return UserProfile(**data)

    async def get_or_create_user(self, u) -> UserProfile:
        profile = await self.get_user(u.id)
        if profile:
            return profile
        from .models import ensure_user_profile
        profile = ensure_user_profile(u)
        await self.upsert_user(profile)
        return profile

    async def upsert_user(self, profile: UserProfile):
        path = os.path.join(USERS_DIR, f"{profile.user_id}.json")
        async with self._lock_for(path):
            _atomic_write(path, asdict(profile))

    async def record_match(self, m: Match):
        path = os.path.join(MATCHES_DIR, f"{m.match_id}.json")
        async with self._lock_for(path):
            _atomic_write(path, asdict(m))

    async def top_by_wins(self, limit: int = 10) -> List[UserProfile]:
        users = []
        for fn in os.listdir(USERS_DIR):
            if not fn.endswith(".json"):
                continue
            with open(os.path.join(USERS_DIR, fn), "r", encoding="utf-8") as f:
                users.append(UserProfile(**json.load(f)))
        users.sort(key=lambda u: (u.wins, -u.losses), reverse=True)
        return users[:limit]

    async def top_by_current_streak(self, limit: int = 10) -> List[UserProfile]:
        users = []
        for fn in os.listdir(USERS_DIR):
            if not fn.endswith(".json"):
                continue
            with open(os.path.join(USERS_DIR, fn), "r", encoding="utf-8") as f:
                users.append(UserProfile(**json.load(f)))
        users.sort(key=lambda u: u.streak, reverse=True)
        return users[:limit]

    async def top_by_best_streak(self, limit: int = 10) -> List[UserProfile]:
        users = []
        for fn in os.listdir(USERS_DIR):
            if not fn.endswith(".json"):
                continue
            with open(os.path.join(USERS_DIR, fn), "r", encoding="utf-8") as f:
                users.append(UserProfile(**json.load(f)))
        users.sort(key=lambda u: u.best_streak, reverse=True)
        return users[:limit]

    async def global_totals(self):
        total_users = 0
        total_matches = 0
        wins = 0
        losses = 0
        flips = 0
        for fn in os.listdir(USERS_DIR):
            if fn.endswith(".json"):
                total_users += 1
                with open(os.path.join(USERS_DIR, fn), "r", encoding="utf-8") as f:
                    u = UserProfile(**json.load(f))
                wins += u.wins
                losses += u.losses
                flips += u.flips
        for fn in os.listdir(MATCHES_DIR):
            if fn.endswith(".json"):
                total_matches += 1
        return {"users": total_users, "matches": total_matches, "wins": wins, "losses": losses, "flips": flips}