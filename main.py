from fastapi import FastAPI, Body
from pydantic import BaseModel
from engine.game import Game
from engine.config import load_game_config
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

game_instance: Game | None = None


class Action(BaseModel):
    type: str
    card: str | None = None
    suit: str | None = None


@app.post("/new_game")
def new_game(body: dict = Body(...)):
    global game_instance
    game = body.get("game")
    player_count = body.get("player_count")
    use_bot = body.get("use_bot", False)

    config = load_game_config(game)

    # validace počtu hráčů
    if isinstance(config["players"], dict):
        min_p = config["players"]["min"]
        max_p = config["players"]["max"]
        if not (min_p <= player_count <= max_p):
            return {"error": f"Počet hráčů musí být mezi {min_p} a {max_p}"}
    else:
        player_count = config["players"]

    # přepiš na integer + přidej flag bota
    config = dict(config)
    config["players"] = int(player_count)
    config["use_bot"] = bool(use_bot)

    print("DEBUG new_game:", game, player_count, use_bot)
    print("DEBUG config:", config)

    game_instance = Game(config)
    game_instance.start()
    return {"status": "ok", "state": game_instance.state()}


@app.post("/play")
def play(action: Action):
    global game_instance
    if not game_instance:
        return {"error": "Game not started"}

    result = game_instance.play_turn(action.dict())

    if isinstance(result, dict) and "choose_suit" in result:
        return result

    return {"state": game_instance.state()}


@app.get("/state")
def state():
    global game_instance
    if not game_instance:
        return {"error": "Game not started"}
    return game_instance.state()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000, reload=True)
