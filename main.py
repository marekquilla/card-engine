from fastapi import FastAPI, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json, os, uuid
from collections import defaultdict

from engine.game import Game, Player, BotPlayer

app = FastAPI()

origins = [
    "http://127.0.0.1:5173",
    "http://localhost:5173",
    "https://card-game-frontend-one.vercel.app",
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def load_config(name: str):
    path = os.path.join("configs", "games.json")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if name not in data:
        raise ValueError(f"Game '{name}' not found")
    return data[name]

def list_games():
    path = os.path.join("configs", "games.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)

sessions: dict[str, dict] = {}

# per-game counter for pretty lobby naming
lobby_counters = defaultdict(int)

class Action(BaseModel):
    type: str
    session_id: str | None = None

    # common
    card: str | None = None
    suit: str | None = None
    source: str | None = None

    # rummy (Žolíky)
    cards: list[str] | None = None
    meld_index: int | None = None

    class Config:
        extra = "allow"  # allow future fields without breaking

def auto_play_bots(game: Game, hard_limit: int = 200):
    # let bots play until it's a human turn or game ends
    steps = 0
    while steps < hard_limit and not game.finished:
        p = game.players[game.current_player]
        if not isinstance(p, BotPlayer):
            break
        # call engine's bot tick through public wrapper
        game.play_turn({"type": "bot_tick", "_internal": True})
        steps += 1

@app.get("/games")
def games():
    return list_games()

@app.post("/create_lobby")
def create_lobby(
    game: str = Body(..., embed=True),
    max_players: int = Body(None, embed=True),
):
    cfg = load_config(game)
    mp = max_players or cfg["players"]["max"]

    # pretty lobby name: GameName - Lobby N (increment per-game)
    lobby_counters[cfg["name"]] += 1
    counter = lobby_counters[cfg["name"]]
    lobby_name = f"{cfg['name']} - Lobby {counter}"

    sid = uuid.uuid4().hex[:8]

    display_name = f"{cfg['name']} — Lobby"

    sessions[sid] = {
        "id": sid,                    # technické ID
        "display_name": display_name, # hezký název
        "config": cfg,
        "players": [],
        "max": mp,
        "game": None
    }

    return {
        "session_id": sid,
        "display_name": display_name,
        "config": {"name": cfg["name"], "max": mp}
    }

@app.post("/join_lobby")
def join_lobby(
    session_id: str = Body(..., embed=True),
    name: str = Body(..., embed=True),
    is_bot: bool = Body(False, embed=True),
    bot_strategy: str | None = Body(None, embed=True),
):
    s = sessions.get(session_id)
    if not s: return {"error": "Lobby not found"}
    if s["game"] is not None: return {"error": "Game already started"}
    if len(s["players"]) >= s["max"]: return {"error": "Lobby is full"}

    # ensure unique visible names inside lobby (avoid two players with identical name)
    existing_names = [n for (n, _, _) in s["players"]]
    base_name = name or ""
    final_name = base_name.strip() or None

    if final_name:
        # if name exists, append suffix
        if final_name in existing_names:
            i = 2
            candidate = f"{final_name}#{i}"
            while candidate in existing_names:
                i += 1
                candidate = f"{final_name}#{i}"
            final_name = candidate
    else:
        # generate default names
        default_prefix = "Bot" if is_bot else "Player"
        i = 1
        candidate = f"{default_prefix} {i}"
        while candidate in existing_names:
            i += 1
            candidate = f"{default_prefix} {i}"
        final_name = candidate

    if is_bot:
        strat = bot_strategy or \
            (s["config"]["rules"].get("bot", {}).get("strategies") or ["random"])[0]
        s["players"].append((final_name, True, strat))
    else:
        s["players"].append((final_name, False, None))
    return {"ok": True, "players": s["players"]}

@app.post("/leave_lobby")
def leave_lobby(
    session_id: str = Body(...),
    name: str = Body(...)
):
    s = sessions.get(session_id)
    if not s:
        return {"error": "Lobby not found"}

    # odeber hráče / bota podle jména
    s["players"] = [
        (n, is_bot, strat)
        for (n, is_bot, strat) in s["players"]
        if n != name
    ]

    return {"ok": True}

@app.post("/update_bot")
def update_bot(
    session_id: str = Body(...),
    name: str = Body(...),
    bot_strategy: str = Body(...)
):
    s = sessions.get(session_id)
    if not s:
        return {"error": "Lobby not found"}

    new_players = []
    for (n, is_bot, strat) in s["players"]:
        if n == name and is_bot:
            new_players.append((n, is_bot, bot_strategy))
        else:
            new_players.append((n, is_bot, strat))

    s["players"] = new_players
    return {"ok": True}

@app.get("/lobby/{session_id}")
def lobby_state(session_id: str):
    s = sessions.get(session_id)
    if not s:
        return {"error": "Lobby not found"}

    return {
        "session_id": session_id,                 # technické ID (ne pro UI)
        "display_name": s["display_name"],        
        "players": [
            {"name": n, "is_bot": b, "strategy": st}
            for (n, b, st) in s["players"]
        ],
        "max": s["max"],
        "started": s["game"] is not None,
        "game_name": s["config"]["name"],
    }

@app.post("/start_lobby")
def start_lobby(session_id: str = Body(..., embed=True)):
    s = sessions.get(session_id)
    if not s: return {"error": "Lobby not found"}
    if s["game"] is not None: return {"error": "Already started"}

    cfg = s["config"]
    if len(s["players"]) < cfg["players"]["min"]:
        return {"error": f"Need at least {cfg['players']['min']} players"}

    players_list: list[Player] = []
    for i, (name, is_bot, strat) in enumerate(s["players"]):
        if is_bot:
            players_list.append(BotPlayer(name or f"Bot {i+1}", strat or "random"))
        else:
            players_list.append(Player(name or f"Player {i+1}"))

    game = Game(cfg, players_list)
    game.start()
    s["game"] = game

    #auto_play_bots(game)
    return {"ok": True, "state": game.state()}

@app.post("/play")
def play(action: Action):
    if not action.session_id: return {"error": "Missing session_id"}
    s = sessions.get(action.session_id)
    if not s or not s["game"]: return {"error": "Game not started"}
    
    if s["game"].config["name"] == "War":
        if action.type == "war_turn":
            s["game"].impl.play_turn(action.player)
        elif action.type == "war_shuffle":
            s["game"].impl.reshuffle()
        return {"state": s["game"].state()}
    
    result = s["game"].play_turn(action.dict())

    # prsi choose-suit prompt passes through
    if isinstance(result, dict) and "choose_suit" in result:
        return result

    auto_play_bots(s["game"])
    return {"state": s["game"].state()}

@app.get("/state")
def state(session_id: str):
    s = sessions.get(session_id)
    if not s or not s["game"]:
        return {"error": "Game not started"}
    return s["game"].state()

@app.get("/")
def root():
    return {"status": "ok"}
