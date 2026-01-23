from __future__ import annotations
from itertools import combinations
from typing import Dict, List, Tuple
from .cards import Card, JOKER

RANK_TO_INT = {str(i): i for i in range(2, 11)}
RANK_TO_INT.update({"J": 11, "Q": 12, "K": 13, "A": 14})

def _is_straight(values: List[int]) -> Tuple[bool, int]:
    # values should be unique sorted desc
    for i in range(len(values) - 4):
        w = values[i:i+5]
        if w[0] - w[4] == 4 and len(set(w)) == 5:
            return True, w[0]
    # wheel A-2-3-4-5
    if {14, 5, 4, 3, 2}.issubset(set(values)):
        return True, 5
    return False, 0

def hand_score_5(cards: List[Card]) -> Tuple[int, List[int]]:
    suits = [c.suit for c in cards]
    ranks = [RANK_TO_INT[c.rank] for c in cards]
    ranks_sorted = sorted(ranks, reverse=True)

    cnt: Dict[int, int] = {}
    for r in ranks:
        cnt[r] = cnt.get(r, 0) + 1
    items = sorted(cnt.items(), key=lambda x: (x[1], x[0]), reverse=True)

    is_flush = len(set(suits)) == 1
    uniq = sorted(set(ranks), reverse=True)
    is_str, straight_high = _is_straight(uniq)

    if is_flush and is_str: return (8, [straight_high])
    if items[0][1] == 4:
        four = items[0][0]
        kicker = max([r for r in ranks if r != four])
        return (7, [four, kicker])
    if items[0][1] == 3 and len(items) > 1 and items[1][1] >= 2:
        return (6, [items[0][0], items[1][0]])
    if is_flush: return (5, ranks_sorted)
    if is_str: return (4, [straight_high])
    if items[0][1] == 3:
        trips = items[0][0]
        kickers = sorted([r for r in ranks if r != trips], reverse=True)
        return (3, [trips] + kickers)
    if items[0][1] == 2 and len(items) > 1 and items[1][1] == 2:
        high_pair = max(items[0][0], items[1][0])
        low_pair = min(items[0][0], items[1][0])
        kicker = max([r for r in ranks if r not in (high_pair, low_pair)])
        return (2, [high_pair, low_pair, kicker])
    if items[0][1] == 2:
        pair = items[0][0]
        kickers = sorted([r for r in ranks if r != pair], reverse=True)
        return (1, [pair] + kickers)
    return (0, ranks_sorted)

def best_hand_score(cards7: List[Card]) -> Tuple[int, List[int]]:
    cards7 = [c for c in cards7 if c.rank != JOKER]
    best = None
    for comb in combinations(cards7, 5):
        sc = hand_score_5(list(comb))
        if best is None or sc > best:
            best = sc
    assert best is not None
    return best
