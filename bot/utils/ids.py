import os
import secrets

def new_match_id() -> str:
    return secrets.token_hex(8)