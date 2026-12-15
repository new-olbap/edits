"""Edit « poubelle » : copie de la réf. 14 (le mème « which isekai is better than mushoku tensei »), avec Eris, en carré.
Eris sous la question « WHICH WAIFU IS BETTER THAN ERIS », noir, puis chaque concurrente avec son nom, puis
« … IS DEAD » avec une barre noire sur les yeux ; après chacune,
Eris rit et la carte de la concurrente tombe, avec « -1 », « -2 »… en rouge (l'original : Rudeus jette la jaquette
à la poubelle). Puis un montage rapide d'Eris. Coup de zoom sur chaque battement, flou de mouvement
aux coupes, secousse sur « -k ». Légendes rouges sur boîte noire, comme d'habitude. Instants mesurés
sur l'original.

    python3 monter_poubelle.py sortie.mp4

Médias dans medias/ (non versionné) : edit*.jpg, rivale*.jpg (celles de « meilleure ») et poubelle.mp3 (le son de la réf. 14).
"""
import bisect, math, subprocess, sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

MEDIAS = Path(__file__).parent / 'medias'
SON = MEDIAS / 'poubelle.mp3'
SORTIE = sys.argv[1] if len(sys.argv) > 1 else 'poubelle.mp4'
T, FPS = 1080, 30
FIN_IMAGE, FIN_MUSIQUE, FIN = 18.9, 18.9, 19.3
POLICE = '/usr/share/fonts/opentype/inter/Inter-BlackItalic.otf'
POLICE_WM = '/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf'

QUESTION = 'WHICH WAIFU IS BETTER THAN ERIS'
OUVERTURE = [(0, 13), (1.07, 16), (1.97, 23), (2.8, 21)]  # (début, image d'Eris) sous la question
NOIR = (3.7, 5.73)
RIRE = 10  # Eris qui rit : la scène où chaque concurrente est jetée
# Concurrentes : (fichier, nom, début, 2e plan, scène « jetée »), instants mesurés sur l'original
CONCURRENTES = [('rivale1.jpg', 'ZERO TWO', 5.73, 6.6, 7.43), ('rivale6.jpg', 'MAKIMA', 8.27, 8.73, 9.13),
                ('rivale2.jpg', 'REM', 9.77, 10.43, 10.87), ('rivale3.jpg', 'MARIN', 11.67, 12.1, 12.5),
                ('rivale7.jpg', 'ROXY', 13.4, 13.77, 14.2)]
FIN_CONCURRENTES = 15.07
# Barre noire sur les yeux au 2e plan, quand la légende dit « … IS DEAD » : (centre x, centre y, longueur, épaisseur,
# en fraction de la largeur de l'image ; angle en degrés), placée à la main pour chaque concurrente
BARRES = {'rivale1.jpg': (.455, .29, .44, .12, 85), 'rivale6.jpg': (.51, .265, .4, .08, 0), 'rivale2.jpg': (.5, .43, .42, .1, -3),
          'rivale3.jpg': (.49, .41, .42, .09, 4), 'rivale7.jpg': (.45, .305, .22, .06, 5)}
MONTAGE = [15.07, 15.5, 15.81, 16.23, 16.49, 16.95, 17.16, 17.79, 18.23]  # montage final, une coupe par battement
IMAGES_MONTAGE = [8, 18, 20, 11, 4, 6, 17, 1, 13]
# Battements du son (python3 monter_edit.py --battements medias/poubelle.mp3) : un coup de zoom sur chacun
BATTEMENTS = [.72, 1.88, 5.74, 6.8, 7.45, 8.08, 8.48, 9.22, 9.82, 10.4, 10.82, 11.22, 11.66, 12.1, 12.86, 13.33, 13.79,
              14.21, 14.61, 15.05, 15.81, 16.23, 16.49, 16.95, 17.16, 17.79, 18.23]
VISAGES = {1: (.71, .39), 4: (.54, .33), 6: (.50, .40), 8: (.54, .48), 10: (.47, .37), 11: (.53, .49), 13: (.49, .37),
           16: (.62, .30), 17: (.52, .19), 18: (.46, .38), 20: (.42, .42), 21: (.57, .50), 23: (.53, .36)}


def lisse(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def poser(img, rgba):
    a = rgba[..., 3:] / 255
    return img * (1 - a) + rgba[..., :3] * a


_images, _barrees = {}, {}


def charge(nom):
    if nom not in _images:
        im = Image.open(MEDIAS / nom).convert('RGB')
        im.thumbnail((1600, 1600), Image.LANCZOS)
        _images[nom] = im
    return _images[nom]


def barre(nom):
    """L'image avec une grosse barre noire sur les yeux."""
    im = charge(nom).copy()
    cx, cy, l, e, a = BARRES[nom]
    w = im.width
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    pts = [(cx * w + c * u * l * w / 2 - s * v * e * w / 2, cy * im.height + s * u * l * w / 2 + c * v * e * w / 2)
           for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    ImageDraw.Draw(im).polygon(pts, fill=(5, 5, 5))
    return im


def cadre(nom, z, centre=(.5, .4), w=T, h=T, barree=False):
    im = _barrees.setdefault(nom, barre(nom)) if barree else charge(nom)
    bw = min(im.width, im.height * w / h) / z
    bh = bw * h / w
    x0 = min(max(centre[0] * im.width - bw / 2, 0), im.width - bw)
    y0 = min(max(centre[1] * im.height - bh / 2, 0), im.height - bh)
    return np.asarray(im.resize((w, h), Image.BILINEAR, box=(x0, y0, x0 + bw, y0 + bh)), np.float32)


def eris(i, z):
    return cadre(f'edit{i}.jpg', z, VISAGES.get(i, (.5, .35)))


def boite(texte, taille=44):
    """Légende comme d'habitude : capitales italiques rouges dans une boîte noire, au centre."""
    f = ImageFont.truetype(POLICE, taille)
    k = taille / 34
    w, y = f.getlength(texte) + 6 * k, T * .515
    couche = Image.new('RGBA', (T, T))
    d = ImageDraw.Draw(couche)
    d.rectangle((T / 2 - w / 2 - 12 * k, y - 24 * k, T / 2 + w / 2 + 12 * k, y + 22 * k), fill=(10, 10, 10, 255))
    d.text((T / 2, y), texte, font=f, fill=(225, 18, 24, 255), anchor='mm')
    return np.asarray(couche, np.float32)


def moins(n):
    """« -n » en gros chiffres rouges avec une ombre sombre, comme l'original."""
    f = ImageFont.truetype(POLICE, 150)
    m = Image.new('L', (300, 220))
    ImageDraw.Draw(m).text((150, 110), f'-{n}', font=f, fill=255, anchor='mm')
    a = np.asarray(m, np.float32)[..., None] / 255
    ombre = np.asarray(m.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(14)), np.float32)[..., None] / 255
    return np.dstack([np.float32([225, 18, 24]) * a + 0 * (1 - a), np.maximum(a, ombre * .75) * 255])


def carte(nom):
    """Petite carte de la concurrente (comme la jaquette de l'original), bordée de blanc."""
    c = Image.fromarray(cadre(nom, 1, (.5, .35), 220, 300).astype(np.uint8))
    bord = Image.new('RGB', (232, 312), (245, 245, 245))
    bord.paste(c, (6, 6))
    return np.asarray(bord, np.float32)


def coller(img, rgba, cx, cy):
    """Pose une image RGBA centrée en (cx, cy), en coupant ce qui dépasse de l'écran."""
    h, w = rgba.shape[:2]
    x0, y0 = int(cx - w / 2), int(cy - h / 2)
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w, T), min(y0 + h, T)
    if X0 < X1 and Y0 < Y1:
        img[Y0:Y1, X0:X1] = poser(img[Y0:Y1, X0:X1], rgba[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0])
    return img


def jetee(k, d):
    """Eris rit ; la carte de la concurrente arrive, puis tombe en tournant ; « -k » apparaît en grossissant."""
    img = eris(RIRE, 1.05 + .03 * d)
    chute = 0 if d < .45 else 1400 * (d - .45) ** 2  # tombe dans la « poubelle » (le bas de l'écran)
    angle = 0 if d < .45 else -160 * (d - .45)
    c = Image.fromarray(CARTES[k].astype(np.uint8)).convert('RGBA').rotate(angle, Image.BILINEAR, expand=True)
    img = coller(img, np.asarray(c, np.float32), 226, 870 + chute + 300 * (1 - lisse(d / .12)))
    if d >= .3:
        m = Image.fromarray(MOINS[k].astype(np.uint8), 'RGBA')
        z = 1 + .8 * (1 - lisse((d - .3) / .12))  # « -k » arrive en gros puis se pose
        m = m.resize((int(m.width * z), int(m.height * z)), Image.BILINEAR)
        img = coller(img, np.asarray(m, np.float32), 480, 870)
    return img


def flou_h(a, r):
    """Flou de mouvement horizontal (moyenne glissante sur 2r+1 pixels)."""
    r = int(r)
    if r < 1: return a
    c = np.cumsum(np.pad(a, ((0, 0), (r + 1, r), (0, 0)), mode='edge'), 1, dtype=np.float32)
    return (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)


def dynamique(img, t):
    """Coup de zoom sur chaque battement, flou de mouvement juste après chaque coupe, secousse quand « -k » tombe."""
    b = BATTEMENTS[bisect.bisect_right(BATTEMENTS, t) - 1] if t >= BATTEMENTS[0] else -9
    z = 1 + .07 * math.exp(-(t - b) / .09)
    if z > 1.002:
        c = T / z
        img = np.asarray(Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize(
            (T, T), Image.BILINEAR, box=((T - c) / 2, (T - c) / 2, (T + c) / 2, (T + c) / 2)), np.float32)
    coupe = COUPES[bisect.bisect_right(COUPES, t) - 1]
    if t - coupe < .1: img = flou_h(img, 45 * (1 - (t - coupe) / .1))
    for c in CONCURRENTES:
        s = t - (c[4] + .3)
        if 0 <= s < .25: img = np.roll(img, int(18 * math.sin(s * 70) * (1 - s / .25)), axis=1)
    return img


def _watermark():
    f = ImageFont.truetype(POLICE_WM, 34)
    m = Image.new('L', (int(f.getlength('@xefixx')) + 40, 70), 0)
    ImageDraw.Draw(m).text((20, 35), '@xefixx', font=f, fill=255, anchor='lm')
    net = np.asarray(m, np.float32) / 255
    ombre = np.asarray(m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    return np.dstack([np.repeat(net[..., None] * 255, 3, 2), np.maximum(net * .75, np.clip(ombre * 1.5, 0, 1) * .45) * 255])


Q = boite(QUESTION)
NOMS = [boite(n) for _, n, _, _, _ in CONCURRENTES]
MORTS = [boite(f'{n} IS DEAD') for _, n, _, _, _ in CONCURRENTES]
CARTES = [carte(f) for f, _, _, _, _ in CONCURRENTES]
MOINS = [moins(k + 1) for k in range(len(CONCURRENTES))]
WATERMARK = _watermark()
COUPES = sorted([o[0] for o in OUVERTURE] + [NOIR[1]] + [x for c in CONCURRENTES for x in c[2:]] + MONTAGE)


def scene(t):
    if t < NOIR[0]:  # Eris sous la question, avancée lente
        debut, i = [o for o in OUVERTURE if o[0] <= t][-1]
        return poser(eris(i, 1.05 + .04 * (t - debut)), Q)
    if t < NOIR[1]: return np.zeros((T, T, 3), np.float32)
    if t < FIN_CONCURRENTES:
        k = max(j for j, c in enumerate(CONCURRENTES) if c[2] <= t)
        f, _, debut, plan_2, jete = CONCURRENTES[k]
        if t >= jete: return jetee(k, t - jete)
        if t < plan_2: return poser(cadre(f, 1.05 + .04 * (t - debut), (.5, .35)), NOMS[k])
        # 2e plan, plus près : « … IS DEAD » et la barre noire sur les yeux (yeux au-dessus de la légende)
        cx, cy = BARRES[f][:2]
        return poser(cadre(f, 1.5 + .05 * (t - plan_2), (cx, cy + .1), barree=True), MORTS[k])
    j = max(n for n, d in enumerate(MONTAGE) if d <= t)
    return eris(IMAGES_MONTAGE[j], 1.1 + .06 * (t - MONTAGE[j]))


def rendu(n):
    t = n / FPS
    if t >= FIN_IMAGE: return bytes(T * T * 3)
    img = dynamique(scene(t), t)
    h, w = WATERMARK.shape[:2]
    img[24:24 + h, T - w - 24:T - 24] = poser(img[24:24 + h, T - w - 24:T - 24], WATERMARK)
    return np.clip(img, 0, 255).astype(np.uint8).tobytes()


assert len(MONTAGE) == len(IMAGES_MONTAGE) and all(c[2] < c[3] < c[4] for c in CONCURRENTES)
assert all((MEDIAS / c[0]).exists() for c in CONCURRENTES), 'concurrente manquante dans medias/'

if __name__ == '__main__':
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{T}x{T}', '-r', str(FPS), '-i', '-',
                           '-i', str(SON), '-map', '0:v', '-map', '1:a', '-af', f'atrim=0:{FIN_MUSIQUE},afade=t=out:st={FIN_MUSIQUE - .5:.2f}:d=0.5,apad',
                           '-c:v', 'libx264', '-crf', '19', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                           '-movflags', '+faststart', '-t', str(FIN), SORTIE], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for octets in pool.imap(rendu, range(int(FIN * FPS)), chunksize=6):
            ff.stdin.write(octets)
    ff.stdin.close()
    ff.wait()
    print('ok', SORTIE)
