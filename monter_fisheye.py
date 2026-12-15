"""Edit « fisheye » : copie de la réf. 15 (edit de Gyro, JoJo), avec Eris, en carré. Très clair et délavé.
Ouverture : Eris en fish-eye dans un halo blanc, des cartes (d'autres images d'Eris) s'empilent au centre sur le rythme,
éclairs blancs, puis les cartes montent en spirale et la caméra plonge. Coupes rapides avec flou de zoom, pile de cartes
sur fond bleu flou (« xefixx » en haut), passages sombres et violets, gros plan sur l'œil, tourbillon, retour au
fish-eye, action avec éclats qui volent. Fin : fond gris où « xefixx » est répété en colonnes, un losange d'Eris
grandit en tournant. Instants mesurés sur l'original.

    python3 monter_fisheye.py sortie.mp4

Médias dans medias/ (non versionné) : edit*.jpg et fisheye.mp3, le son de la réf. 15.
"""
import math, subprocess, sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

MEDIAS = Path(__file__).parent / 'medias'
SON = MEDIAS / 'fisheye.mp3'
SORTIE = sys.argv[1] if len(sys.argv) > 1 else 'fisheye.mp4'
T, FPS = 1080, 30
FIN_IMAGE, FIN = 15.2, 15.4
POLICE = '/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf'
POLICE_WM = '/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf'
VISAGES = {1: (.71, .39), 4: (.54, .33), 6: (.50, .40), 7: (.36, .24), 8: (.54, .48), 9: (.33, .31),
           10: (.47, .37), 11: (.53, .49), 12: (.41, .22), 13: (.49, .37), 15: (.62, .33), 16: (.62, .30), 17: (.52, .19),
           18: (.46, .38), 19: (.34, .52), 20: (.42, .42), 21: (.57, .50), 23: (.53, .36)}

OUVERTURE = 13  # image de fond de l'ouverture, en fish-eye (revient à 9,4 s)
# Ouverture : cartes qui s'empilent au centre (début, image, angle, côté, décalage x, décalage y)
CARTES_1 = [(.12, 16, -12, 560, 20, 30), (.25, 23, 8, 620, -30, 0), (.5, 6, -20, 520, 40, 40), (.62, 4, 15, 600, -20, 60),
            (.75, 18, -5, 540, 10, 20), (.87, 21, 22, 580, 30, 50), (1.0, 11, -15, 560, -40, 30), (1.37, 12, 6, 620, 0, 40)]
SPIRALE = (2.1, 2.6)  # les cartes montent en spirale
PLONGEE = (2.6, 2.86)
# Plans plein écran : (début, image, zoom, vitesse du zoom, teinte, entrée)
PLANS = [(2.86, 1, 1.3, .08, 'chaud', 'zoom'), (3.33, 15, 1.2, .06, 'chaud', 'zoom'), (3.6, 19, 1.6, .05, 'chaud', 'zoom'),
         (4.17, 21, 2.6, .04, 'chaud', None), (4.6, 23, 1.4, .05, 'clair', 'blanc'), (5.1, 8, 1.8, .04, 'sombre', 'blanc'),
         (7.6, 9, 1.5, .04, 'violet', 'blanc'), (8.0, 12, 2.8, .04, 'violet', None), (8.7, 16, 1.6, .05, 'clair', 'blanc'),
         (9.0, 20, 1.3, .05, 'clair', 'zoom'), (9.2, 17, 1.3, .05, 'clair', 'tourbillon'), (9.4, OUVERTURE, 1, .03, 'fisheye', None),
         (9.8, 11, 1.2, .05, 'sombre', 'blanc'), (10.0, 4, 1.5, .05, 'sombre', None), (10.4, 2, 1.1, .05, 'clair', 'blanc'),
         (11.0, 18, 1.2, .06, 'clair', 'zoom'), (11.5, 1, 1.4, .08, 'chaud', 'zoom'), (11.9, 10, 1.6, .05, 'chaud', None),
         (12.6, 6, 1.3, .06, 'chaud', 'zoom')]
PILE = (5.83, 7.33, 13)  # pile de cartes sur fond bleu flou (début, fin, image du fond)
CARTES_2 = [(5.83, 3, -8, 520, -60, 80), (5.97, 16, 10, 500, 40, 60), (6.25, 21, -14, 540, -20, 120),
            (6.64, 23, 6, 520, 60, 90), (6.92, 10, -18, 560, 0, 140), (7.13, 19, 12, 540, -40, 110)]
ECLATS = (10.4, 11.5)
FIN_GRIS, LOSANGE = 13.4, (13.8, 15.0, 13)  # fond gris puis losange (début, fin de la croissance, image)
ECLAIRS = (1.25, 1.5, 2.0, 4.5, 5.0, 5.67, 7.5, 8.6, 9.6, 10.4, 13.4)  # éclairs blancs (le très clair plaît)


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


def cadre(i, z, w=T, h=T):
    im = charge(i)
    bw = min(im.width, im.height * w / h) / z
    bh = bw * h / w
    u, v = VISAGES.get(i, (.5, .35))
    x0 = min(max(u * im.width - bw / 2, 0), im.width - bw)
    y0 = min(max(v * im.height - bh / 2, 0), im.height - bh)
    return np.asarray(im.resize((w, h), Image.BILINEAR, box=(x0, y0, x0 + bw, y0 + bh)), np.float32)


def zoom(img, z):
    if z <= 1.001: return img
    c = T / z
    return np.asarray(Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize(
        (T, T), Image.BILINEAR, box=((T - c) / 2, (T - c) / 2, (T + c) / 2, (T + c) / 2)), np.float32)


def flou(a, r):
    return np.asarray(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32)


# ---------- Déformations : fish-eye et tourbillon (tables de correspondance calculées une fois) ----------
_yy, _xx = np.mgrid[0:T, 0:T].astype(np.float32)
_dx, _dy = (_xx - T / 2) / (T / 2), (_yy - T / 2) / (T / 2)
_r = np.hypot(_dx, _dy)


def _table(fx, fy):
    return (np.clip(fy * T / 2 + T / 2, 0, T - 1).astype(np.int32), np.clip(fx * T / 2 + T / 2, 0, T - 1).astype(np.int32))


_k = np.where(_r > 0, np.minimum(_r, 1.42) ** .55 / np.maximum(_r, 1e-6), 1) * .78  # le centre gonfle
FISHEYE = _table(_dx * _k, _dy * _k)
HALO = (np.clip((_r - .5) / .5, 0, 1) ** 1.5 * .85)[..., None]  # bord blanc et flou de l'ouverture


def fisheye(img):
    return img[FISHEYE] * (1 - HALO) + 245 * HALO


def tourbillon(img, force):
    a = force * np.clip(1 - _r, 0, 1) ** 2
    c, s = np.cos(a), np.sin(a)
    return img[_table(_dx * c - _dy * s, _dx * s + _dy * c)]


def flou_zoom(img, force):
    """Flou de zoom (moyenne de copies de plus en plus agrandies)."""
    return sum(zoom(img, 1 + force * k / 5) for k in range(6)) / 6


def teinte(a, style):
    l = a.mean(2, keepdims=True) / 255
    if style == 'chaud': return a * .7 + (np.float32([60, 25, 0]) + l * np.float32([230, 170, 110])) * .3
    if style == 'clair': return np.minimum(a * .85 + flou(a, 18) * .25 + 25, 250)
    if style == 'sombre': return a * .35 + (np.float32([5, 10, 30]) + l ** 1.3 * np.float32([80, 120, 200])) * .65
    if style == 'violet': return a * .45 + (np.float32([30, 5, 40]) + l ** 1.2 * np.float32([170, 90, 220])) * .55
    return a


def carte(img, i, angle, cote, cx, cy, alpha=1, ratio=1.25):
    """Carte (image d'Eris bordée de blanc), tournée, posée centrée en (cx, cy)."""
    c = Image.fromarray(cadre(i, 1.1, int(cote), int(cote * ratio)).astype(np.uint8))
    b = Image.new('RGBA', (c.width + 14, c.height + 14), (250, 250, 250, 255))
    b.paste(c, (7, 7))
    b = b.rotate(angle, Image.BILINEAR, expand=True)
    a = np.asarray(b, np.float32)
    h, w = a.shape[:2]
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w, T), min(y0 + h, T)
    if X0 >= X1 or Y0 >= Y1: return img
    p = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    m = p[..., 3:] / 255 * alpha
    img[Y0:Y1, X0:X1] = img[Y0:Y1, X0:X1] * (1 - m) + p[..., :3] * m
    return img


def pop(d):
    """Une carte arrive un peu plus grande puis se pose."""
    return 1 + .25 * (1 - lisse(d / .1))


# ---------- Textes ----------
def _texte_haut():
    f = ImageFont.truetype(POLICE, 90)
    m = Image.new('L', (T, 200))
    ImageDraw.Draw(m).text((T / 2, 100), 'xefixx', font=f, fill=255, anchor='mm')
    a = np.zeros((T, T), np.float32)
    a[40:240] = np.asarray(m, np.float32) / 255
    return a[..., None]


def _fond_gris():
    """Fond gris sombre, « xefixx » répété en colonnes (comme le pseudo de l'original)."""
    yy = np.mgrid[0:T, 0:T][0].astype(np.float32) / T
    im = Image.fromarray(np.repeat((60 - 30 * yy)[..., None], 3, 2).astype(np.uint8))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(POLICE, 64)
    for x in (170, 540, 910):
        for y in range(-20, T, 62):
            d.text((x, y), 'xefixx', font=f, fill=(78, 78, 78), anchor='mt')
    return np.asarray(im, np.float32)


def _watermark():
    f = ImageFont.truetype(POLICE_WM, 34)
    m = Image.new('L', (int(f.getlength('@xefixx')) + 40, 70), 0)
    ImageDraw.Draw(m).text((20, 35), '@xefixx', font=f, fill=255, anchor='lm')
    net = np.asarray(m, np.float32) / 255
    ombre = np.asarray(m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    return np.dstack([np.repeat(net[..., None] * 255, 3, 2), np.maximum(net * .75, np.clip(ombre * 1.5, 0, 1) * .45) * 255])


TEXTE_HAUT, FOND_GRIS, WATERMARK = _texte_haut(), _fond_gris(), _watermark()
_g = np.random.default_rng(2)
ECLATS_P = [(_g.uniform(0, 2 * math.pi), _g.uniform(300, 900), _g.uniform(20, 60), _g.uniform(0, 6.3)) for _ in range(40)]


def eclats(img, d):
    """Éclats sombres qui partent du centre en tournant."""
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    for a, v, r, ph in ECLATS_P:
        x, y = T / 2 + math.cos(a) * v * (d + .15), T / 2 + math.sin(a) * v * (d + .15)
        pts = [(x + r * math.cos(ph + d * 6 + k * 2.1), y + r * math.sin(ph + d * 6 + k * 2.1)) for k in range(3)]
        dr.polygon(pts, fill=(40, 30, 30))
    return np.asarray(im, np.float32)


# ---------- Scènes ----------
def ouverture(t):
    img = fisheye(zoom(cadre(OUVERTURE, 1.05), 1 + .03 * t))
    if t < SPIRALE[0]:
        for debut, i, a, c, x, y in CARTES_1:
            if debut <= t: img = carte(img, i, a, c * pop(t - debut), T / 2 + x, T / 2 + y)
        return img
    for debut, i, a, c, x, y in CARTES_1[:4]:  # pile de base, puis la spirale qui monte
        img = carte(img, i, a, c * .8, T / 2 + x, T / 2 + 120 + y)
    n = int(14 * lisse((t - SPIRALE[0]) / (SPIRALE[1] - SPIRALE[0])))
    for j in range(n):
        ang = j * .9 + 2 * t
        img = carte(img, CARTES_1[j % 8][1], math.degrees(ang) % 40 - 20, 230 - 9 * j,
                    T / 2 + math.cos(ang) * 170 * (1 - j / 16), 760 - j * 42)
    if t >= PLONGEE[0]:  # la caméra plonge : l'image descend et s'assombrit en haut
        p = lisse((t - PLONGEE[0]) / (PLONGEE[1] - PLONGEE[0]))
        img = np.roll(img, int(320 * p), axis=0)
        img[:int(320 * p)] = 40
        img = img * (1 - .4 * p)
    return img


def pile(t):
    img = teinte(flou(cadre(PILE[2], 1.3 + .05 * (t - PILE[0])), 10), 'sombre') * .6 + 90
    img = img * (1 - TEXTE_HAUT * .55) + 235 * TEXTE_HAUT * .55
    for debut, i, a, c, x, y in CARTES_2:
        if debut <= t: img = carte(img, i, a, c * pop(t - debut), T / 2 + x, T / 2 + y)
    if t >= PILE[1] - .17:  # une grande carte violette recouvre tout
        d = t - (PILE[1] - .17)
        img = carte(img, 9, 15, 820 * pop(d), T / 2, T / 2 + 60)
        img = img * .7 + np.float32([60, 20, 80]) * .3
    return img


def plein(k, t):
    debut, i, z, v, style, entree = PLANS[k]
    d = t - debut
    if style == 'fisheye': return fisheye(zoom(cadre(i, 1.05), 1 + v * d))
    img = teinte(cadre(i, z * (1 + v * d)), style)
    if entree == 'zoom' and d < .15: img = flou_zoom(img, .25 * (1 - d / .15))
    if entree == 'tourbillon': img = tourbillon(img, 5 * (1 - lisse(d / .2)))
    if ECLATS[0] <= t < ECLATS[1]: img = eclats(img, t - ECLATS[0])
    if i == 2 and entree == 'blanc': img = img * (1 - TEXTE_HAUT * .7) + 30 * TEXTE_HAUT * .7  # « xefixx » sur l'action
    return img


def fin(t):
    img = FOND_GRIS.copy()
    if t < LOSANGE[0]: return img * lisse((t - FIN_GRIS) / .2) + 200 * (1 - lisse((t - FIN_GRIS) / .2))
    p = lisse((t - LOSANGE[0]) / (LOSANGE[1] - LOSANGE[0]))
    if t >= LOSANGE[1]:  # dernier coup : le losange grandit d'un coup en penchant
        return carte(img, LOSANGE[2], 25, 760, T / 2, T / 2, ratio=1)
    c = 60 + 460 * p
    return carte(img, LOSANGE[2], 45 + 20 * p, c, T / 2, T / 2, ratio=1)


def scene(t):
    if t < PLANS[0][0]: return ouverture(t)
    if t >= FIN_GRIS: return fin(t)
    if PILE[0] <= t < PILE[1]: return pile(t)
    k = max(j for j, p in enumerate(PLANS) if p[0] <= t)
    return plein(k, t)


def rendu(n):
    t = n / FPS
    if t >= FIN_IMAGE: return bytes(T * T * 3)
    img = scene(t)
    for e in ECLAIRS:
        if 0 <= t - e < .15: img = img + (250 - img) * (1 - (t - e) / .15) * .85
    h, w = WATERMARK.shape[:2]
    a = WATERMARK[..., 3:] / 255
    img[24:24 + h, T - w - 24:T - 24] = img[24:24 + h, T - w - 24:T - 24] * (1 - a) + WATERMARK[..., :3] * a
    return np.clip(img, 0, 255).astype(np.uint8).tobytes()


assert [p[0] for p in PLANS] == sorted(p[0] for p in PLANS) and PLANS[0][0] == PLONGEE[1]
assert all((MEDIAS / f'edit{i}.jpg').exists() for i in {p[1] for p in PLANS} | {c[1] for c in CARTES_1 + CARTES_2}), 'image manquante'

if __name__ == '__main__':
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{T}x{T}', '-r', str(FPS), '-i', '-',
                           '-i', str(SON), '-map', '0:v', '-map', '1:a', '-af', f'atrim=0:{FIN_IMAGE},afade=t=out:st={FIN_IMAGE - .4:.2f}:d=0.4,apad',
                           '-c:v', 'libx264', '-crf', '19', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                           '-movflags', '+faststart', '-t', str(FIN), SORTIE], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for octets in pool.imap(rendu, range(int(FIN * FPS)), chunksize=6):
            ff.stdin.write(octets)
    ff.stdin.close()
    ff.wait()
    print('ok', SORTIE)
