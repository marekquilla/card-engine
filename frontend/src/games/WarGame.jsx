import CardPoker from "../components/CardFiles/CardPoker";

export default function WarGame({
    gameState,
    sessionId,
    apiCall,
    setGameState,
    viewPlayerName,
}) {
    return (
        <>
            <h3>Válka</h3>

            <div style={{ display: "flex", gap: 20 }}>
                {gameState.players.map(p => (
                    <div key={p}>
                        <strong>{p}</strong><br />
                        Karty: {gameState.deck_sizes[p]}
                    </div>
                ))}
            </div>

            <h4>Karty na stole</h4>
            <div style={{ display: "flex", gap: 16 }}>
                {gameState.table.map(([p, c], i) => (
                    <div key={i}>
                        <div>{p}</div>
                        <CardPoker card={c} />
                    </div>
                ))}
            </div>

            {gameState.war_piles.length > 0 && (
                <>
                    <h4>Rozstřel</h4>
                    <div style={{ display: "flex", gap: 40 }}>
                        {gameState.war_piles.map(([p, cards], i) => (
                            <div key={i}>
                                <strong>{p}</strong>
                                <div style={{ display: "flex", gap: 8 }}>
                                    {cards.map((c, j) => (
                                        <CardPoker key={j} card={c} />
                                    ))}
                                </div>
                            </div>
                        ))}
                    </div>
                </>
            )}

            <div style={{ marginTop: 16 }}>
                <button onClick={async () => {
                    const r = await apiCall("/play", {
                        session_id: sessionId,
                        type: "war_turn",
                        player: viewPlayerName,
                    });
                    if (r.state) setGameState(r.state);
                }}>
                    Otočit kartu
                </button>
                <button onClick={async () => {
                    const r = await apiCall("/play", { session_id: sessionId, type: "war_shuffle" });
                    if (r.state) setGameState(r.state);
                }}>
                    Zamíchat balíček
                </button>
            </div>

            {gameState.finished && <h2>Vítěz: {gameState.winner}</h2>}
        </>
    );
}