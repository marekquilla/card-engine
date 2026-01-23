export default function LobbyWaiting({
    lobby,
    sessionId,
    loadLobby,

    myName,
    setMyName,
    joinAsHuman,

    botName,
    setBotName,
    botStrategy,
    setBotStrategy,
    addBot,

    startLobby,
}) {
    return (
        <div style={{ padding: "2rem" }}>
            <h1>{lobby?.display_name || "Lobby"}</h1>
            <button onClick={() => loadLobby(sessionId)}>↻ Refresh</button>

            <div style={{ marginTop: 10 }}>
                <strong>Hráči:</strong>
                <ul>
                    {(lobby?.players || []).map((p, i) => (
                        <li key={i}>{p.name} {p.is_bot ? `(bot: ${p.strategy})` : ""}</li>
                    ))}
                </ul>
                <div>Max: {lobby?.max}</div>
            </div>

            <div style={{ marginTop: 16 }}>
                <h3>Přidat hráče</h3>
                <input value={myName} onChange={(e) => setMyName(e.target.value)} />
                <button onClick={joinAsHuman}>Přidat</button>
            </div>

            <div style={{ marginTop: 16 }}>
                <h3>Přidat bota</h3>
                <input value={botName} onChange={(e) => setBotName(e.target.value)} />
                <select value={botStrategy} onChange={(e) => setBotStrategy(e.target.value)}>
                    <option value="random">random</option>
                    <option value="safe">safe</option>
                    <option value="aggressive">aggressive</option>
                    <option value="chaotic">chaotic</option>
                </select>
                <button onClick={addBot}>Přidat bota</button>
            </div>

            <div style={{ marginTop: 24 }}>
                <button onClick={startLobby}>▶️ Start hry</button>
            </div>
        </div>
    );
}