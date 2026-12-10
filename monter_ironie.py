"""Edit « ironie » : copie de la réf. 9 (« WORST WIFE » / « SHE IS THE BEST »). Illustrations délavées qui se coupent
par traînées de flou, petite légende dans une boîte noire : la critique en blanc, la vérité en rouge, puis rafale,
« JUST UNDERSTANDS ERIS » qui grandit en 3D. Après le drop (10,36 s) : couleurs vives, une image tous les 2 temps,
plan large puis gros plan, coup de zoom sur chaque battement, fin au blanc puis au noir.

    python3 monter_ironie.py sortie.mp4

Médias dans medias/ (non versionné) : edit1.jpg, edit2.jpg… (autant qu'on veut) et ironie.mp3, le son de la réf. 9 :
    ffmpeg -i export.mov -vn -t 21.6 medias/ironie.mp3
"""
import bisect, math, subprocess, sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

MEDIAS = Path(__file__).parent / 'medias'
SON = MEDIAS / 'ironie.mp3'
SORTIE = sys.argv[1] if len(sys.argv) > 1 else 'ironie.mp4'
T, FPS = 1080, 30
BLANC, NOIR, FIN_MUSIQUE, FIN = 20.8, 20.9, 21.2, 21.6
POLICE = '/usr/share/fonts/opentype/inter/Inter-BlackItalic.otf'
POLICE_WM = '/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf'
BLANC_TXT, ROUGE_TXT = (255, 255, 255), (225, 18, 24)

# Coupes mesurées : (début, durée de la traînée). 1re partie : illustrations délavées.
COUPES_1 = [(0, 0), (.2, .23), (.5, .1), (.67, .26), (1.0, .1), (1.2, .1), (1.4, .13), (1.67, .1), (1.87, .1), (2.0, .23),
            (2.7, .1), (2.87, .1), (3.03, .1), (3.2, .13), (3.4, .13), (3.57, .13), (3.77, .1), (3.9, .13), (4.07, .1),
            (4.2, .23), (4.47, .1), (4.6, .23), (5.27, .13), (5.47, .1), (5.6, .1), (5.77, .1), (5.97, .13), (6.17, .1),
            (6.37, .1), (6.5, .13), (6.7, .13), (6.9, .13), (7.07, .1), (7.2, .13),
            # rafale : une image tous les 0,1 s
            (7.3, .1), (7.4, .1), (7.5, .1), (7.6, .1), (7.9, .1), (8.0, .1), (8.1, .1), (8.2, .1), (8.3, .13), (8.5, .1),
            (8.6, .1), (8.7, .1), (8.8, .1), (8.9, .1), (9.0, .1), (9.1, .1), (9.2, .1),
            (9.3, .07), (9.5, .13), (9.8, .13)]  # fin : reprises des images du début, « JUST UNDERSTANDS ERIS »
# 2e partie, après le drop : battements tous les 1/3 s, une image tous les 2 temps (plan large, puis gros plan)
TEMPS, DROP = 1 / 3, 10.36
COUPES_2 = [(round(DROP + 2 * k * TEMPS, 2), .25 if k == 0 else .1) for k in range(16)]
ENCARTS = [(15.52, .17), (18.19, .17)]  # l'image suivante apparaît d'abord dans un rectangle au centre

# Images : la 1re partie tourne sur edit1 … edit24, les dernières reprennent celles du début (comme l'original).
ORDRE = sorted(int(p.stem[4:]) for p in MEDIAS.glob('edit*.jpg'))  # toutes les images edit*.jpg présentes
IMAGES_1 = [ORDRE[k % len(ORDRE)] for k in range(len(COUPES_1) - 3)]
IMAGES_1[41] = IMAGES_1[0]  # à 8,2 s, l'image d'ouverture revient
IMAGES_1 += [IMAGES_1[0], IMAGES_1[19], IMAGES_1[1]]
IMAGES_2 = [ORDRE[-1 - k % len(ORDRE)] for k in range(len(COUPES_2))]

LEGENDES = [(0, 'WORST WIFE', BLANC_TXT), (2.0, 'SHE IS THE BEST', ROUGE_TXT), (2.7, 'SHE ABANDONED RUDEUS', BLANC_TXT),
            (4.6, 'JUST READ THE NOVEL', ROUGE_TXT), (5.27, "RUDEUS DIDN'T DESERVE IT", BLANC_TXT), (9.3, None, None)]
GEANT = (9.3, 10.4)  # « JUST UNDERSTANDS ERIS » : petit, puis grandit en 3D à partir de 9,85 s

PLANS = [(d, l, IMAGES_1[k], '1') for k, (d, l) in enumerate(COUPES_1)] + [(d, l, IMAGES_2[k], '2') for k, (d, l) in enumerate(COUPES_2)]
DEBUTS = [p[0] for p in PLANS]


def lisse(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


_cache, S = {}, 1600  # sources gardées en 1600 px pour les gros plans


def source(i):
    if i not in _cache:
        im = Image.open(MEDIAS / f'edit{i}.jpg').convert('RGB')
        w, h = im.size
        c = min(w, h)
        x0, y0 = (w - c) / 2, min(max(.4 * h - c / 2, 0), h - c)  # carré, un peu vers le haut (visages)
        _cache[i] = im.crop((round(x0), round(y0), round(x0 + c), round(y0 + c))).resize((S, S), Image.LANCZOS)
    return _cache[i]


def couleur(a, style):
    if style == '1':  # un peu délavé, les blancs bavent légèrement
        a = a * .93 + 12
        petit = np.clip((a[::4, ::4] - 190) / 65, 0, 1) * 255
        b = Image.fromarray(petit.astype(np.uint8)).filter(ImageFilter.GaussianBlur(10)).resize((T, T), Image.BILINEAR)
        return a + np.asarray(b, np.float32) * .2
    lum = a.mean(2, keepdims=True)  # après le drop : couleurs vives et contrastées
    return (lum + (a - lum) * 1.25 - 128) * 1.08 + 128


def boite(img, texte, coul):
    pil = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(pil)
    f = ImageFont.truetype(POLICE, 34)
    w, y = f.getlength(texte) + 6, T * .515
    d.rectangle((T / 2 - w / 2 - 12, y - 24, T / 2 + w / 2 + 12, y + 22), fill=(10, 10, 10))
    d.text((T / 2, y), texte, font=f, fill=coul, anchor='mm')
    return np.asarray(pil, np.float32)


def _geant():
    f = ImageFont.truetype(POLICE, 120)
    w = int(f.getlength('JUST UNDERSTANDS ERIS')) + 60
    m = Image.new('L', (w, 170), 0)
    ImageDraw.Draw(m).text((30, 85), 'JUST UNDERSTANDS ERIS', font=f, fill=255, anchor='lm')
    return m


GEANT_MASQUE = _geant()


def texte_geant(img, t):
    """Gris clair cerné de bleu nuit ; à partir de 9,85 s il s'étire en hauteur, penche et prend de l'épaisseur."""
    p = lisse((t - 9.85) / .45)
    larg, haut = int(560 + 60 * p), int(32 + 90 * p)
    m = GEANT_MASQUE.resize((larg, haut), Image.BICUBIC).rotate(-1 + 9 * p, Image.BICUBIC, expand=True)
    a = np.asarray(m, np.float32) / 255
    contour = np.asarray(m.filter(ImageFilter.MaxFilter(3)), np.float32) / 255
    h, w = a.shape
    x0, y0 = (T - w) // 2, int(T * .515 - h / 2 + 30 * p)
    zone = img[y0:y0 + h + 12, x0:x0 + w + 6]
    ep = int(2 + 9 * p)  # profondeur 3D : copies décalées vers le bas, sombres
    for k in range(ep, 0, -1):
        c = contour[..., None]
        zone[k:k + h, k // 2:k // 2 + w] = zone[k:k + h, k // 2:k // 2 + w] * (1 - c) + np.array([28, 36, 52], np.float32) * c
    c, a = contour[..., None], a[..., None]
    zone[:h, :w] = zone[:h, :w] * (1 - c) + np.array([28, 36, 52], np.float32) * c
    zone[:h, :w] = zone[:h, :w] * (1 - a) + np.array([196, 202, 210], np.float32) * a
    return img


def plan(k, t):
    debut, _, i, style = PLANS[k]
    zoom, fy, d = 1, .5, max(0, t - debut)
    if style == '2':  # plan large qui avance, puis gros plan sur le temps suivant ; coup de zoom sur chaque battement
        gros = d >= TEMPS
        battu = TEMPS if gros else 0
        zoom = (1.45 + .1 * (d - TEMPS) if gros else 1 + .1 * d) + .07 * math.exp(-(d - battu) / .08)
        fy = .36 if gros else .45
    c = S / zoom
    y0 = min(max(fy * S - c / 2, 0), S - c)
    im = source(i).resize((T, T), Image.BILINEAR, box=((S - c) / 2, y0, (S + c) / 2, y0 + c))
    img = couleur(np.asarray(im, np.float32), style)
    if t < GEANT[0]:
        _, texte, coul = LEGENDES[bisect.bisect_right([l[0] for l in LEGENDES], t) - 1]
        img = boite(img, texte, coul)
    elif t < GEANT[1]:
        img = texte_geant(img, t)
    return img


def trainee(a, longueur, angle, decalage):
    """Flou de mouvement dans une direction + glissement : l'image « bave » comme dans l'original."""
    dx, dy = math.cos(angle), math.sin(angle)
    pad = int(longueur / 2 + abs(decalage)) + 2
    P = np.pad(a, ((pad, pad), (pad, pad), (0, 0)), 'edge')
    n = 9 if longueur > 4 else 1
    acc = np.zeros_like(a)
    for j in range(n):
        o = (j / max(1, n - 1) - .5) * longueur + decalage
        x, y = pad + round(o * dx), pad + round(o * dy)
        acc += P[y:y + T, x:x + T]
    return acc / n


def rendu(n):
    t = n / FPS
    if t >= NOIR: return bytes(T * T * 3)
    if t >= BLANC: return np.full((T, T, 3), 245, np.uint8).tobytes()
    k = bisect.bisect_right(DEBUTS, t) - 1
    debut, duree = PLANS[k][:2]
    if k and t < debut + duree:
        p = (t - debut) / duree
        e = lisse(p)
        angle = np.random.default_rng(k).choice([0, .5, 2.6, math.pi / 2, 2.2, -.4])
        img = (1 - e) * trainee(plan(k - 1, debut), 260 * p, angle, 140 * e) + e * trainee(plan(k, t), 260 * (1 - p), angle, -140 * (1 - e))
        v = math.sin(math.pi * p)
        lum = img.mean(2, keepdims=True)
        img = lum + (img - lum) * (1 - .2 * v) + 18 * v  # passage un peu délavé
    else:
        img = plan(k, t)
    for d, l in ENCARTS:
        if d <= t < d + l:
            suivant = plan(k + 1, t)
            img[300:780, 260:820] = suivant[300:780, 260:820]
    img = poser(img, WATERMARK, T - WATERMARK.shape[1] - 24, 24)
    return np.clip(img, 0, 255).astype(np.uint8).tobytes()


def poser(img, rgba, x, y):
    h, w = rgba.shape[:2]
    a = rgba[..., 3:] / 255
    img[y:y + h, x:x + w] = img[y:y + h, x:x + w] * (1 - a) + rgba[..., :3] * a
    return img


def _watermark():
    f = ImageFont.truetype(POLICE_WM, 34)
    m = Image.new('L', (int(f.getlength('@xefixx')) + 40, 70), 0)
    ImageDraw.Draw(m).text((20, 35), '@xefixx', font=f, fill=255, anchor='lm')
    net = np.asarray(m, np.float32) / 255
    ombre = np.asarray(m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    return np.dstack([np.repeat(net[..., None] * 255, 3, 2), np.maximum(net * .75, np.clip(ombre * 1.5, 0, 1) * .45) * 255])


WATERMARK = _watermark()
assert DEBUTS == sorted(DEBUTS) and len(IMAGES_1) == len(COUPES_1)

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
