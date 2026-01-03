from fastapi import FastAPI, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json, os, uuid

from engine.game import Game, Player, BotPlayer

app = FastAPI()

# CORS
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

# ----- Konfigurace -----
def load_config(name: str):
    path = os.path.join("configs", "games.json")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if name not in data:
        raise ValueError(f"Game '{name}' not found")
    return data[name]

# ----- Lobby (in-memory) -----
# sessions[session_id] = {"config":..., "players":[(name,is_bot,strategy)], "game":Game|None, "max": int}
sessions: dict[str, dict] = {}

class Action(BaseModel):
    type: str
    card: str | None = None
    suit: str | None = None   # Unicode suit: ♥ ● ♣ ♦
    session_id: str | None = None

# ---------- LOBBY API ----------
@app.post("/create_lobby")
def create_lobby(
    game: str = Body(..., embed=True),
    max_players: int = Body(None, embed=True),
):
    cfg = load_config(game)
    mp = max_players or cfg["players"]["max"]
    sid = uuid.uuid4().hex[:8]
    sessions[sid] = {"config": cfg, "players": [], "max": mp, "game": None}
    return {"session_id": sid, "config": {"name": cfg["name"], "max": mp}}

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

    if is_bot:
        strat = bot_strategy or \
            (s["config"]["rules"].get("bot", {}).get("strategies") or ["random"])[0]
        s["players"].append((name, True, strat))
    else:
        s["players"].append((name, False, None))
    return {"ok": True, "players": s["players"]}

@app.get("/lobby/{session_id}")
def lobby_state(session_id: str):
    s = sessions.get(session_id)
    if not s: return {"error": "Lobby not found"}
    return {
        "session_id": session_id,
        "players": [{"name": n, "is_bot": b, "strategy": st} for (n, b, st) in s["players"]],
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

    # vytvoření hráčů
    players: list[Player] = []
    for i, (name, is_bot, strat) in enumerate(s["players"]):
        if is_bot:
            players.append(BotPlayer(name or f"Bot {i+1}", strat or "random"))
        else:
            players.append(Player(name or f"Player {i+1}"))

    game = Game(cfg, players)
    game.start()
    s["game"] = game
    return {"ok": True, "state": game.state()}

# ---------- HRA API ----------
@app.post("/play")
def play(action: Action):
    if not action.session_id: return {"error": "Missing session_id"}
    s = sessions.get(action.session_id)
    if not s or not s["game"]: return {"error": "Game not started"}
    result = s["game"].play_turn(action.dict())
    if isinstance(result, dict) and "choose_suit" in result:
        return result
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
