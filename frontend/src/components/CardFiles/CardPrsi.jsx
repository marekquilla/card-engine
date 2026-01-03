function CardPrsi({ card, onClick }) {
  if (!card) return null;

  const rank = card.slice(0, -1);
  const suit = card.slice(-1);

  const suitMap = {
    "♥": "srdce",
    "●": "kule",
    "♣": "zaludy",
    "♦": "zelene"
  };

  const fileName = `${rank}_${suitMap[suit]}.svg`;

  return (
    <img
      src={`/cards_marias/${fileName}`}
      alt={card}
      onClick={onClick}
      onError={(e) => {
        e.target.src = "/cards_marias/back.svg"; // fallback, kdyby chyběla karta
      }}
      style={{
        width: "80px",
        height: "120px",
        cursor: onClick ? "pointer" : "default",
        borderRadius: "8px",
        boxShadow: "2px 2px 5px rgba(0,0,0,0.3)",
        margin: "4px",
        background: "white"
      }}
    />
  );
}

export default CardPrsi;
