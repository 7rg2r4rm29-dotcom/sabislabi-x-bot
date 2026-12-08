"""Dessine la bannière du profil X (1500 × 500), dans le style des vidéos explicatives : fond bleu
nuit, halo bleu, titre blanc avec un mot en jaune. À lancer sur le serveur, où se trouve la police
DejaVu des vidéos :  cd ~/x-degen-bot && .venv/bin/python profil/make_banner.py [sortie.png]

Version française du 08/12/2026 (le compte passe en français et montre aussi comment se servir de
l'IA). C'est le propriétaire qui met la bannière sur son profil, jamais le bot."""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from bot.explainer import ACCENT, BG, BG2, GLOW, SOFT, WHITE, font  # noqa: E402

W, H = 1500, 500
KICKER = "LE FUTUR, EXPLIQUÉ SIMPLEMENT"
LINES = [[("Le futur arrive ", WHITE), ("plus vite", ACCENT)], [("que vous ne le pensez.", WHITE)]]
SUB = "IA  ·  robots  ·  jeux vidéo  ·  et comment vous en servir"


def background() -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    px = img.load()
    for x in range(W):                      # du bleu nuit, à gauche, au bleu plus clair, à droite
        t = (x / (W - 1)) ** 1.4
        col = tuple(int(BG[i] * (1 - t) + BG2[i] * t) for i in range(3))
        for y in range(H):
            px[x, y] = col
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    ImageDraw.Draw(glow).ellipse((W - 620, -420, W + 320, 420), fill=GLOW)
    glow = glow.filter(ImageFilter.GaussianBlur(190))
    return Image.blend(img, Image.composite(glow, img, glow.convert("L").point(lambda v: min(255, v * 2))), 0.55)


def spaced(draw: ImageDraw.ImageDraw, text: str, f, y: int, fill, gap: int) -> None:
    widths = [draw.textlength(ch, font=f) for ch in text]
    x = (W - (sum(widths) + gap * (len(text) - 1))) / 2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=f, fill=fill)
        x += w + gap


def main(out: Path) -> None:
    img = background()
    d = ImageDraw.Draw(img)
    spaced(d, KICKER, font(26), 104, ACCENT, 7)
    size = 86
    while size > 40:                        # le titre tient toujours dans la largeur, marges comprises
        f = font(size)
        if max(sum(d.textlength(t, font=f) for t, _c in line) for line in LINES) <= W - 240:
            break
        size -= 2
    y = 160
    for line in LINES:
        x = (W - sum(d.textlength(t, font=f) for t, _c in line)) / 2
        for text, colour in line:
            d.text((x, y), text, font=f, fill=colour)
            x += d.textlength(text, font=f)
        y += int(size * 1.14)
    fs = font(30, bold=False)
    d.text(((W - d.textlength(SUB, font=fs)) / 2, y + 22), SUB, font=fs, fill=SOFT)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG", optimize=True)
    print(f"bannière écrite : {out} ({W} × {H}, titre en {size} px)")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / "banniere-x.png")
