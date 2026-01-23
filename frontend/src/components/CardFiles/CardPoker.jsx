// src/components/CardFiles/CardPoker.jsx
import { useMemo, useState } from "react";

function JokerFallback({ onClick }) {
  return (
    <div
      onClick={onClick}
      style={{
        width: "80px",
        height: "120px",
        cursor: onClick ? "pointer" : "default",
        borderRadius: "8px",
        boxShadow: "2px 2px 5px rgba(0,0,0,0.3)",
        margin: "4px",
        background: "white",
        border: "1px solid rgba(0,0,0,0.15)",
        display: "grid",
        placeItems: "center",
        fontSize: 36,
        userSelect: "none",
      }}
      title="Joker"
    >
      🃏
    </div>
  );
}

export default function CardPoker({ card, onClick, forceBack = false }) {
  const [jokerImgFailed, setJokerImgFailed] = useState(false);

  const { fileName, isJoker } = useMemo(() => {
    if (!card) return { fileName: null, isJoker: false };
    if (forceBack) return { fileName: "back.svg", isJoker: false };
    if (card === "🃏") return { fileName: "joker.svg", isJoker: true };

    const suit = card.slice(-1);
    const rank = card.slice(0, -1);

    const suitMap = { "♣": "clubs", "♦": "diamonds", "♥": "hearts", "♠": "spades" };
    const rankMap = { J: "jack", Q: "queen", K: "king", A: "ace" };

    const suitName = suitMap[suit];
    const rankName = rankMap[rank] || rank;
    if (!suitName) return { fileName: "back.svg", isJoker: false };

    return { fileName: `${rankName}_of_${suitName}.svg`, isJoker: false };
  }, [card, forceBack]);

  if (!card) return null;
  if (isJoker && jokerImgFailed) return <JokerFallback onClick={onClick} />;

  return (
    <img
      src={`/cards_poker/${fileName}`}
      alt={card}
      onClick={onClick}
      onError={(e) => {
        if (fileName === "joker.svg") setJokerImgFailed(true);
        else e.currentTarget.src = "/cards_poker/back.svg";
      }}
      style={{
        width: "80px",
        height: "120px",
        cursor: onClick ? "pointer" : "default",
        borderRadius: "8px",
        boxShadow: "2px 2px 5px rgba(0,0,0,0.3)",
        margin: "4px",
        background: "white",
      }}
    />
  );
}
