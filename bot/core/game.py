import random

def coin():
    return "Heads" if random.random() < 0.5 else "Tails"

def coin_text():
    return f"{coin()}"