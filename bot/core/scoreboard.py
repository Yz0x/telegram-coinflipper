from typing import List
from .models import UserProfile

async def top_wins(storage, limit: int = 10) -> List[UserProfile]:
    return await storage.top_by_wins(limit=limit)

async def top_current_streak(storage, limit: int = 10) -> List[UserProfile]:
    return await storage.top_by_current_streak(limit=limit)

async def top_best_streak(storage, limit: int = 10) -> List[UserProfile]:
    return await storage.top_by_best_streak(limit=limit)