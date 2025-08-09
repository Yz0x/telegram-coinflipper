import asyncio
from datetime import datetime
import random
from typing import Optional, Tuple, List

from .models import Match
from ..utils.ids import new_match_id
from .game import coin

class Matchmaker:
    """
    Simple in-memory FIFO queue with distinct user IDs.
    - enqueue(user_id) -> "already" | "queued"
    - try_pair() -> (p1, p2) | None
    """
    def __init__(self, storage, timeout_seconds: int = 120):
        self.storage = storage
        self.timeout_seconds = timeout_seconds
        self._lock = asyncio.Lock()
        self._queue: List[int] = []     # FIFO
        self._queued: set[int] = set()  # Fast membership

    def is_queued(self, user_id: int) -> bool:
        return user_id in self._queued

    async def enqueue(self, user_id: int) -> str:
        async with self._lock:
            if user_id in self._queued:
                return "already"
            self._queue.append(user_id)
            self._queued.add(user_id)
            return "queued"

    async def dequeue(self, user_id: int) -> bool:
        async with self._lock:
            if user_id not in self._queued:
                return False
            # rebuild without user_id
            self._queue = [u for u in self._queue if u != user_id]
            self._queued.remove(user_id)
            return True

    async def try_pair(self) -> Optional[Tuple[int, int]]:
        """
        Only pairs when there are at least **two different** users.
        """
        async with self._lock:
            if len(self._queue) < 2:
                return None
            p1 = self._queue.pop(0)
            self._queued.remove(p1)
            p2 = self._queue.pop(0)
            self._queued.remove(p2)
            # Safety: ensure not pairing same ID (shouldn’t happen now)
            if p1 == p2:
                # put one back if something weird happened
                self._queue.insert(0, p2)
                self._queued.add(p2)
                self._queue.insert(0, p1)
                self._queued.add(p1)
                return None
            return (p1, p2)

    async def create_match(self, p1: int, p2: int) -> Match:
        m = Match(
            match_id=new_match_id(),
            player1_id=p1,
            player2_id=p2,
            created_at=datetime.utcnow().isoformat(),
            status="pending",
        )
        await self.storage.record_match(m)
        return m

    async def resolve_match(self, m: Match) -> Match:
        # Flip a coin to decide winner (silent; no public messages here)
        toss = coin()
        m.coin = toss
        if random.random() < 0.5:
            m.winner_id = m.player1_id
            m.loser_id = m.player2_id
        else:
            m.winner_id = m.player2_id
            m.loser_id = m.player1_id
        m.status = "resolved"
        await self.storage.record_match(m)
        return m
