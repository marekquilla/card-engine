import { useEffect, useRef, useState } from "react";

import useGameView from "./api/useGameView";
import GamePage from "./pages/GamePage";
import LobbyPage from "./pages/LobbyPage";
import HomePage from "./pages/HomePage";
import GameSelect from "./pages/GameSelect";

import { apiCall } from "./api/client";

export default function App() {

  const [screen, setScreen] = useState("home");
  // "home" | "select" | "lobby" | "game"
  // --- LOBBY ---
  const [sessionId, setSessionId] = useState("");
  const [lobby, setLobby] = useState(null);
  const [myName, setMyName] = useState("Player");
  const [botName, setBotName] = useState("");
  const [botStrategy, setBotStrategy] = useState("random");
  const [selectedGame, setSelectedGame] = useState(null);
  const [maxPlayers, setMaxPlayers] = useState(4);

  // --- GAME ---
  const [gameState, setGameState] = useState(null);
  const [chooseSuit, setChooseSuit] = useState(false);
  const [loading, setLoading] = useState(false);
  const pollRef = useRef(null);

  // UI helpers
  const [selectedCards, setSelectedCards] = useState([]);

  const {
    players,
    currentPlayerName,
    viewPlayerName,
    viewHand,
    isViewPlayersTurn,
    nextViewer,
    prevViewer,
    isWar,
    isBlackjack,
    isPoker,
    isPrsi,
    isZoliky,
  } = useGameView(gameState);

  const pokerPhase = gameState?.phase;
  const pokerPot = gameState?.pot || 0;
  const pokerStacks = gameState?.stacks || {};
  const pokerBets = gameState?.bets || {};
  const toCall = (viewPlayerName && pokerBets && pokerBets[viewPlayerName] != null)
    ? Math.max(...Object.values(pokerBets)) - pokerBets[viewPlayerName]
    : 0;

  // polling
  useEffect(() => {
    if (!sessionId || !gameState) return;
    pollRef.current = setInterval(async () => {
      try {
        const s = await apiCall(`/state?session_id=${sessionId}`);
        if (!s.error) setGameState(s);
      } catch { }
    }, 1000);
    return () => clearInterval(pollRef.current);
  }, [sessionId, gameState]);

  useEffect(() => {
    // clear selection when player/turn changes
    setSelectedCards([]);
  }, [viewPlayerName, gameState?.current_player, gameState?.game]);

  // ---- LOBBY handlers ----
  async function createLobby() {
    try {
      const r = await apiCall("/create_lobby", {
        game: selectedGame,
        max_players: maxPlayers,
      });
      // backend vrací top-level display_name a config
      setSessionId(r.session_id);
      setLobby({
        players: [],
        max: r.config.max,
        game_name: r.config.name,
        display_name: r.display_name, // <- tady je správný název
      });
    } catch (err) {
      console.error("createLobby failed", err);
      alert("Chyba při vytváření lobby — zkontroluj backend v konzoli.");
    }
  }


  async function loadLobby(id) {
    const r = await apiCall(`/lobby/${id}`);
    if (r.error) return alert(r.error);
    setSessionId(id);
    setLobby(r);
  }

  async function joinAsHuman() {
    const r = await apiCall("/join_lobby", {
      session_id: sessionId,
      name: myName,
      is_bot: false,
    });
    if (r.error) return alert(r.error);
    await loadLobby(sessionId);
  }

  async function addBot(strategy) {
    if (!lobby) {
      alert("Neexistující lobby, nejdřív vytvoř lobby.");
      return;
    }
    // generuj unikátní jméno aby se eliminovaly kolize
    const botCount = (lobby.players || []).filter(p => (p.is_bot || p.isBot || (p.name && p.name.toLowerCase().includes("bot")))).length + 1;
    const botName = `Bot ${botCount}`;

    console.log("API CALL join_lobby (addBot)", { session_id: sessionId, name: botName, is_bot: true, bot_strategy: strategy });

    const r = await apiCall("/join_lobby", {
      session_id: sessionId,
      name: botName,
      is_bot: true,
      bot_strategy: strategy,
    });

    console.log("addBot result:", r);
    if (r.error) return alert(r.error);
    await loadLobby(sessionId);
  }

  async function removeBot(botName) {
    console.log("API CALL leave_lobby (removeBot)", { session_id: sessionId, name: botName });
    const r = await apiCall("/leave_lobby", {
      session_id: sessionId,
      name: botName,
    });
    console.log("removeBot result:", r);
    if (r.error) return alert(r.error);
    await loadLobby(sessionId);
  }

  async function updateBotStrategy(botName, strategy) {
    console.log("API CALL update_bot (updateBotStrategy)", { session_id: sessionId, name: botName, bot_strategy: strategy });
    const r = await apiCall("/update_bot", {
      session_id: sessionId,
      name: botName,
      bot_strategy: strategy,
    });
    console.log("updateBotStrategy result:", r);
    if (r.error) return alert(r.error);
    await loadLobby(sessionId);
  }

  async function startLobby() {
    const r = await apiCall("/start_lobby", { session_id: sessionId });
    if (r.error) return alert(r.error);
    setGameState(r.state);
  }

  // ---- Generic actions ----
  async function playCard(card) {
    if (!isViewPlayersTurn) return;
    setLoading(true);
    try {
      const res = await apiCall("/play", { session_id: sessionId, type: "play_card", card });
      if (res.choose_suit) setChooseSuit(true);
      else if (res.state) setGameState(res.state);
    } finally {
      setLoading(false);
    }
  }

  async function drawCard() {
    if (!isViewPlayersTurn) return;
    const r = await apiCall("/play", { session_id: sessionId, type: "draw_card" });
    if (!r.error) setGameState(r.state);
  }

  async function chooseColor(unicodeSuit) {
    if (!isViewPlayersTurn) return;
    const r = await apiCall("/play", { session_id: sessionId, type: "choose_suit", suit: unicodeSuit });
    setChooseSuit(false);
    if (!r.error) setGameState(r.state);
  }

  async function pokerCheck() {
    if (!isViewPlayersTurn) return;
    const r = await apiCall("/play", {
      session_id: sessionId,
      type: "poker_check",
    });
    if (r.state) setGameState(r.state);
  }

  async function pokerCall() {
    if (!isViewPlayersTurn) return;
    const r = await apiCall("/play", {
      session_id: sessionId,
      type: "poker_call",
    });
    if (r.state) setGameState(r.state);
  }

  async function pokerRaise(amount) {
    if (!isViewPlayersTurn) return;
    const r = await apiCall("/play", {
      session_id: sessionId,
      type: "poker_raise",
      amount,
    });
    if (r.error) alert(r.error);
    else setGameState(r.state);
  }

  async function pokerFold() {
    if (!isViewPlayersTurn) return;
    const r = await apiCall("/play", {
      session_id: sessionId,
      type: "poker_fold",
    });
    if (r.state) setGameState(r.state);
  }

  // ---- Žolíky (Rummy) actions ----
  const zolikyPhase = gameState?.phase; // draw | play
  const zolikyOpened = !!gameState?.opened?.[viewPlayerName];
  const openPts = gameState?.pending_points?.[viewPlayerName] || 0;
  const openReq = gameState?.open_points_req || 30;

  async function rummyDraw(source) {
    if (!isViewPlayersTurn) return;
    const r = await apiCall("/play", { session_id: sessionId, type: "draw_card", source });
    if (r.error) alert(r.error);
    else setGameState(r.state);
  }

  async function rummyMeld() {
    if (!isViewPlayersTurn) return;
    if (selectedCards.length < 3) return alert("Vyber aspoň 3 karty.");
    const r = await apiCall("/play", { session_id: sessionId, type: "rummy_meld", cards: selectedCards });
    if (r.error) alert(r.error);
    else setGameState(r.state);
  }

  async function rummyAdd(meldIndex) {
    if (!isViewPlayersTurn) return;
    if (selectedCards.length !== 1) return alert("Vyber přesně 1 kartu pro přidání.");
    const r = await apiCall("/play", { session_id: sessionId, type: "rummy_add", card: selectedCards[0], meld_index: meldIndex });
    if (r.error) alert(r.error);
    else setGameState(r.state);
  }

  async function rummyDiscard() {
    if (!isViewPlayersTurn) return;
    if (selectedCards.length !== 1) return alert("Vyber přesně 1 kartu k odhození.");
    const r = await apiCall("/play", { session_id: sessionId, type: "rummy_discard", card: selectedCards[0] });
    if (r.error) alert(r.error);
    else setGameState(r.state);
  }

  async function rummyCancelOpen() {
    if (!isViewPlayersTurn) return;
    const r = await apiCall("/play", { session_id: sessionId, type: "rummy_cancel_open" });
    if (r.error) alert(r.error);
    else setGameState(r.state);
  }

  function toggleSelect(card) {
    setSelectedCards((prev) => (prev.includes(card) ? prev.filter((x) => x !== card) : [...prev, card]));
  }

  const prettySuit = (s) => {
    switch (s) {
      case "♥": return "Srdce ♥";
      case "●": return "Kule ●";
      case "♣": return "Žaludy ♣";
      case "♦": return "Zelené ♦";
      default: return s || "";
    }
  };

  // ---------- RENDERY ----------
  if (screen === "home") {
    return <HomePage onStart={() => setScreen("select")} />;
  }

  if (screen === "select") {
    return (
      <GameSelect
        onPick={async (game) => {
          setSelectedGame(game);

          // AUTOMATICKY vytvoř lobby
          const r = await apiCall("/create_lobby", {
            game,
            max_players: 4, // klidně natvrdo, později nastavitelné
          });

          setSessionId(r.session_id);
          setLobby({
            players: [],
            max: r.config.max,
            game_name: r.config.name,
            display_name: r.display_name,
          });

          setScreen("lobby"); // ⬅️ JDEŠ ROVNOU DO LOBBY
        }}
        onBack={() => setScreen("home")}
      />

    );
  }

  if (screen === "lobby") {
    return (
      <LobbyPage
        lobby={lobby}
        sessionId={sessionId}

        myName={myName}
        setMyName={setMyName}
        joinAsHuman={joinAsHuman}

        botStrategy={botStrategy}
        setBotStrategy={setBotStrategy}
        addBot={addBot}
        removeBot={removeBot}
        updateBotStrategy={updateBotStrategy}

        onStart={() => {
          startLobby();
          setScreen("game");
        }}

        onBack={() => setScreen("select")}
      />
    );
  }

  // fallback = hra
  return (
    <GamePage
      gameState={gameState}
      currentPlayerName={currentPlayerName}
      viewPlayerName={viewPlayerName}
      isViewPlayersTurn={isViewPlayersTurn}
      nextViewer={nextViewer}
      prevViewer={prevViewer}
      isWar={isWar}
      isBlackjack={isBlackjack}
      isPoker={isPoker}
      isPrsi={isPrsi}
      isZoliky={isZoliky}
      players={players}
      viewHand={viewHand}
      pokerStacks={pokerStacks}
      pokerBets={pokerBets}
      pokerPhase={pokerPhase}
      pokerPot={pokerPot}
      toCall={toCall}
      playCard={playCard}
      drawCard={drawCard}
      chooseSuit={chooseSuit}
      chooseColor={chooseColor}
      prettySuit={prettySuit}
      loading={loading}
      pokerCheck={pokerCheck}
      pokerCall={pokerCall}
      pokerRaise={pokerRaise}
      pokerFold={pokerFold}
      zolikyPhase={zolikyPhase}
      zolikyOpened={zolikyOpened}
      openPts={openPts}
      openReq={openReq}
      selectedCards={selectedCards}
      setSelectedCards={setSelectedCards}
      toggleSelect={toggleSelect}
      rummyDraw={rummyDraw}
      rummyMeld={rummyMeld}
      rummyDiscard={rummyDiscard}
      rummyAdd={rummyAdd}
      rummyCancelOpen={rummyCancelOpen}
      sessionId={sessionId}
      apiCall={apiCall}
      setGameState={setGameState}
    />
  );
}
