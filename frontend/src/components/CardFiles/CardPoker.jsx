// src/components/CardFiles/CardPoker.jsx

function CardPoker({ card, onClick }) {
    if (!card) return null;

    const rank = card.slice(0, -1);
    const suit = card.slice(-1);

    const suitMap = {
        "♣": "clubs",
        "♦": "diamonds",
        "♥": "hearts",
        "♠": "spades",
    };

    const rankMap = { J: "jack", Q: "queen", K: "king", A: "ace" };
    const rankName = rankMap[rank] || rank;
    const suitName = suitMap[suit];
    const fileName = `${rankName}_of_${suitName}.svg`;

    return (
        <img
            src={`/cards_poker/${fileName}`}
            alt={card}
            onClick={onClick}
            style={{
                width: "80px",
                height: "120px",
                cursor: onClick ? "pointer" : "default",
                borderRadius: "8px",
                boxShadow: "2px 2px 5px rgba(0,0,0,0.3)",
                margin: "4px",
            }}
        />
    );
}

export default CardPoker;
