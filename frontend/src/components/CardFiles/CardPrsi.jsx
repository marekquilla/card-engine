function CardPrsi({ card, onClick }) {
  if (!card) return null;

  // card přijde např. jako "7♣" nebo "A♥"
  const rank = card.slice(0, -1);
  const suit = card.slice(-1);

  // mapování Unicode znaků → názvy složek
  const suitMap = {
    "♥": "srdce",
    "●": "kule",      // pokud backend posílá koule jako "●"
    "♣": "zaludy",
    "♦": "zelene"
  };

  const fileName = `${rank}_${suitMap[suit]}.svg`;

  return (
    <img
      src={`/cards_marias/${fileName}`}
      alt={card}
      onClick={onClick}
      style={{
        width: "80px",
        height: "120px",
        cursor: onClick ? "pointer" : "default",
        borderRadius: "8px",
        boxShadow: "2px 2px 5px rgba(0,0,0,0.3)",
        margin: "4px"
      }}
    />
  );
}

export default CardPrsi;
