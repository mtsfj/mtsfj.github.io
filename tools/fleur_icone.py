"""L'icône du site (favicon.png 64 × 64, apple-touch-icon.png 192 × 192) : une fleur dont chaque pétale est d'une
sorte différente, sa couleur (rose, cyan, sodium, violet, corail : la charte) et son bout (rond, pointu, fendu, en
goutte, coupé), sur une tuile de nuit. Dessinée sur une grille de 32 × 32 pixels logiques, agrandie au plus proche
voisin. Deux variantes restent dans le code : « carte » (la carte beige de l'ancienne icône) et « enseigne » (les seuls
contours, en néon). Usage, depuis la racine du dépôt : python3 tools/fleur_icone.py ; changer ensuite le ?v= des liens
vers l'icône (toutes les pages et site.webmanifest)."""
import math, sys
from pathlib import Path
from PIL import Image

N = 32
NUIT, BORD_NUIT = (23, 19, 44), (52, 42, 92)
ROSE, CORAIL, SODIUM, VIOLET, CYAN = (255, 138, 209), (255, 122, 99), (255, 195, 107), (157, 123, 255), (94, 230, 255)
CREME, BEIGE, TEAL = (255, 241, 214), (226, 214, 200), (95, 143, 154)
C = (16.0, 16.5)
R0, A, B = 7.4, 5.9, 4.1          # centre du pétale, demi-longueur, demi-largeur (pixels logiques)

def dans(bout, angle, x, y):
    """(x, y) dans le pétale ? u le long du pétale, v en travers ; t va de -1 (base) à 1 (bout)."""
    dx, dy = x - C[0], y - C[1]
    u, v = dx * math.cos(angle) + dy * math.sin(angle), -dx * math.sin(angle) + dy * math.cos(angle)
    t = (u - R0) / A
    if t * t + (v / B) ** 2 > 1:
        return False
    if bout == "rond":
        return True
    if bout == "pointu":            # les flancs se resserrent en pointe sur le dernier tiers
        return t < 0.92 and (t < 0.3 or abs(v) <= B * (0.92 - t) / 0.62 * 0.9)
    if bout == "fendu":             # une entaille en V au bout, comme un pétale de cerisier
        return not (t > 0.5 and abs(v) < (t - 0.5) * 2.4)
    if bout == "goutte":            # étroite à la base, ronde au bout
        return abs(v) <= B * min(1.0, 0.35 + 0.65 * (t + 1) / 1.1)
    if bout == "coupe":             # bout tranché droit, large
        return t < 0.72 and abs(v) <= B * 1.0
    raise ValueError(bout)

PETALES = [("rond", ROSE), ("pointu", CYAN), ("fendu", SODIUM), ("goutte", VIOLET), ("coupe", CORAIL)]

def grille():
    g = [[None] * N for _ in range(N)]
    for k, (bout, coul) in enumerate(PETALES):
        ang = -math.pi / 2 + k * 2 * math.pi / 5
        for j in range(N):
            for i in range(N):
                if g[j][i] is None and dans(bout, ang, i + 0.5, j + 0.5):
                    g[j][i] = k
    return g

def melange(a, b, k):
    return tuple(int(round(a[n] + (b[n] - a[n]) * k)) for n in range(3))

def tuile(px, style):
    for j in range(N):
        for i in range(N):
            dx, dy = max(0.0, abs(i + 0.5 - 16) - 11.5), max(0.0, abs(j + 0.5 - 16) - 11.5)
            r = math.hypot(dx, dy)
            if r <= 4.5:
                bord = r > 3.5
                if style == "carte":
                    px[i, j] = (NUIT if bord else BEIGE) + (255,)
                else:
                    px[i, j] = (BORD_NUIT if bord else NUIT) + (255,)

def dessine(style):
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0)); px = im.load(); g = grille()
    tuile(px, style)
    fond = BEIGE if style == "carte" else NUIT
    for j in range(N):
        for i in range(N):
            k = g[j][i]
            if k is None: continue
            coul = PETALES[k][1]
            voisins = [(ii, jj) for ii, jj in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1))]
            bord = any(not (0 <= ii < N and 0 <= jj < N) or g[jj][ii] != k for ii, jj in voisins)
            d = math.hypot(i + 0.5 - C[0], j + 0.5 - C[1])
            if style == "enseigne":
                c = coul if bord else melange(NUIT, coul, 0.14)
            elif bord:
                c = melange(coul, NUIT, 0.55)                  # le trait du pétale
            elif d < R0 - A + 2.6:
                c = melange(coul, NUIT, 0.22)                  # le creux près du cœur
            else:
                c = coul
            px[i, j] = c + (255,)
    if style != "enseigne":                                    # un reflet par pétale
        for k in range(5):
            ang = -math.pi / 2 + k * 2 * math.pi / 5
            x = C[0] + (R0 + 0.6) * math.cos(ang) - 1.4 * math.sin(ang)
            y = C[1] + (R0 + 0.6) * math.sin(ang) + 1.4 * math.cos(ang)
            i, j = int(x), int(y)
            if g[j][i] == k: px[i, j] = melange(PETALES[k][1], (255, 255, 255), 0.55) + (255,)
    for j in range(N):                                          # le cœur
        for i in range(N):
            d = math.hypot(i + 0.5 - C[0], j + 0.5 - C[1])
            if d <= 2.6: px[i, j] = ((SODIUM if style == "enseigne" else CREME) if d <= 1.8 else NUIT) + (255,)
    if style == "carte":
        for i in range(10, 22): px[i, 28] = TEAL + (255,)
    return im

racine = Path(__file__).resolve().parent.parent
im = dessine("nuit")
im.resize((64, 64), Image.NEAREST).save(racine / "favicon.png")
im.resize((192, 192), Image.NEAREST).save(racine / "apple-touch-icon.png")
print("favicon.png, apple-touch-icon.png")
