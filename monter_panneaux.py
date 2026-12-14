"""Edit « panneaux » : copie de la réf. 12 (edit Rudeus aux panneaux), avec Eris, en carré.
Intro en grille : trois bandes verticales et deux moitiés qui se remplacent une à une sur le rythme (0 → 8,8 s). Puis
des plans plein écran délavés avec zooms et entrées floues, encarts carrés, « BOOM » en serif noir avec étincelles,
passage bleu-vert, lueur, gros plan sur l'œil, passage de nuit, fin au noir (l'original finit au blanc : ici non, le
blanc ne plaît pas). Instants mesurés sur l'original.

    python3 monter_panneaux.py sortie.mp4

Médias dans medias/ (non versionné) : edit*.jpg et panneaux.mp3, le son de la réf. 12.
"""
import math, subprocess, sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

MEDIAS = Path(__file__).parent / 'medias'
SON = MEDIAS / 'panneaux.mp3'
SORTIE = sys.argv[1] if len(sys.argv) > 1 else 'panneaux.mp4'
T, FPS = 1080, 30
FIN_IMAGE, FIN_MUSIQUE, FIN = 26.2, 28.6, 29.0
POLICE_BOOM = '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf'
POLICE_WM = '/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf'

# Centre du visage dans chaque image (fraction de largeur, de hauteur), repris d'« ironie »
VISAGES = {1: (.71, .39), 4: (.54, .33), 6: (.50, .40), 7: (.36, .24), 8: (.54, .48), 9: (.33, .31),
           10: (.47, .37), 11: (.53, .49), 12: (.41, .22), 13: (.49, .37), 15: (.62, .33), 16: (.62, .30), 17: (.52, .19),
           18: (.46, .38), 19: (.34, .52), 20: (.42, .42), 21: (.57, .50), 23: (.53, .36)}

G, M, D = (0, 0, 360, T), (360, 0, 720, T), (720, 0, T, T)  # bandes gauche, milieu, droite
HAUT, BAS, PLEIN = (0, 0, T, 540), (0, 540, T, T), (0, 0, T, T)
# Plans : (début, zone, image, zoom, vitesse du zoom par seconde, teinte, entrée). Un plan plein écran efface tout ;
# un panneau se pose par-dessus ce qui est déjà là.
PLANS = [
    (0, G, 7, 1, .03, 'doux', 'pop'), (.8, M, 10, 1, .03, 'doux', 'pop'), (1.8, D, 20, 1, .03, 'doux', 'pop'),
    (2.6, HAUT, 1, 1.1, .03, 'doux', 'flou'), (3.4, BAS, 12, 1, .03, 'doux', 'flou'), (4.33, M, 16, 1, .03, 'doux', 'pop'),
    (5.4, G, 9, 1, .03, 'doux', 'pop'), (6.2, D, 21, 1, .03, 'doux', 'pop'), (7.13, G, 4, 1, .03, 'doux', 'pop'),
    (7.87, M, 17, 1, .03, 'doux', 'flou'), (8.63, BAS, 15, 1, .05, 'doux', 'flou'),
    (8.8, PLEIN, 13, 1.5, .04, 'doux', 'pop'), (9.87, PLEIN, 11, 1.1, .05, 'doux', 'flou'),
    (10.8, PLEIN, 18, 1.2, .04, 'lumiere', 'pop'), (11.6, PLEIN, 6, 1, .08, 'doux', 'pop'),
    (12.4, PLEIN, 19, 1.15, .04, 'doux', 'flou'),
    (13.9, G, 8, 1, .05, 'doux', 'pop'), (14.03, M, 23, 1, .05, 'doux', 'pop'), (14.17, D, 1, 1, .05, 'doux', 'pop'),
    (14.33, PLEIN, 23, 1.2, .06, 'doux', 'flou'), (15.2, PLEIN, 8, 1.7, .04, 'doux', 'pop'),
    (16.17, PLEIN, 10, 1.3, .05, 'lumiere', 'pop'), (17.13, PLEIN, 21, 1.8, .04, 'doux', 'pop'),
    (18.07, PLEIN, 16, 1, .05, 'bleu', 'pop'), (19.0, PLEIN, 9, 1.5, .04, 'bleu', 'pop'),
    (19.8, PLEIN, 4, 1.1, .05, 'bleu', 'flou'), (20.0, PLEIN, 17, 1, .05, 'bleu', 'pop'),
    (20.73, PLEIN, 12, 1.2, .05, 'lumiere', 'pop'), (21.63, PLEIN, 13, 3.2, .05, 'violet', 'flou'),
    (22.4, BAS, 7, 1, .03, 'nuit', 'flou'), (22.8, PLEIN, 7, 1.1, .03, 'nuit', 'pop'),
    (24.3, PLEIN, 11, 1.4, .03, 'nuit', 'pop'), (25.2, PLEIN, 20, 1, .05, 'violet', 'pop'),
    (25.8, PLEIN, 15, 1.3, .05, 'violet', 'flou'), (26.0, PLEIN, 21, 2, .05, 'violet', 'pop'),
]
# Encarts : (début, fin, image, centre x, centre y, côté, teinte) : petit carré de l'image suivante
ENCARTS = [(11.2, 11.6, 6, 540, 540, 380, 'doux'), (15.6, 16.17, 10, 540, 560, 340, 'doux'),
           (17.8, 18.07, 16, 700, 640, 320, 'bleu')]
BOOM, ETINCELLES = (16.17, 17.13), (16.17, 18.07)
ECLAIRS = (8.8, 16.17, 20.73, FIN_IMAGE)  # éclairs doux
DEBUTS = [p[0] for p in PLANS]


def lisse(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


_images = {}


def charge(i):
    if i not in _images:
        im = Image.open(MEDIAS / f'edit{i}.jpg').convert('RGB')
        im.thumbnail((1600, 1600), Image.LANCZOS)
        _images[i] = im
    return _images[i]


def cadre(i, w, h, z, dv=0):
    """Cadre w×h dans l'image i, zoomé z fois, centré sur le visage autant que l'image le permet."""
    im = charge(i)
    bw = min(im.width, im.height * w / h) / z
    bh = bw * h / w
    u, v = VISAGES.get(i, (.5, .35))
    x0 = min(max(u * im.width - bw / 2, 0), im.width - bw)
    y0 = min(max((v + dv) * im.height - bh / 2, 0), im.height - bh)
    return np.asarray(im.resize((w, h), Image.BILINEAR, box=(x0, y0, x0 + bw, y0 + bh)), np.float32)


def flou(a, r):
    return np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32)


def flou_h(a, r):
    """Flou de mouvement horizontal (moyenne glissante sur 2r+1 pixels)."""
    r = int(r)
    if r < 1: return a
    c = np.cumsum(np.pad(a, ((0, 0), (r + 1, r), (0, 0)), mode='edge'), 1, dtype=np.float32)
    return (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)


def teinte(a, style):
    l = a.mean(2, keepdims=True) / 255
    if style == 'doux':  # délavé avec un léger halo, comme l'original
        return (a * .88 + flou(a, 16) * .2) * .92 + l * 255 * .08
    if style == 'lumiere':  # lumineux mais pas blanc
        return np.minimum(a * .8 + flou(a, 22) * .3 + 18, 238)
    if style == 'bleu':
        return a * .3 + (np.float32([15, 60, 80]) + l * np.float32([120, 200, 215])) * .7
    if style == 'violet':
        return a * .55 + (np.float32([35, 20, 60]) + l * np.float32([140, 105, 190])) * .45
    return a * .25 + (np.float32([5, 8, 20]) + l ** 1.4 * np.float32([60, 75, 130])) * .75  # nuit


def dessiner(img, plan, t):
    debut, (x0, y0, x1, y1), i, z, v, style, entree = plan
    d = t - debut
    z = z * (1 + v * d)
    if entree == 'pop': z *= 1 + .15 * (1 - lisse(d / .2))
    dv = -.04 if z > 2.5 else 0  # gros plan sur l'œil : un peu au-dessus du centre du visage
    a = teinte(cadre(i, x1 - x0, y1 - y0, z, dv), style)
    if entree == 'flou' and d < .25: a = flou_h(a, 60 * (1 - d / .25))
    img[y0:y1, x0:x1] = a


_yy, _xx = np.mgrid[0:T, 0:T].astype(np.float32)
_g = np.random.default_rng(6)
ETINC = [(_g.uniform(0, T), _g.uniform(0, T), _g.uniform(60, 200), _g.uniform(2, 6), _g.uniform(0, 6.3)) for _ in range(90)]


def etincelles(t):
    im = Image.new('RGBA', (T, T))
    d = ImageDraw.Draw(im)
    for x, y, v, r, ph in ETINC:
        px, py = (x + 30 * math.sin(t * 2 + ph)) % T, (y - v * t) % T
        d.ellipse((px - r, py - r, px + r, py + r), fill=(255, 170, 60, 230))
    return np.asarray(Image.alpha_composite(im.filter(ImageFilter.GaussianBlur(6)), im), np.float32)


def poser(img, rgba):
    a = rgba[..., 3:] / 255
    return img * (1 - a) + rgba[..., :3] * a


def _boom():
    f = ImageFont.truetype(POLICE_BOOM, 150)
    m = Image.new('L', (int(f.getlength('BOOM')) + 40, 200))
    ImageDraw.Draw(m).text((20, 100), 'BOOM', font=f, fill=255, anchor='lm')
    m = m.crop(m.getbbox())
    m = m.resize((int(m.width * .72), m.height), Image.LANCZOS)  # serif étroite, comme l'original
    a = np.zeros((T, T), np.float32)
    a[40:40 + m.height, 24:24 + m.width] = np.asarray(m, np.float32) / 255
    return a[..., None]


def _watermark():
    f = ImageFont.truetype(POLICE_WM, 34)
    m = Image.new('L', (int(f.getlength('@xefixx')) + 40, 70), 0)
    ImageDraw.Draw(m).text((20, 35), '@xefixx', font=f, fill=255, anchor='lm')
    net = np.asarray(m, np.float32) / 255
    ombre = np.asarray(m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    return np.dstack([np.repeat(net[..., None] * 255, 3, 2), np.maximum(net * .75, np.clip(ombre * 1.5, 0, 1) * .45) * 255])


BOOM_A, WATERMARK = _boom(), _watermark()


def rendu(n):
    t = min(n / FPS, FIN_IMAGE + 2.4)
    if t > FIN_IMAGE + 2.3: return bytes(T * T * 3)
    tp = min(t, FIN_IMAGE)  # après la fin, l'image se fige et s'éteint
    actifs = [p for p in PLANS if p[0] <= tp]
    k = max(j for j, p in enumerate(actifs) if p[1] == PLEIN) if any(p[1] == PLEIN for p in actifs) else 0
    img = np.zeros((T, T, 3), np.float32)
    for p in actifs[k:]:
        dessiner(img, p, tp)
    for debut, fin, i, cx, cy, c, style in ENCARTS:
        if debut <= tp < fin:
            img[cy - c // 2:cy + c // 2, cx - c // 2:cx + c // 2] = teinte(cadre(i, c, c, 1.2), style)
    if ETINCELLES[0] <= tp < ETINCELLES[1]: img = poser(img, etincelles(tp))
    if BOOM[0] <= tp < BOOM[1]: img = img * (1 - BOOM_A) + 12 * BOOM_A
    for e in ECLAIRS:
        if 0 <= tp - e < .15: img = img + 255 * .3 * (1 - (tp - e) / .15)
    img = img * (1 - lisse((t - FIN_IMAGE) / 2.3))  # fin au noir
    h, w = WATERMARK.shape[:2]
    img[24:24 + h, T - w - 24:T - 24] = poser(img[24:24 + h, T - w - 24:T - 24], WATERMARK)
    return np.clip(img, 0, 255).astype(np.uint8).tobytes()


assert DEBUTS == sorted(DEBUTS) and PLANS[0][0] == 0
assert all((MEDIAS / f'edit{p[2]}.jpg').exists() for p in PLANS), 'image manquante dans medias/'

if __name__ == '__main__':
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{T}x{T}', '-r', str(FPS), '-i', '-',
                           '-i', str(SON), '-map', '0:v', '-map', '1:a', '-af', f'atrim=0:{FIN_MUSIQUE},afade=t=out:st={FIN_MUSIQUE - 1:.2f}:d=1,apad',
                           '-c:v', 'libx264', '-crf', '19', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                           '-movflags', '+faststart', '-t', str(FIN), SORTIE], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for octets in pool.imap(rendu, range(int(FIN * FPS)), chunksize=6):
            ff.stdin.write(octets)
    ff.stdin.close()
    ff.wait()
    print('ok', SORTIE)
