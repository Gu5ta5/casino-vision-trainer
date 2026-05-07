"""Card utility functions"""

from .constants import RANKS

def card_value(rank):
    """Get numeric value of a card rank"""
    if rank in ("J","Q","K"): return 10
    if rank == "A":           return 11
    return int(rank)

def hand_total(hand):
    """Calculate total value of a hand, handling aces"""
    total = sum(card_value(r) for r, _ in hand)
    aces  = sum(1 for r, _ in hand if r == "A")
    while total > 21 and aces:
        total -= 10; aces -= 1
    return total

def is_soft(hand):
    """Check if hand has a soft ace (can be 1 or 11)"""
    total = sum(card_value(r) for r, _ in hand)
    aces  = sum(1 for r, _ in hand if r == "A")
    return aces > 0 and total <= 21

def is_pair(hand):
    """Check if hand is a pair"""
    return len(hand) == 2 and card_value(hand[0][0]) == card_value(hand[1][0])
