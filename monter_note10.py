"""Edit « note10 » : copie de la réf. 17 (le mème « As a piece of fiction, what would you rate yourself? »
puis « What a 10/10 actually looks like »), avec Eris, en carré.
1re partie : les rivales défilent sous la question, Eris les juge dans la vignette en haut à gauche, avec les
sous-titres « yup you all look like sh*t », « ahahaha », « yeah bro you're a 10 bro »… puis « but you're a 10? » :
une image d'Eris arrive en petit et grandit jusqu'à tout l'écran. 2e partie : une image d'Eris toutes les 0,3 s
sous « WHAT A 10/10 ACTUALLY LOOKS LIKE ». Textes rouges sur boîte noire, comme d'habitude. Instants mesurés
sur l'original.

    python3 monter_note10.py sortie.mp4

Médias dans medias/ (non versionné) : edit*.jpg, rivale*.jpg (celles de « meilleure ») et note10.mp3 (le son de la réf. 17).
"""
import bisect, subprocess, sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

MEDIAS = Path(__file__).parent / 'medias'
SON = MEDIAS / 'note10.mp3'
SORTIE = sys.argv[1] if len(sys.argv) > 1 else 'note10.mp4'
T, FPS = 1080, 30
FIN_IMAGE, FIN_MUSIQUE, FIN = 15.85, 16.4, 16.4
POLICE = '/usr/share/fonts/opentype/inter/Inter-BlackItalic.otf'
POLICE_WM = '/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf'

VISAGES = {'edit1.jpg': (.71, .39), 'edit2.jpg': (.5, .2), 'edit3.jpg': (.55, .14), 'edit4.jpg': (.54, .33),
           'edit6.jpg': (.50, .40), 'edit7.jpg': (.36, .24), 'edit8.jpg': (.54, .48), 'edit9.jpg': (.33, .31),
           'edit10.jpg': (.47, .37), 'edit11.jpg': (.53, .49), 'edit12.jpg': (.41, .22), 'edit13.jpg': (.49, .37),
           'edit14.jpg': (.42, .28), 'edit15.jpg': (.62, .33), 'edit16.jpg': (.62, .30), 'edit17.jpg': (.52, .19),
           'edit18.jpg': (.46, .38), 'edit19.jpg': (.34, .52), 'edit20.jpg': (.42, .42), 'edit21.jpg': (.57, .50),
           'edit23.jpg': (.53, .36), 'rivale1.jpg': (.455, .29), 'rivale2.jpg': (.5, .42), 'rivale3.jpg': (.49, .375),
           'rivale4.jpg': (.53, .4), 'rivale5.jpg': (.55, .3), 'rivale6.jpg': (.51, .265)}

# 1re partie : les rivales sous la question (début, image), et Eris qui juge en vignette (début, image)
RIVALES = [(0, 'rivale1.jpg'), (.5, 'rivale5.jpg'), (.8, 'rivale4.jpg'), (1.25, 'rivale6.jpg'), (2.5, 'rivale3.jpg'),
           (3.33, 'rivale2.jpg')]
JUGE = [(0, 'edit21.jpg'), (1.25, 'edit16.jpg'), (3.33, 'edit13.jpg'), (4.25, 'edit10.jpg'), (5.0, 'edit18.jpg')]
SOUS_TITRES = [(1.25, 'YUP YOU'), (1.5, 'YUP YOU ALL LOOK'), (1.75, 'YUP YOU ALL LOOK LIKE SH*T'), (2.0, None),
               (2.25, 'YOU LOOK LIKE SH*T'), (2.5, None), (4.25, 'AHAHAHA'), (4.9, None), (5.1, "YEAH BRO YOU'RE A"),
               (5.4, "YEAH BRO YOU'RE A 10"), (5.65, "YEAH BRO YOU'RE A 10 BRO"), (6.0, "YOU'RE THE MOST"),
               (6.25, "YOU'RE THE MOST OVERRATED PIECE OF"), (6.5, "YOU'RE THE MOST OVERRATED PIECE OF FICTION EVER"),
               (6.75, "BUT YOU'RE A 10?"), (8.0, None)]
DIX = 'edit20.jpg', 6.83, 7.75  # « but you're a 10? » : l'image arrive en petit, puis grandit jusqu'à tout l'écran
# 2e partie : une image d'Eris par coupe (mesurées sur l'original)
COUPES = [8, 8.33, 8.6, 8.93, 9.27, 9.53, 9.87, 10.13, 10.47, 10.8, 11.1, 11.4, 11.7, 12, 12.33, 12.6, 12.93, 13.23,
          13.53, 13.87, 14.17, 14.47, 14.73, 15.07, 15.4]
IMAGES = [20, 9, 15, 13, 2, 18, 10, 23, 6, 1, 21, 4, 11, 17, 8, 3, 16, 12, 19, 14, 7, 15, 13, 21, 18]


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


def cadre(nom, z, w=T, h=T, bas=.1):
    """Recadrage centré sur le visage (un peu plus bas, pour laisser le visage au-dessus des textes)."""
    im = charge(nom)
    cx, cy = VISAGES.get(nom, (.5, .35))
    bw = min(im.width, im.height * w / h) / z
    bh = bw * h / w
    x0 = min(max(cx * im.width - bw / 2, 0), im.width - bw)
    y0 = min(max((cy + bas) * im.height - bh / 2, 0), im.height - bh)
    return np.asarray(im.resize((w, h), Image.BILINEAR, box=(x0, y0, x0 + bw, y0 + bh)), np.float32)


def boite(texte, taille, y):
    """Texte comme d'habitude : capitales italiques rouges dans une boîte noire."""
    f = ImageFont.truetype(POLICE, taille)
    k = taille / 34
    w = f.getlength(texte) + 6 * k
    couche = Image.new('RGBA', (T, T))
    d = ImageDraw.Draw(couche)
    d.rectangle((T / 2 - w / 2 - 12 * k, y - 24 * k, T / 2 + w / 2 + 12 * k, y + 22 * k), fill=(10, 10, 10, 255))
    d.text((T / 2, y), texte, font=f, fill=(225, 18, 24, 255), anchor='mm')
    return np.asarray(couche, np.float32)


def flou_h(a, r):
    """Flou de mouvement horizontal (moyenne glissante sur 2r+1 pixels)."""
    r = int(r)
    if r < 1: return a
    c = np.cumsum(np.pad(a, ((0, 0), (r + 1, r), (0, 0)), mode='edge'), 1, dtype=np.float32)
    return (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)


def _watermark():
    f = ImageFont.truetype(POLICE_WM, 34)
    m = Image.new('L', (int(f.getlength('@xefixx')) + 40, 70), 0)
    ImageDraw.Draw(m).text((20, 35), '@xefixx', font=f, fill=255, anchor='lm')
    net = np.asarray(m, np.float32) / 255
    ombre = np.asarray(m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    return np.dstack([np.repeat(net[..., None] * 255, 3, 2), np.maximum(net * .75, np.clip(ombre * 1.5, 0, 1) * .45) * 255])


QUESTION = np.maximum(boite('"AS A PIECE OF FICTION, WHAT', 38, T * .76), boite('WOULD YOU RATE YOURSELF?"', 38, T * .76 + 58))
LEGENDES = {s: boite(s, 30, T * .76 + 130) for _, s in SOUS_TITRES if s}
TITRE = boite('WHAT A 10/10 ACTUALLY LOOKS LIKE', 44, T * .8)
WATERMARK = _watermark()
VIGNETTE = 260  # Eris qui juge, en haut à gauche


def courant(liste, t):
    j = bisect.bisect_right([x[0] for x in liste], t) - 1
    return (j, liste[j]) if j >= 0 else (j, None)


def premiere_partie(t):
    j, (debut, nom) = courant(RIVALES, t)
    img = cadre(nom, 1.05 + .03 * (t - debut))
    if t - debut < .12: img = flou_h(img, 40 * (1 - (t - debut) / .12))
    _, (_, juge) = courant(JUGE, t)
    v = cadre(juge, 1.15, VIGNETTE, VIGNETTE, bas=0)
    img[18:18 + VIGNETTE + 8, 18:18 + VIGNETTE + 8] = 10
    img[22:22 + VIGNETTE, 22:22 + VIGNETTE] = v
    nom, d0, d1 = DIX
    if t >= d0:  # l'image d'Eris arrive en petit, en bas à droite, puis grandit jusqu'à tout l'écran
        p = lisse((t - d0) / (d1 - d0))
        a = int(T * (.5 + .5 * p))
        x0, y0 = int((T - a) * (.75 - .25 * p)), int((T - a) * (.62 - .12 * p))
        img[y0:y0 + a, x0:x0 + a] = cadre(nom, 1.05, a, a, bas=0)
    img = poser(img, QUESTION)
    s = courant(SOUS_TITRES, t)[1]
    if s and s[1]: img = poser(img, LEGENDES[s[1]])
    return img


def seconde_partie(t):
    j = bisect.bisect_right(COUPES, t) - 1
    d = t - COUPES[j]
    img = cadre(f'edit{IMAGES[j]}.jpg', 1.04 + .03 * d)
    if d < .1: img = flou_h(img, 45 * (1 - d / .1))
    return poser(img, TITRE)


def rendu(n):
    t = n / FPS
    if t >= FIN_IMAGE: return bytes(T * T * 3)
    img = premiere_partie(t) if t < COUPES[0] else seconde_partie(t)
    h, w = WATERMARK.shape[:2]
    img[24:24 + h, T - w - 24:T - 24] = poser(img[24:24 + h, T - w - 24:T - 24], WATERMARK)
    return np.clip(img, 0, 255).astype(np.uint8).tobytes()


assert len(COUPES) == len(IMAGES)
assert all((MEDIAS / n).exists() for n in [r[1] for r in RIVALES] + [f'edit{i}.jpg' for i in IMAGES]), 'image manquante dans medias/'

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
