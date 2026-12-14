"""Edit « meilleure » : copie de la réf. 13 (le mème « i wonder what's the best game oat 🧐 »), avec Eris, en carré.
Les concurrentes défilent une par seconde sous la légende verte « i wonder what's the best waifu oat 🧐 » ; sur la
dernière, « my name is » s'écrit en rouge mot par mot ; puis la réponse : Eris, titre doré comme une jaquette, et un
petit montage (bande au centre, écran coupé en deux, encart, fondus). Instants mesurés sur l'original.

    python3 monter_meilleure.py sortie.mp4

Médias dans medias/ (non versionné) : edit*.jpg, meilleure.mp3 (le son de la réf. 13) et, pour les concurrentes,
rivale1.jpg … rivale7.jpg (dans l'ordre d'apparition, la plus proche d'Eris en dernier). Sans ces images, chaque
concurrente est une carte avec son nom (NOMS_RIVALES).
"""
import math, subprocess, sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

MEDIAS = Path(__file__).parent / 'medias'
SON = MEDIAS / 'meilleure.mp3'
SORTIE = sys.argv[1] if len(sys.argv) > 1 else 'meilleure.mp4'
T, FPS = 1080, 30
FIN_IMAGE, FIN_MUSIQUE, FIN = 12.96, 13.6, 13.9
POLICE = '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'
POLICE_TITRE = '/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf'
POLICE_CARTE = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
EMOJI = '/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf'
POLICE_WM = '/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf'

LEGENDE = ("i wonder what's the best", 'waifu oat')
NOMS_RIVALES = ['ZERO TWO', 'MAKIMA', 'REM', 'MIKASA', 'MARIN', 'ROXY', 'SYLPHIETTE']
COULEURS_CARTES = [(200, 40, 90), (150, 20, 20), (60, 110, 200), (60, 70, 50), (230, 120, 160), (40, 60, 150), (90, 150, 90)]
# Instants (mesurés sur l'original) : une concurrente par seconde, la dernière plus longue
RIVALES_T = [0, 1.19, 2.19, 3.19, 4.19, 5.19, 6.19]
FIN_LEGENDE, MOTS_ROUGES = 6.9, [(6.9, 'my'), (7.1, 'my name'), (7.3, 'my name is')]
REPONSE = 7.59  # l'image d'Eris descend du haut et recouvre la dernière concurrente
# Montage de la réponse : (début, image d'Eris, zoom, vitesse du zoom, entrée)
MONTAGE = [(7.59, 6, 1.1, .03, 'haut'), (7.75, 23, 1, .04, None), (8.46, 18, 1.1, .04, 'bande'), (8.73, 18, 1.1, .04, None),
           (9.36, 11, 1.1, .04, 'moitie'), (9.6, 11, 1.1, .04, None), (10.43, 1, 1.2, .05, 'fondu'),
           (10.66, 20, 1.1, .04, None), (11.19, 15, 1.1, .05, None), (11.61, 17, 1.1, .04, None),
           (11.82, 21, 1.1, .04, 'bande_g'), (12.0, 21, 1.15, .04, None)]
TITRE_T = (7.75, 8.46)  # « ERIS » en lettres dorées, comme le logo d'une jaquette
ENCART = (11.0, 11.19, 15)  # petit carré de l'image suivante, en haut à droite
VISAGES = {1: (.71, .39), 6: (.50, .40), 11: (.53, .49), 15: (.62, .33), 17: (.52, .19), 18: (.46, .38), 20: (.42, .42),
           21: (.57, .50), 23: (.53, .36)}


def lisse(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def poser(img, rgba):
    a = rgba[..., 3:] / 255
    return img * (1 - a) + rgba[..., :3] * a


_images = {}


def charge(nom):
    if nom not in _images:
        im = Image.open(MEDIAS / nom).convert('RGB')
        im.thumbnail((1600, 1600), Image.LANCZOS)
        _images[nom] = im
    return _images[nom]


def cadre(im, z, centre=(.5, .4), w=T, h=T):
    bw = min(im.width, im.height * w / h) / z
    bh = bw * h / w
    x0 = min(max(centre[0] * im.width - bw / 2, 0), im.width - bw)
    y0 = min(max(centre[1] * im.height - bh / 2, 0), im.height - bh)
    return np.asarray(im.resize((w, h), Image.BILINEAR, box=(x0, y0, x0 + bw, y0 + bh)), np.float32)


def eris(i, z, w=T, h=T):
    return cadre(charge(f'edit{i}.jpg'), z, VISAGES.get(i, (.5, .35)), w, h)


def carte(k):
    """Concurrente sans image : une carte façon jaquette avec son nom (à remplacer par medias/rivale{k+1}.jpg)."""
    c = np.float32(COULEURS_CARTES[k])
    yy, xx = np.mgrid[0:T, 0:T].astype(np.float32) / T
    a = c * (.35 + .65 * (1 - yy))[..., None] + 30 * np.sin(xx * 20 + yy * 9)[..., None]
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    f = ImageFont.truetype(POLICE_CARTE, 150)
    nom = NOMS_RIVALES[k]
    while f.getlength(nom) > T * .85: f = ImageFont.truetype(POLICE_CARTE, f.size - 10)
    ImageDraw.Draw(im).text((T / 2, T * .78), nom, font=f, fill=(255, 255, 255), anchor='mm', stroke_width=4, stroke_fill=(0, 0, 0))
    return im


def rivale(k):
    f = MEDIAS / f'rivale{k + 1}.jpg'
    return charge(f.name) if f.exists() else _cartes.setdefault(k, carte(k))


_cartes = {}


def texte(lignes, taille, couleur, contour, ys, emoji_apres=None):
    """Texte façon TikTok : police étroite (resserrée), contour fin, centré, une ligne par y ; emoji en couleur au bout."""
    f = ImageFont.truetype(POLICE, taille)
    couche = Image.new('RGBA', (T, T))
    for ligne, y in zip(lignes, ys):
        l = Image.new('RGBA', (int(f.getlength(ligne)) + 40, taille + 40))
        ImageDraw.Draw(l).text((20, 20), ligne, font=f, fill=couleur, stroke_width=2, stroke_fill=contour)
        l = l.resize((int(l.width * .8), l.height), Image.LANCZOS)  # resserré, comme une police étroite
        x = (T - l.width) // 2 - (taille // 2 if emoji_apres and ligne == lignes[-1] else 0)
        couche.alpha_composite(l, (x, int(y - l.height / 2)))
        if emoji_apres and ligne == lignes[-1]:
            fe = ImageFont.truetype(EMOJI, 109)
            e = Image.new('RGBA', (140, 140))
            ImageDraw.Draw(e).text((10, 10), emoji_apres, font=fe, embedded_color=True)
            e = e.crop(e.getbbox()).resize((int(taille * .95),) * 2, Image.LANCZOS)
            couche.alpha_composite(e, (x + l.width, int(y - e.height / 2)))
    return np.asarray(couche, np.float32)


def titre():
    """« ERIS » en grandes capitales serif dorées, avec une lueur, et « BOREAS GREYRAT » dessous, très espacé."""
    couche = Image.new('L', (T, T))
    d = ImageDraw.Draw(couche)
    f = ImageFont.truetype(POLICE_TITRE, 150)
    d.text((T / 2, T * .16), 'E R I S', font=f, fill=255, anchor='mm')
    fp = ImageFont.truetype(POLICE_TITRE, 34)
    d.text((T / 2, T * .26), '  '.join('BOREAS GREYRAT'), font=fp, fill=230, anchor='mm')
    a = np.asarray(couche, np.float32) / 255
    lueur = np.asarray(couche.filter(ImageFilter.GaussianBlur(14)), np.float32) / 255
    yy = np.mgrid[0:T, 0:T][0].astype(np.float32) / T
    or_ = np.float32([250, 225, 160]) * (1 - (yy[..., None] - .1) * 1.5) + np.float32([200, 140, 50]) * (yy[..., None] - .1) * 1.5
    return a[..., None], lueur[..., None], np.clip(or_, 0, 255)


def _watermark():
    f = ImageFont.truetype(POLICE_WM, 34)
    m = Image.new('L', (int(f.getlength('@xefixx')) + 40, 70), 0)
    ImageDraw.Draw(m).text((20, 35), '@xefixx', font=f, fill=255, anchor='lm')
    net = np.asarray(m, np.float32) / 255
    ombre = np.asarray(m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    return np.dstack([np.repeat(net[..., None] * 255, 3, 2), np.maximum(net * .75, np.clip(ombre * 1.5, 0, 1) * .45) * 255])


VERT = texte(LEGENDE, 92, (30, 235, 30, 255), (0, 60, 0, 255), (T * .4, T * .57), '🧐')
ROUGES = [(t, texte([m], 86, (225, 15, 15, 255), (90, 0, 0, 255), [T * .5])) for t, m in MOTS_ROUGES]
TITRE_A, TITRE_LUEUR, TITRE_OR = titre()
WATERMARK = _watermark()


def plan_eris(k, t):
    debut, i, z, v, _ = MONTAGE[k]
    return eris(i, z * (1 + v * (t - debut)))


def scene(t):
    if t < REPONSE:  # concurrentes : petit recul à chaque arrivée puis avancée lente
        k = max(j for j, d in enumerate(RIVALES_T) if d <= t)
        d = t - RIVALES_T[k]
        img = cadre(rivale(k), 1.12 - .1 * lisse(d / .25) + .03 * d)
        if t < FIN_LEGENDE: return poser(img, VERT)
        return poser(img, [c for tm, c in ROUGES if tm <= t][-1])
    k = max(j for j, m in enumerate(MONTAGE) if m[0] <= t)
    debut, _, _, _, entree = MONTAGE[k]
    d = t - debut
    img = plan_eris(k, t)
    if entree == 'haut':  # descend du haut par-dessus la dernière concurrente
        y = int(T * lisse(d / .16))
        dessous = scene(REPONSE - .01)
        if y: dessous[:y] = img[T - y:]
        img = dessous
    elif entree == 'bande':  # l'image suivante dans une bande au centre
        avant = plan_eris(k - 1, t)
        avant[:, 360:720] = eris(MONTAGE[k][1], 1.2, 360, T)
        img = avant
    elif entree == 'bande_g':
        avant = plan_eris(k - 1, t)
        avant[:, :400] = eris(MONTAGE[k][1], 1.2, 400, T)
        img = avant
    elif entree == 'moitie':  # l'image suivante en haut, la précédente en bas
        avant = plan_eris(k - 1, t)
        avant[:540] = eris(MONTAGE[k][1], 1.1, T, 540)
        img = avant
    elif entree == 'fondu':  # passage par un voile doux (pas blanc)
        p = lisse(d / .23)
        img = plan_eris(k - 1, t) * (1 - p) + img * p
        img = img * .85 + 30 * math.sin(math.pi * p)
    if TITRE_T[0] <= t < TITRE_T[1]:
        p = lisse((t - TITRE_T[0]) / .2)
        img = img * (1 - TITRE_A * p) + TITRE_OR * TITRE_A * p + TITRE_LUEUR * np.float32([255, 170, 60]) * .45 * p
    if ENCART[0] <= t < ENCART[1]:
        img[90:390, 690:990] = eris(ENCART[2], 1.2, 300, 300)
    return img


def rendu(n):
    t = n / FPS
    if t >= FIN_IMAGE: return bytes(T * T * 3)
    img = scene(t)
    h, w = WATERMARK.shape[:2]
    img[24:24 + h, T - w - 24:T - 24] = poser(img[24:24 + h, T - w - 24:T - 24], WATERMARK)
    return np.clip(img, 0, 255).astype(np.uint8).tobytes()


assert len(RIVALES_T) == len(NOMS_RIVALES) == len(COULEURS_CARTES) and MONTAGE[0][0] == REPONSE
assert [m[0] for m in MONTAGE] == sorted(m[0] for m in MONTAGE) and all(m[4] is None or k for k, m in enumerate(MONTAGE[1:], 1))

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
