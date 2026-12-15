"""Edit « poubelle » : copie de la réf. 14 (le mème « which isekai is better than mushoku tensei »), avec Eris, en carré.
Eris sous la question « WHICH WAIFU IS BETTER THAN ERIS », noir, puis chaque concurrente avec son nom ; après chacune,
Eris rit et la carte de la concurrente tombe, avec « -1 », « -2 »… en rouge (l'original : Rudeus jette la jaquette
à la poubelle). Puis un montage rapide d'Eris. Légendes rouges sur boîte noire, comme d'habitude. Instants mesurés
sur l'original.

    python3 monter_poubelle.py sortie.mp4

Médias dans medias/ (non versionné) : edit*.jpg, rivale*.jpg (celles de « meilleure ») et poubelle.mp3 (le son de la réf. 14).
"""
import subprocess, sys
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
MONTAGE = [15.07, 15.5, 15.81, 16.23, 16.49, 16.95, 17.16, 17.79, 18.23]  # montage final, une coupe par battement
IMAGES_MONTAGE = [8, 18, 20, 11, 4, 6, 17, 1, 13]
VISAGES = {1: (.71, .39), 4: (.54, .33), 6: (.50, .40), 8: (.54, .48), 10: (.47, .37), 11: (.53, .49), 13: (.49, .37),
           16: (.62, .30), 17: (.52, .19), 18: (.46, .38), 20: (.42, .42), 21: (.57, .50), 23: (.53, .36)}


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


def cadre(nom, z, centre=(.5, .4), w=T, h=T):
    im = charge(nom)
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


def jetee(k, d):
    """Eris rit ; la carte de la concurrente est posée à gauche puis tombe, et « -k » apparaît à côté."""
    img = eris(RIRE, 1.05 + .03 * d)
    c = CARTES[k]
    h, w = c.shape[:2]
    chute = 0 if d < .5 else 900 * (d - .5) ** 2  # tombe dans la « poubelle » (le bas de l'écran)
    x, y = 110, int(720 + chute)  # en bas à gauche, sous le visage
    if y < T:
        img[y:min(y + h, T), x:x + w] = c[:min(h, T - y)]
    if d >= .3:
        m = MOINS[k]
        img[760:760 + m.shape[0], 330:330 + m.shape[1]] = poser(img[760:760 + m.shape[0], 330:330 + m.shape[1]], m)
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
CARTES = [carte(f) for f, _, _, _, _ in CONCURRENTES]
MOINS = [moins(k + 1) for k in range(len(CONCURRENTES))]
WATERMARK = _watermark()


def scene(t):
    if t < NOIR[0]:  # Eris sous la question, avancée lente
        debut, i = [o for o in OUVERTURE if o[0] <= t][-1]
        return poser(eris(i, 1.05 + .04 * (t - debut)), Q)
    if t < NOIR[1]: return np.zeros((T, T, 3), np.float32)
    if t < FIN_CONCURRENTES:
        k = max(j for j, c in enumerate(CONCURRENTES) if c[2] <= t)
        f, _, debut, plan_2, jete = CONCURRENTES[k]
        if t >= jete: return jetee(k, t - jete)
        z = 1.05 + .04 * (t - debut) if t < plan_2 else 1.5 + .05 * (t - plan_2)  # plan large, puis plus près
        return poser(cadre(f, z, (.5, .35)), NOMS[k])
    j = max(n for n, d in enumerate(MONTAGE) if d <= t)
    return eris(IMAGES_MONTAGE[j], 1.1 + .06 * (t - MONTAGE[j]))


def rendu(n):
    t = n / FPS
    if t >= FIN_IMAGE: return bytes(T * T * 3)
    img = scene(t)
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
