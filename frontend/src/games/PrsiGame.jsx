import CardFactory from "../components/CardFiles/CardFactory";

export default function PrsiGame({
    gameState,
    viewPlayerName,
    viewHand,
    isViewPlayersTurn,

    playCard,
    drawCard,

    chooseSuit,
    chooseColor,
    prettySuit,

    loading,
}) {
    return (
        <>
            <h3 style={{ marginTop: 16 }}>Ruka hráče: {viewPlayerName}</h3>
            <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                {viewHand.map((c, i) => (
                    <CardFactory key={i} gameType="Prší" card={c} onClick={() => playCard(c)} />
                ))}
            </div>

            <button style={{ marginTop: 10 }} disabled={!isViewPlayersTurn || loading} onClick={drawCard}>🃏 Lízni kartu</button>

            {chooseSuit && isViewPlayersTurn && (
                <div style={{ marginTop: 12 }}>
                    <h4>Vyber barvu:</h4>
                    <button onClick={() => chooseColor("♥")}>♥ Srdce</button>
                    <button onClick={() => chooseColor("●")}>● Kule</button>
                    <button onClick={() => chooseColor("♣")}>♣ Žaludy</button>
                    <button onClick={() => chooseColor("♦")}>♦ Zelené</button>
                </div>
            )}

            <h3 style={{ marginTop: 16 }}>Karta na stole</h3>
            {gameState.pile?.length > 0 && (
                <CardFactory gameType="Prší" card={gameState.pile.at(-1)} />
            )}

            <div style={{ marginTop: 8 }}>Balíček: {gameState.deck_count}</div>
            {gameState.active_suit && <div>Aktivní barva: {prettySuit(gameState.active_suit)}</div>}
        </>
    );
}