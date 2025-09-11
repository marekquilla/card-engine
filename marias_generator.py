import os
from svgwrite import Drawing

OUTPUT_DIR = "frontend/public/cards"
os.makedirs(OUTPUT_DIR, exist_ok=True)

suits = {
    "srdce": "♥",
    "kule": "●",
    "zaludy": "♣",
    "zelene": "♦"
}

colors = {
    "srdce": "red",
    "zaludy": "saddlebrown",
    "zelene": "green"
}

ranks = ["7", "8", "9", "10", "J", "Q", "K", "A"]

CARD_WIDTH = 200
CARD_HEIGHT = 300


def draw_kule(dwg, cx, cy, r):
    """
    Vykreslí trikolóru kule: 1/3 žlutá, 1/3 červená, 1/3 zelená
    """
    # gradient shora dolů
    grad = dwg.linearGradient(start=(0, 0), end=(0, 1), id="kuleGrad")
    grad.add_stop_color(0, "yellow")
    grad.add_stop_color(0.33, "yellow")
    grad.add_stop_color(0.34, "red")
    grad.add_stop_color(0.66, "red")
    grad.add_stop_color(0.67, "green")
    grad.add_stop_color(1, "green")
    dwg.defs.add(grad)

    dwg.add(dwg.circle(center=(cx, cy), r=r, fill="url(#kuleGrad)", stroke="black", stroke_width=2))


def create_card(rank, suit_name, symbol):
    filename = f"{rank}_{suit_name}.svg"
    filepath = os.path.join(OUTPUT_DIR, filename)
    dwg = Drawing(filepath, size=(CARD_WIDTH, CARD_HEIGHT))

    # bílý podklad
    dwg.add(dwg.rect(insert=(0, 0), size=(CARD_WIDTH, CARD_HEIGHT),
                     rx=15, ry=15, fill="white", stroke="black", stroke_width=3))

    if suit_name == "kule":
        # horní hodnota
        dwg.add(dwg.text(rank, insert=(15, 40),
                         font_size="28px", font_family="Arial", fill="black"))
        draw_kule(dwg, 25, 80, 12)

        # dolní hodnota
        dwg.add(dwg.text(rank, insert=(CARD_WIDTH-15, CARD_HEIGHT-15),
                         font_size="28px", font_family="Arial",
                         fill="black", text_anchor="end"))
        draw_kule(dwg, CARD_WIDTH-25, CARD_HEIGHT-55, 12)

        # velký symbol uprostřed
        draw_kule(dwg, CARD_WIDTH/2, CARD_HEIGHT/2, 50)

    else:
        suit_color = colors.get(suit_name, "black")

        # horní hodnota + symbol
        dwg.add(dwg.text(rank, insert=(15, 40),
                         font_size="28px", font_family="Arial", fill=suit_color))
        dwg.add(dwg.text(symbol, insert=(15, 70),
                         font_size="28px", font_family="Arial", fill=suit_color))

        # dolní hodnota + symbol
        dwg.add(dwg.text(rank, insert=(CARD_WIDTH-15, CARD_HEIGHT-15),
                         font_size="28px", font_family="Arial",
                         fill=suit_color, text_anchor="end"))
        dwg.add(dwg.text(symbol, insert=(CARD_WIDTH-15, CARD_HEIGHT-45),
                         font_size="28px", font_family="Arial",
                         fill=suit_color, text_anchor="end"))

        # velký symbol uprostřed
        dwg.add(dwg.text(symbol, insert=(CARD_WIDTH/2, CARD_HEIGHT/2),
                         font_size="120px", font_family="Arial",
                         fill=suit_color, text_anchor="middle",
                         alignment_baseline="middle"))

    dwg.save()
    print(f"✅ Generated {filename}")


for suit_name, symbol in suits.items():
    for rank in ranks:
        create_card(rank, suit_name, symbol)

print("🎉 Všechny mariášové karty vygenerovány do složky:", OUTPUT_DIR)
