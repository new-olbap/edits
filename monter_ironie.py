"""Edit « ironie » : copie de la réf. 9 (« WORST WIFE » / « SHE IS THE BEST »). Illustrations délavées qui se coupent
par traînées de flou, petite légende dans une boîte noire : la critique en blanc, la vérité en rouge, puis rafale et
« JUST UNDERSTANDS ERIS » mot par mot en rouge. Après le drop (10,36 s) : couleurs vives, une coupe par battement
(plan large puis gros plan de la même image), coup de zoom sur chaque battement, fin au noir.
Les images à fond blanc sont écartées (elles faisaient des « bouts blancs »).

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
NOIR, FIN_MUSIQUE, FIN = 20.8, 21.2, 21.6
BLANC_MAX = .3  # images écartées au-delà de 30 % de pixels presque blancs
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
# 2e partie, après le drop : une coupe par battement (1/3 s) ; chaque image fait 2 temps, plan large puis gros plan
TEMPS, DROP = 1 / 3, 10.36
COUPES_2 = [(round(DROP + k * TEMPS, 2), .25 if k == 0 else .1) for k in range(31)]
# Carré : la tête de l'image suivante apparaît en petit au centre, puis on coupe sur cette tête en plein écran.
AVEC_CARRE = (2, 4, 7, 10, 13)  # numéros des images après le drop (une image = 2 temps)
ENCARTS = [(round(DROP + 2 * j * TEMPS - .17, 2), .17) for j in AVEC_CARRE]

# Images : la 1re partie tourne sur edit1 … edit24, les dernières reprennent celles du début (comme l'original).
_cache, S = {}, 1600  # sources gardées en 1600 px pour les gros plans


# Centre du visage d'Eris dans chaque image (fraction de largeur, de hauteur), repéré à l'œil.
# shortcut: table à la main, une nouvelle image sans entrée vise (.5, .35) ; l'ajouter ici pour bien cadrer la tête.
VISAGES = {1: (.71, .39), 4: (.54, .33), 5: (.57, .23), 6: (.50, .40), 7: (.36, .24), 8: (.54, .48), 9: (.33, .31),
           10: (.47, .37), 11: (.53, .49), 12: (.41, .22), 13: (.49, .37), 15: (.62, .33), 16: (.62, .30), 17: (.52, .19),
           18: (.46, .38), 19: (.34, .52), 20: (.42, .42), 21: (.57, .50), 23: (.53, .36)}


def source(i):
    """Carré centré sur le visage (autant que l'image le permet), et position du visage dans ce carré."""
    if i not in _cache:
        im = Image.open(MEDIAS / f'edit{i}.jpg').convert('RGB')
        w, h = im.size
        c = min(w, h)
        fx, fy = VISAGES.get(i, (.5, .35))
        x0, y0 = min(max(fx * w - c / 2, 0), w - c), min(max(fy * h - c / 2, 0), h - c)
        carre = im.crop((round(x0), round(y0), round(x0 + c), round(y0 + c))).resize((S, S), Image.LANCZOS)
        _cache[i] = carre, (fx * w - x0) / c, (fy * h - y0) / c
    return _cache[i]


def blancheur(i):
    return float((np.asarray(source(i)[0].resize((200, 200)), np.float32).min(2) > 215).mean())


ORDRE = [i for i in sorted(int(p.stem[4:]) for p in MEDIAS.glob('edit*.jpg')) if blancheur(i) <= BLANC_MAX]
IMAGES_1 = [ORDRE[k % len(ORDRE)] for k in range(len(COUPES_1) - 3)]
IMAGES_1[41] = IMAGES_1[0]  # à 8,2 s, l'image d'ouverture revient
IMAGES_1 += [IMAGES_1[0], IMAGES_1[19], IMAGES_1[1]]
IMAGES_2 = [ORDRE[-1 - (k // 2) % len(ORDRE)] for k in range(len(COUPES_2))]

LEGENDES = [(0, 'WORST WIFE', BLANC_TXT), (2.0, 'SHE IS THE BEST', ROUGE_TXT), (2.7, 'SHE ABANDONED RUDEUS', BLANC_TXT),
            (4.6, 'JUST READ THE NOVEL', ROUGE_TXT), (5.27, "RUDEUS DIDN'T DESERVE IT", BLANC_TXT),
            (9.3, 'JUST', ROUGE_TXT), (9.5, 'JUST UNDERSTANDS', ROUGE_TXT), (9.8, 'JUST UNDERSTANDS ERIS', ROUGE_TXT), (DROP, None, None)]

PLANS = [(d, l, IMAGES_1[k], '1') for k, (d, l) in enumerate(COUPES_1)] + [(d, l, IMAGES_2[k], '2') for k, (d, l) in enumerate(COUPES_2)]
DEBUTS = [p[0] for p in PLANS]


def lisse(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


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


def plan(k, t):
    debut, _, i, style = PLANS[k]
    carre, u, v = source(i)
    zoom, d = 1, max(0, t - debut)
    if style == '2':  # 1er temps plan large, 2e temps gros plan sur la tête ; coup de zoom sur chaque battement
        q = k - len(COUPES_1)
        gros = q % 2 != (q // 2 in AVEC_CARRE)  # après un carré, la tête d'abord, le plan large ensuite
        zoom = (1.8 if gros else 1) + .12 * d + .07 * math.exp(-d / .08)
    c = S / zoom  # le cadre vise toujours le visage
    x0, y0 = min(max(u * S - c / 2, 0), S - c), min(max(v * S - c / 2, 0), S - c)
    im = carre.resize((T, T), Image.BILINEAR, box=(x0, y0, x0 + c, y0 + c))
    img = couleur(np.asarray(im, np.float32), style)
    _, texte, coul = LEGENDES[bisect.bisect_right([l[0] for l in LEGENDES], t) - 1]
    return boite(img, texte, coul) if texte else img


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
    k = bisect.bisect_right(DEBUTS, t) - 1
    debut, duree = PLANS[k][:2]
    if k and t < debut + duree and any(abs(d + l - debut) < .02 for d, l in ENCARTS):  # le carré grandit jusqu'au plein écran
        img = plan(k - 1, debut)
        c = int(480 + (T - 480) * lisse((t - debut) / duree)) // 2 * 2
        img[(T - c) // 2:(T + c) // 2, (T - c) // 2:(T + c) // 2] = np.asarray(Image.fromarray(np.clip(plan(k, t), 0, 255).astype(np.uint8)).resize((c, c), Image.BILINEAR), np.float32)
    elif k and t < debut + duree:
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
            tete = Image.fromarray(np.clip(plan(k + 1, d + l), 0, 255).astype(np.uint8)).resize((480, 480), Image.BILINEAR)
            img[300:780, 300:780] = np.asarray(tete, np.float32)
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
assert DEBUTS == sorted(DEBUTS) and len(IMAGES_1) == len(COUPES_1) and ORDRE, 'aucune image edit*.jpg sans fond blanc'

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
