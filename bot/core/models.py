from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

@dataclass
class UserProfile:
    user_id: int
    username: Optional[str]
    first_seen: str
    last_seen: str
    wins: int = 0
    losses: int = 0
    streak: int = 0
    best_streak: int = 0
    flips: int = 0

def ensure_user_profile(u) -> 'UserProfile':
    now = datetime.utcnow().isoformat()
    return UserProfile(
        user_id=u.id,
        username=u.username,
        first_seen=now,
        last_seen=now,
    )

@dataclass
class Match:
    match_id: str
    player1_id: int
    player2_id: int
    created_at: str
    status: str = "pending"  # pending|resolved|expired
    coin: str = ""
    winner_id: int = 0
    loser_id: int = 0