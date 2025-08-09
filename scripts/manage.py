#!/usr/bin/env python3
import os, json, sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DATA = BASE / "data"
USERS = DATA / "users"
MATCHES = DATA / "matches"
CONFIG = BASE / "config"

def ensure():
    USERS.mkdir(parents=True, exist_ok=True)
    MATCHES.mkdir(parents=True, exist_ok=True)
    (CONFIG).mkdir(parents=True, exist_ok=True)
    print("Ensured directories.")

def main():
    if len(sys.argv) < 2:
        print("Usage: manage.py ensure")
        return
    cmd = sys.argv[1]
    if cmd == "ensure":
        ensure()
    else:
        print(f"Unknown command: {cmd}")

if __name__ == "__main__":
    main()