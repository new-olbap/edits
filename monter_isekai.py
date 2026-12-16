"""Edit « isekai » : copie de la réf. 16 (edit à paroles « me and my bro… ching that isekai slay »), avec Eris, en carré.
Une image par bout de phrase, les paroles s'écrivent mot à mot dans la légende (rouge sur boîte noire, comme
d'habitude), un compteur « -3, -4… -24 » pendant « so- … soloed » : des personnages d'autres œuvres défilent de plus en
plus vite, puis Eris « soloed »,
une petite image qui apparaît au centre avant de prendre tout l'écran, un passage tout blanc, et la fin en blanc
puis noir. Instants mesurés sur l'original.

    python3 monter_isekai.py sortie.mp4

Médias dans medias/ (non versionné) : edit*.jpg, autre1…13.jpg (personnages d'autres œuvres) et isekai.mp3 (le son de la réf. 16).
"""
import bisect, subprocess, sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

MEDIAS = Path(__file__).parent / 'medias'
SON = MEDIAS / 'isekai.mp3'
SORTIE = sys.argv[1] if len(sys.argv) > 1 else 'isekai.mp4'
T, FPS = 1080, 30
FIN_IMAGE, FIN_MUSIQUE, FIN = 22.55, 22.45, 22.9
POLICE = '/usr/share/fonts/opentype/inter/Inter-BlackItalic.otf'
POLICE_WM = '/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf'

VISAGES = {1: (.71, .39), 2: (.5, .2), 3: (.55, .14), 4: (.54, .33), 6: (.50, .40), 7: (.36, .24), 8: (.54, .48),
           9: (.33, .31), 10: (.47, .37), 11: (.53, .49), 12: (.41, .22), 13: (.49, .37), 14: (.42, .28), 15: (.62, .33),
           16: (.62, .30), 17: (.52, .19), 18: (.46, .38), 19: (.34, .52), 20: (.42, .42), 21: (.57, .50), 23: (.53, .36),
           'autre1': (.5, .35), 'autre2': (.55, .35), 'autre3': (.5, .43), 'autre4': (.55, .4), 'autre5': (.42, .3),
           'autre6': (.5, .4), 'autre7': (.55, .22), 'autre8': (.33, .22), 'autre9': (.45, .25), 'autre10': (.5, .4),
           'autre11': (.6, .4), 'autre12': (.55, .55), 'autre13': (.4, .2)}
# Personnages d'autres œuvres (envoyés par l'utilisateur) : ce sont eux qui se font « soloed » pendant le compteur
AUTRES = [f'autre{n}' for n in range(1, 14)]

# Plans : (début, image, mouvement) ; z = lente avancée sur le visage, p = travelling latéral, b = délavé blanc
PLANS = [(0, 9, 'z'), (.63, 16, 'z'), (1.37, 2, 'z'), (1.88, 23, 'p'), (2.63, 18, 'z'), (3.23, 14, 'b'),
         (4.5, 10, 'z'), (5.7, 15, 'z'), (6.27, 13, 'z'), (6.8, 21, 'z'),
         (7.52, AUTRES[0], 'z'), (7.9, AUTRES[1], 'z'), (8.1, AUTRES[2], 'z'), (8.4, 20, 'z'),  # le compteur commence
         (9.25, AUTRES[3], 'z'), (9.7, AUTRES[4], 'z'), (10.2, AUTRES[5], 'z'), (10.75, AUTRES[6], 'z')]
CLIGNOTE = [11.2, 11.35, 11.5, 11.63, 11.77, 11.9, 12.05, 12.2, 12.35, 12.52, 12.65, 12.8, 12.92]  # coupes très rapides
PLANS += [(d, AUTRES[(7 + k) % len(AUTRES)], 'z') for k, d in enumerate(CLIGNOTE)]
PLANS += [(13.07, 23, 'z'), (13.55, 6, 'p'), (15.05, 3, 'b'), (15.74, 14, 'b'), (16.34, 8, 'b'), (16.6, 20, 'p'),
          (18.8, 17, 'p'), (19.5, 1, 'z'), (19.9, 4, 'p'), (20.34, 12, 'p'), (21.07, 21, 'z'), (21.5, 20, 'z')]
PLANS.sort()
ENCARTS = [14.85, 18.6]  # la petite image du plan suivant apparaît au centre, puis prend tout l'écran
FLASH = (1.13, 1.37)  # flash blanc
BLANC_FIN = 22.3  # tout part au blanc, puis noir à FIN_IMAGE

PAROLES = [(0, 'ME AND MY-'), (.67, 'ME AND MY BRO..'), (1.0, 'SHOOT THE-'), (1.33, 'SHOOT THE OPS-'),
           (1.5, 'SHOOT THE OPS LIKE-'), (2.0, 'SHOOT THE OPS LIKE FO-'), (2.5, 'SHOOT THE OPS LIKE FOES..'),
           (3.17, 'LET-'), (3.5, 'LET EM-'), (3.67, 'LET EM KNOW..'), (4.45, '(HEY!)'), (5.0, 'THAT-'),
           (5.17, "THAT I'M ON-"), (5.33, "THAT I'M ON A-"), (5.67, "THAT I'M ON A ROLL.."), (6.3, '(HEY!)'),
           (6.83, "BEST MEDIATALK'S??"), (7.5, None), (8.63, "HE'S-"), (8.83, "HE'S GETTING-"), (9.3, 'SO-'),
           (13.07, 'SOLOED'), (13.5, 'CHING-'), (13.83, 'CHING THAT-'), (14.0, 'CHING THAT MEDIATALK-'),
           (14.5, 'CHING THAT MEDIATALK SLAY'), (14.85, None), (17.67, 'MEDIATALK-'), (18.33, 'MEDIATALK SLAY'), (18.75, None),
           (18.83, 'GOT-'), (19.33, 'GOT SOLOED..'), (19.83, 'GOT-'), (20.33, 'GOT SOLOED'), (20.67, None),
           (21.0, 'CHING-'), (21.17, 'CHING THAT-'), (21.5, 'CHING THAT MEDIATALK-'), (21.83, 'CHING THAT MEDIATALK SLAY'),
           (22.3, None)]
# Compteur sous la légende : (instant, n) ; il disparaît entre « -6 » et « so- », et après « soloed »
COMPTEUR = [(7.52, 3), (7.67, 4), (7.87, 5), (8.1, 6), (8.43, None), (9.25, 7), (9.7, 8), (10.2, 10), (10.75, 11)]
COMPTEUR += [(d, 12 + k) for k, d in enumerate(CLIGNOTE)] + [(13.5, None)]


def lisse(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def poser(img, rgba):
    a = rgba[..., 3:] / 255
    return img * (1 - a) + rgba[..., :3] * a


_images = {}


def nom_fichier(i):
    return f'edit{i}.jpg' if isinstance(i, int) else f'{i}.jpg'


def charge(i):
    if i not in _images:
        im = Image.open(MEDIAS / nom_fichier(i)).convert('RGB')
        im.thumbnail((1600, 1600), Image.LANCZOS)
        _images[i] = im
    return _images[i]


def cadre(i, z, centre, w=T, h=T):
    im = charge(i)
    bw = min(im.width, im.height * w / h) / z
    bh = bw * h / w
    x0 = min(max(centre[0] * im.width - bw / 2, 0), im.width - bw)
    y0 = min(max(centre[1] * im.height - bh / 2, 0), im.height - bh)
    return np.asarray(im.resize((w, h), Image.BILINEAR, box=(x0, y0, x0 + bw, y0 + bh)), np.float32)


def plan(k, d, w=T, h=T):
    """Le plan k, d secondes après son début : avancée lente, travelling ou délavé blanc."""
    _, i, mvt = PLANS[k]
    cx, cy = VISAGES.get(i, (.5, .35))
    cy += .1  # visage un peu au-dessus de la légende
    if mvt == 'p':
        img = cadre(i, 1.3, (cx - .07 + .09 * d, cy), w, h)
    else:
        img = cadre(i, 1.04 + .035 * d, (cx, cy), w, h)
    if mvt == 'b': img = img + (255 - img) * .5
    return img


def boite(texte, taille=40, y=T * .6):
    """Légende comme d'habitude : capitales italiques rouges dans une boîte noire."""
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


LEGENDES = {texte: boite(texte) for _, texte in PAROLES if texte}
CHIFFRES = {n: boite(f"-{n}", 34, T * .6 + 62) for _, n in COMPTEUR if n}
WATERMARK = _watermark()
DEBUTS = [p[0] for p in PLANS]


def courant(liste, t):
    j = bisect.bisect_right([x[0] for x in liste], t) - 1
    return liste[j][1] if j >= 0 else None


def scene(t):
    k = bisect.bisect_right(DEBUTS, t) - 1
    img = plan(k, t - DEBUTS[k])
    if k + 1 < len(DEBUTS) and any(DEBUTS[k] < e <= t for e in ENCARTS):  # petite image du plan suivant, au centre
        a = int(T * .56)
        x0 = (T - a) // 2
        img[x0 - 6:x0 + a + 6, x0 - 6:x0 + a + 6] = 10
        img[x0:x0 + a, x0:x0 + a] = plan(k + 1, 0, a, a)
    if t - DEBUTS[k] < .1: img = flou_h(img, 45 * (1 - (t - DEBUTS[k]) / .1))
    if FLASH[0] <= t < FLASH[1]: img = img + (255 - img) * (1 - lisse((t - FLASH[0]) / (FLASH[1] - FLASH[0])))
    if t >= BLANC_FIN: img = img + (255 - img) * lisse((t - BLANC_FIN) / (FIN_IMAGE - BLANC_FIN - .05))
    texte = courant(PAROLES, t)
    if texte: img = poser(img, LEGENDES[texte])
    n = courant(COMPTEUR, t)
    if n: img = poser(img, CHIFFRES[n])
    return img


def rendu(n):
    t = n / FPS
    if t >= FIN_IMAGE: return bytes(T * T * 3)
    img = scene(t)
    h, w = WATERMARK.shape[:2]
    img[24:24 + h, T - w - 24:T - 24] = poser(img[24:24 + h, T - w - 24:T - 24], WATERMARK)
    return np.clip(img, 0, 255).astype(np.uint8).tobytes()


assert all(PLANS[j][0] < PLANS[j + 1][0] for j in range(len(PLANS) - 1))
assert all((MEDIAS / nom_fichier(p[1])).exists() for p in PLANS), 'image manquante dans medias/'

if __name__ == '__main__':
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{T}x{T}', '-r', str(FPS), '-i', '-',
                           '-i', str(SON), '-map', '0:v', '-map', '1:a', '-af', f'atrim=0:{FIN_MUSIQUE},afade=t=out:st={FIN_MUSIQUE - .3:.2f}:d=0.3,apad',
                           '-c:v', 'libx264', '-crf', '19', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                           '-movflags', '+faststart', '-t', str(FIN), SORTIE], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for octets in pool.imap(rendu, range(int(FIN * FPS)), chunksize=6):
            ff.stdin.write(octets)
    ff.stdin.close()
    ff.wait()
    print('ok', SORTIE)
