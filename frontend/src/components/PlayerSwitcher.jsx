export default function PlayerSwitcher({
    viewPlayerName,
    isViewPlayersTurn,
    onPrev,
    onNext,
    showTurnInfo,
}) {
    return (
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
            <button onClick={onPrev}>◀</button>

            <div>
                <strong>Zobrazený hráč:</strong> {viewPlayerName}
                {showTurnInfo && (
                    <> {isViewPlayersTurn ? "(můj tah)" : "(čekám)"}</>
                )}
            </div>

            <button onClick={onNext}>▶</button>
        </div>
    );
}