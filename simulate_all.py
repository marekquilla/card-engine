#!/usr/bin/env python3
"""
Random simulation / smoke-test runner for all games in configs/games.json.
Focus: no crashes, invariants, and basic coverage of meld logic in Žolíky (Rummy).
"""
from __future__ import annotations

import argparse
import json
import os
import random
from typing import Any, Dict, List, Optional, Tuple

from engine.game import Game, Player, BotPlayer
from engine.cards import parse_card, JOKER
from engine.zoliky import solve_meld, can_add_to_meld

def load_all_configs() -> Dict[str, Any]:
    path = os.path.join("configs", "games.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def assert_invariants(state: Dict[str, Any]) -> None:
    assert "players" in state and isinstance(state["players"], list)
    assert 0 <= state.get("current_player", 0) < len(state["players"])
    assert state.get("deck_count", 0) >= 0

    if state["game"] == "Prší":
        assert isinstance(state.get("pile", []), list) and len(state.get("pile", [])) >= 1

    if state["game"] == "Poker":
        assert len(state.get("community", [])) <= 5

    if state["game"] == "Žolíky":
        assert state.get("phase") in ("draw", "play")
        assert isinstance(state.get("melds", []), list)

def try_find_meld(hand: List[str], allow_joker: bool) -> Optional[List[str]]:
    # quick heuristic: look at random combinations of 3-5 cards
    cards = hand[:]
    random.shuffle(cards)
    max_n = min(5, len(cards))
    for n in range(3, max_n+1):
        for _ in range(60):
            pick = random.sample(cards, n)
            if not allow_joker and any(c == JOKER for c in pick):
                continue
            solved = solve_meld([parse_card(x) for x in pick])
            if solved:
                return pick
    return None

def simulate_prsi_or_poker(key: str, cfg: Dict[str, Any], run_id: int) -> None:
    # include bots sometimes
    mp = cfg["players"]["max"]
    n = random.randint(cfg["players"]["min"], min(mp, 4 if key != "poker" else mp))
    players: List[Player] = []
    for i in range(n):
        if cfg.get("rules", {}).get("bot", {}).get("enabled") and random.random() < 0.6:
            players.append(BotPlayer(f"Bot{i+1}", "random"))
        else:
            players.append(Player(f"P{i+1}"))

    g = Game(cfg, players)
    g.start()

    for _ in range(400):
        st = g.state()
        assert_invariants(st)
        if st.get("finished"):
            return
        # just tick bots / do simple random actions for humans (prsi mostly)
        cur = st["players"][st["current_player"]]
        if isinstance(g.players[g.current_player], BotPlayer):
            g.play_turn({"type": "bot_tick", "_internal": True})
            continue

        if st["game"] == "Prší":
            hand = st["hands"][cur]
            if hand and random.random() < 0.7:
                g.play_turn({"type": "play_card", "card": random.choice(hand)})
            else:
                g.play_turn({"type": "draw_card"})
        elif st["game"] == "Poker":
            if random.random() < 0.2:
                g.play_turn({"type": "poker_fold"})
            else:
                g.play_turn({"type": "poker_next"})
    # timeout is ok

def simulate_zoliky(cfg: Dict[str, Any], run_id: int) -> None:
    n = random.randint(cfg["players"]["min"], cfg["players"]["max"])
    players: List[Player] = []
    for i in range(n):
        if random.random() < 0.3:
            players.append(BotPlayer(f"Bot{i+1}", "random"))
        else:
            players.append(Player(f"P{i+1}"))

    g = Game(cfg, players)
    g.start()

    for _ in range(1200):
        st = g.state()
        assert_invariants(st)
        if st.get("finished"):
            return

        pi = st["current_player"]
        pname = st["players"][pi]
        hand = st["hands"][pname]
        opened = st.get("opened", {}).get(pname, False)

        if isinstance(g.players[g.current_player], BotPlayer):
            g.play_turn({"type": "bot_tick", "_internal": True})
            continue

        if st["phase"] == "draw":
            # draw from discard sometimes
            src = "discard" if (st.get("discard_top") and random.random() < 0.3) else "deck"
            g.play_turn({"type": "draw_card", "source": src})
            continue

        # play phase: try add to melds
        melds = st.get("melds", [])
        if opened and melds and random.random() < 0.35:
            c = random.choice(hand)
            # try each meld randomly
            idxs = list(range(len(melds)))
            random.shuffle(idxs)
            added = False
            for mi in idxs:
                # we can't know meld type from state; just try and accept backend's answer
                res = g.play_turn({"type": "rummy_add", "card": c, "meld_index": mi})
                if not (isinstance(res, dict) and res.get("error")):
                    added = True
                    break
            if added:
                continue

        # try meld
        allow_joker = opened
        meld_pick = try_find_meld(hand, allow_joker=allow_joker)
        if meld_pick and random.random() < 0.45:
            res = g.play_turn({"type": "rummy_meld", "cards": meld_pick})
            if isinstance(res, dict) and res.get("error"):
                pass
            else:
                continue

        # if pending opening exists and not opened, sometimes cancel to avoid lock
        if not opened and st.get("pending_points", {}).get(pname, 0) > 0 and random.random() < 0.25:
            g.play_turn({"type": "rummy_cancel_open"})
            continue

        # discard
        g.play_turn({"type": "rummy_discard", "card": random.choice(hand)})

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", nargs="*", default=None)
    ap.add_argument("--runs", type=int, default=200)
    ap.add_argument("--seed", type=int, default=1)
    args = ap.parse_args()

    random.seed(args.seed)
    configs = load_all_configs()
    keys = args.games or list(configs.keys())

    ok = 0
    fail = 0
    failures: List[str] = []

    for run_id in range(args.runs):
        for key in keys:
            try:
                if key == "zoliky":
                    simulate_zoliky(configs[key], run_id)
                else:
                    simulate_prsi_or_poker(key, configs[key], run_id)
                ok += 1
            except Exception as e:
                fail += 1
                failures.append(f"[{key}][run {run_id}] {type(e).__name__}: {e}")

    print("=== SIMULATION SUMMARY ===")
    print(f"seed={args.seed} runs={args.runs} games={keys}")
    print(f"OK:   {ok}")
    print(f"FAIL: {fail}")
    if failures:
        print("\n--- FAILURES (first 30) ---")
        for f in failures[:30]:
            print(f)
        raise SystemExit(1)

if __name__ == "__main__":
    main()
