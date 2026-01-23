import CardFactory from "../components/CardFiles/CardFactory";

export default function PokerGame({
    gameState,

    players,
    currentPlayerName,
    viewPlayerName,
    viewHand,
    isViewPlayersTurn,

    pokerStacks,
    pokerBets,
    pokerPhase,
    pokerPot,
    toCall,

    pokerCheck,
    pokerCall,
    pokerRaise,
    pokerFold,
}) {
    return (
        <>
            <div style={{ marginTop: 10 }}>
                <strong>Fáze:</strong> {pokerPhase}
            </div>

            <div style={{ marginTop: 10 }}>
                <strong>Pot:</strong> {pokerPot}
            </div>

            <h3 style={{ marginTop: 12 }}>Hráči</h3>
            <div style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
                {players.map((p) => (
                    <div
                        key={p}
                        style={{
                            padding: 10,
                            border: p === currentPlayerName ? "2px solid #4caf50" : "1px solid #555",
                            borderRadius: 8,
                            minWidth: 140,
                        }}
                    >
                        <div><strong>{p}</strong></div>
                        <div>Stack: {pokerStacks[p]}</div>
                        <div>Vsazeno: {pokerBets[p]}</div>
                    </div>
                ))}
            </div>

            <h3 style={{ marginTop: 16 }}>Karty hráče: {viewPlayerName}</h3>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                {viewHand.map((c, i) => (
                    <CardFactory key={i} gameType="Poker" card={c} />
                ))}
            </div>

            <h3 style={{ marginTop: 16 }}>Community</h3>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                {(gameState.community || []).map((c, i) => (
                    <CardFactory key={i} gameType="Poker" card={c} />
                ))}
            </div>

            {isViewPlayersTurn && !gameState.finished && (
                <div style={{ marginTop: 16, display: "flex", gap: 8 }}>
                    <button onClick={pokerCheck} disabled={toCall > 0}>
                        Check
                    </button>

                    <button onClick={pokerCall} disabled={toCall === 0}>
                        Call ({toCall})
                    </button>

                    <button onClick={() => pokerRaise(50)}>
                        Raise +50
                    </button>

                    <button onClick={() => pokerRaise(pokerStacks[viewPlayerName])}>
                        All-in
                    </button>

                    <button onClick={pokerFold}>
                        Fold
                    </button>
                </div>
            )}

            {gameState.finished && (
                <h2 style={{ marginTop: 20 }}>
                    Vítěz: {gameState.winners.join(", ")}
                </h2>
            )}
        </>
    );
}