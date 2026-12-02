"""L'icône du site : une fleur de cerisier en néon, chaque pétale d'une couleur de la charte (rose, cyan, sodium,
violet, corail), sur une tuile de nuit. Les sources sont des SVG (tools/src/icone/) : la version normale donne
apple-touch-icon.png (192 × 192) ; une version aux traits plus épais, lisible dans un onglet, donne favicon.png (64 × 64).
Rendu par Chrome sans fenêtre, réduit par Pillow. Usage, depuis la racine du dépôt : python3 tools/fleur_icone.py ;
changer ensuite le ?v= des liens vers l'icône (toutes les pages et site.webmanifest)."""
import subprocess, tempfile
from pathlib import Path
from PIL import Image

RACINE = Path(__file__).resolve().parent.parent
SRC = RACINE / "tools" / "src" / "icone"
COUL = ["#ff8ad1", "#5ee6ff", "#ffc36b", "#9d7bff", "#ff7a63"]
NUIT = "#17132c"
SAKURA = ("M 0 0 C -80 -44 -108 -152 -60 -198 Q -32 -220 -8 -196 L 0 -178 L 8 -196 Q 32 -220 60 -198 "
          "C 108 -152 80 -44 0 0 Z")

def melange(h, autre, k):
    a = [int(h[i:i + 2], 16) for i in (1, 3, 5)]; b = [int(autre[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(a[n] + (b[n] - a[n]) * k):02x}" for n in range(3))

def fleur(trait, halo, fond, coeur):
    """trait : épaisseur du néon ; halo : flou de la lueur ; fond : part de nuit dans le dedans du pétale."""
    def petales(epais):
        return "".join(f'<path d="{SAKURA}" transform="translate(256 262) rotate({k * 72}) scale(.9)" '
                       f'fill="{melange(COUL[k], NUIT, fond)}" stroke="{COUL[k]}" stroke-width="{epais}" '
                       f'stroke-linejoin="round"/>' for k in range(5))
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="512" height="512" viewBox="0 0 512 512"><defs>'
            '<radialGradient id="nuit" cx="50%" cy="45%" r="70%"><stop offset="0" stop-color="#2a2056"/>'
            '<stop offset="1" stop-color="#110d24"/></radialGradient>'
            f'<filter id="halo" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="{halo}"/></filter>'
            '</defs><rect x="14" y="14" width="484" height="484" rx="104" fill="url(#nuit)" stroke="#3b3070" stroke-width="6"/>'
            f'<g filter="url(#halo)" opacity=".9">{petales(trait * 1.45)}</g>{petales(trait)}'
            f'<circle cx="256" cy="262" r="{coeur + 9}" fill="{NUIT}"/><circle cx="256" cy="262" r="{coeur}" fill="#ffc36b"/>'
            f'<circle cx="256" cy="262" r="{coeur * .55:.0f}" fill="#fff1d6"/></svg>')

def rendu(svg, png):
    with tempfile.TemporaryDirectory() as profil:
        subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--default-background-color=00000000", f"--user-data-dir={profil}", "--window-size=512,512",
                        f"--screenshot={png}", svg.as_uri()], check=True, capture_output=True, timeout=120)

SRC.mkdir(parents=True, exist_ok=True)
for nom, taille, args in (("fleur-neon", 192, (11, 12, .82, 30)), ("fleur-neon-onglet", 64, (19, 14, .74, 36))):
    svg = SRC / f"{nom}.svg"; svg.write_text(fleur(*args))
    with tempfile.TemporaryDirectory() as t:
        png = Path(t) / "rendu.png"; rendu(svg, png)
        im = Image.open(png).convert("RGBA").resize((taille, taille), Image.LANCZOS)
    im.save(RACINE / ("apple-touch-icon.png" if taille == 192 else "favicon.png"))
print("favicon.png, apple-touch-icon.png")
