"""Edit « silhouettes » : copie de la réf. 10 (Isagi « THE DEMON KING »), avec Eris, en 16:9.
La silhouette d'Eris remplie de vagues japonaises rouges, puis bleues, puis dorées : chaque nouvelle silhouette se pose
devant la précédente, qui glisse à gauche. Éclair blanc : Eris en vrai devant ses silhouettes, nuit bleue, pétales,
nom en lettres fines et « エリス » vertical. Puis un 2e plan qui glisse depuis la droite. Le tout deux fois (8 s chacun),
comme l'original, avec d'autres images au 2e passage. Instants mesurés sur l'original.

    python3 monter_silhouettes.py sortie.mp4

Médias dans medias/ (non versionné) : edit*.jpg, silhouettes.mp3 (le son de la réf. 10) et le modèle de détourage anime :
    curl -L -o medias/isnet-anime.onnx https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-anime.onnx
Il faut en plus le module onnxruntime (pip install onnxruntime).
"""
import math, subprocess, sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

MEDIAS = Path(__file__).parent / 'medias'
SON = MEDIAS / 'silhouettes.mp3'
SORTIE = sys.argv[1] if len(sys.argv) > 1 else 'silhouettes.mp4'
W, H, FPS = 1920, 1080, 30
BOUCLE, FIN_MUSIQUE, FIN = 8.03, 16.0, 16.6
FIN_IMAGE = 2 * BOUCLE  # la 2e boucle finit au noir
# Texte de chaque passage (nom, titre, écriture verticale) : différent d'un passage à l'autre
TEXTES_PASSAGES = [('ERIS GREYRAT', 'THE SWORD KING', 'エリス'), ('ERIS BOREAS', 'THE MAD DOG', '狂犬')]
POLICE_NOM = '/usr/share/fonts/opentype/inter/Inter-Light.otf'
POLICE_TITRE = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
POLICE_KANA = '/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
POLICE_WM = '/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf'

# Instants d'une boucle (mesurés sur l'original)
COUCHE_2, COUCHE_3, REVELE, TITRE_T, PLAN_2, ECLAIR_2 = .6, 1.1, 1.67, 2.45, 4.8, 5.3
# Chaque passage : (image détourée pour les silhouettes, grossissement, image du 2e plan, centre vertical du 2e plan)
# grossissement 1 = Eris en pied ; plus grand = plan à mi-corps (le haut de la tête à 18 % de l'écran)
PASSAGES = [(3, 1.75, 23, .4), (13, 1.3, 6, .5)]
DX = 70  # décalage entre deux silhouettes


def lisse(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def rebond(x):
    """Arrivée rapide qui dépasse un peu sa place puis y revient (ease-out-back)."""
    x = min(1, max(0, x)) - 1
    return 1 + x * x * (2.7 * x + 1.7)


def flou_h(img, r):
    """Flou de mouvement horizontal (moyenne glissante sur 2r+1 pixels)."""
    r = int(r)
    if r < 1: return img
    c = np.cumsum(np.pad(img, ((0, 0), (r + 1, r), (0, 0)), mode='edge'), 1, dtype=np.float32)
    return (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)


# ---------- Motifs japonais : vagues seigaiha (rangées d'écailles concentriques) ----------
def seigaiha(r, fond, trait, anneaux=4, epais=.22):
    im = Image.new('RGB', (W + 4 * r, H + 4 * r), fond)
    d = ImageDraw.Draw(im)
    for j in range(int((H + 4 * r) / (r / 2)) + 2):  # de haut en bas : chaque rangée recouvre la précédente
        y = j * r / 2
        for i in range(int((W + 4 * r) / (2 * r)) + 2):
            x = i * 2 * r + (r if j % 2 else 0)
            for a in range(anneaux):
                rr = r * (1 - a / anneaux)
                d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=trait)
                rr2 = rr - r * epais / anneaux * 2
                if rr2 > 0: d.ellipse((x - rr2, y - rr2, x + rr2, y + rr2), fill=fond)
    return np.asarray(im.crop((2 * r, 2 * r, 2 * r + W, 2 * r + H)), np.float32)


MOTIFS = [seigaiha(70, (205, 45, 30), (245, 190, 120)),             # rouge et crème
          seigaiha(46, (22, 38, 78), (190, 205, 225), anneaux=5),    # bleu nuit et argent
          seigaiha(85, (28, 19, 8), (228, 172, 52))]  # noir et or


# ---------- Détourage d'Eris (modèle isnet-anime) ----------
def detourer(i):
    im = Image.open(MEDIAS / f'edit{i}.jpg').convert('RGB')
    a = np.asarray(im.resize((1024, 1024), Image.BILINEAR), np.float32) / 255
    a = (a - [.485, .456, .406]).transpose(2, 0, 1)[None].astype(np.float32)
    m = SESSION.run(None, {'img': a})[0][0, 0]
    m = (m - m.min()) / (m.max() - m.min())
    return im, Image.fromarray((m * 255).astype(np.uint8)).resize(im.size, Image.BILINEAR)


def placer(i, gros):
    """Eris détourée à l'échelle de l'écran, un peu à droite du centre : (couleurs, masque doux, ombre)."""
    im, m = detourer(i)
    x0, y0, x1, y1 = m.point(lambda v: 255 * (v > 128)).getbbox()
    k = min(.9 * H / (y1 - y0), .55 * W / (x1 - x0)) * gros
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    m = m.resize(im.size, Image.LANCZOS)
    px, py = round(W * .52 - (x0 + x1) / 2 * k), round(H * .18 - y0 * k)
    toile, masque = Image.new('RGB', (W, H)), Image.new('L', (W, H))
    toile.paste(im, (px, py)), masque.paste(m, (px, py))
    a = np.clip((np.asarray(masque, np.float32) / 255 - .3) / .4, 0, 1)
    ombre = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12)), np.float32) / 255
    return np.asarray(toile, np.float32), a[..., None], ombre[..., None]


def plan_2(i, cy):
    im = Image.open(MEDIAS / f'edit{i}.jpg').convert('RGB')
    w = im.width
    h = w * H / W
    if h > im.height: w, h = im.height * W / H, im.height
    y0 = min(max(cy * im.height - h / 2, 0), im.height - h)
    a = np.asarray(im.resize((W, H), Image.LANCZOS, box=((im.width - w) / 2, y0, (im.width + w) / 2, y0 + h)), np.float32)
    l = (a.mean(2, keepdims=True) / 255) ** 1.5  # nuit bleue, comme l'original
    return a * .3 + (np.array([8, 14, 38], np.float32) + l * np.array([110, 150, 230], np.float32)) * .7


# ---------- Décors ----------
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)


def fond_or():
    """Brun presque noir, lumière chaude en haut à gauche, rayon en diagonale, traits bleus, cadre arrondi."""
    lum = np.exp(-(((_xx - W * .1) / (W * .7)) ** 2 + ((_yy + H * .1) / (H * .9)) ** 2))
    rayon = np.exp(-(((_yy - H * .05) - (_xx - W * .05) * .45) / 60) ** 2) * np.exp(-_xx / (W * .5))
    a = np.array([14, 9, 5], np.float32) + lum[..., None] * [70, 44, 16] + rayon[..., None] * [60, 50, 40]
    for y, x0, x1 in ((.05, .55, .7), (.42, .7, .9), (.86, .66, .95)):
        a += np.exp(-((_yy - H * y) / 2.5) ** 2)[..., None] * ((_xx > W * x0) & (_xx < W * x1))[..., None] * [30, 60, 120]
    cadre = Image.new('L', (W, H))
    ImageDraw.Draw(cadre).rounded_rectangle((20, 20, W - 20, H - 20), 22, outline=255, width=3)
    c = np.asarray(cadre, np.float32)[..., None] / 255 * .75
    return a * (1 - c) + 235 * c


def brume():
    g = np.random.default_rng(3)
    b = Image.fromarray((g.random((27, 48)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(40))
    return np.asarray(b, np.float32) / 255


FOND_OR = fond_or()
_brume = brume()
FOND_NUIT = (np.array([6, 10, 24], np.float32) + (1 - _yy / H)[..., None] * [20, 28, 50] + _brume[..., None] * [55, 65, 90])


def fleur(d, x, y, r, couleur):
    for k in range(5):
        a = k * 2 * math.pi / 5
        cx, cy = x + r * .55 * math.cos(a), y + r * .55 * math.sin(a)
        d.ellipse((cx - r * .5, cy - r * .5, cx + r * .5, cy + r * .5), fill=couleur)
    d.ellipse((x - r * .2, y - r * .2, x + r * .2, y + r * .2), fill=(240, 240, 255, 255))


def branches():
    """Branches de cerisier aux fleurs bleu lavande, à gauche et à droite (comme l'original)."""
    im = Image.new('RGBA', (W, H))
    d = ImageDraw.Draw(im)
    g = np.random.default_rng(8)
    for (x0, y0), (x1, y1) in (((-40, 640), (560, 470)), ((W + 40, 560), (W - 520, 380))):
        pts = [(x0 + (x1 - x0) * s, y0 + (y1 - y0) * s + 40 * math.sin(s * 5)) for s in np.linspace(0, 1, 30)]
        d.line(pts, fill=(25, 20, 30, 255), width=7)
        for _ in range(70):
            px, py = pts[g.integers(0, 30)]
            px, py = px + g.normal(0, 55), py + g.normal(0, 40)
            c = tuple(int(v) for v in g.integers([120, 130, 220], [175, 180, 255])) + (235,)
            fleur(d, px, py, g.uniform(10, 22), c)
    lueur = im.filter(ImageFilter.GaussianBlur(10))
    return np.asarray(Image.alpha_composite(lueur, im), np.float32)


BRANCHES = branches()
_g = np.random.default_rng(11)
PETALES = [(_g.uniform(0, W), _g.uniform(0, H), _g.uniform(30, 90), _g.uniform(4, 11), _g.uniform(0, 6.3)) for _ in range(70)]


def petales(t):
    """Petites fleurs qui tombent en se balançant, et points lumineux bleus."""
    im = Image.new('RGBA', (W, H))
    d = ImageDraw.Draw(im)
    for x, y, v, r, ph in PETALES:
        px = (x + 40 * math.sin(t * 1.3 + ph) - 25 * t) % W
        py = (y + v * t) % H
        if r > 8: fleur(d, px, py, r, (165, 175, 255, 220))
        else: d.ellipse((px - r / 2, py - r / 2, px + r / 2, py + r / 2), fill=(150, 210, 255, 200))
    return np.asarray(Image.alpha_composite(im.filter(ImageFilter.GaussianBlur(4)), im), np.float32)


def poser(img, rgba):
    a = rgba[..., 3:] / 255
    return img * (1 - a) + rgba[..., :3] * a


def decaler(a, dx, dy=0):
    """Décale de dx vers la droite et dy vers le bas (négatif : gauche, haut), en remplissant de zéros."""
    dx, dy = round(dx), round(dy)
    if dx == dy == 0: return a
    b = np.zeros_like(a)
    b[max(dy, 0):H + min(dy, 0), max(dx, 0):W + min(dx, 0)] = a[max(-dy, 0):H - max(dy, 0), max(-dx, 0):W - max(dx, 0)]
    return b


ARRIVEES = (0, COUCHE_2, COUCHE_3)


def silhouettes(img, masque, ombre, t, en_plus):
    """Les silhouettes à motifs arrivées à l'instant t. Chacune entre en glissant depuis la droite, pousse les
    précédentes vers la gauche, puis ondule sans arrêt (en_plus : Eris devant elles, une place de plus).
    Chaque silhouette jette une ombre sur celle de derrière, ce qui dessine un liseré sombre."""
    for k, a in enumerate(ARRIVEES):
        if t < a: break
        poussee = sum(lisse((t - b) / .25) for b in ARRIVEES[k + 1:] if t >= b) + en_plus
        entree = 420 * (1 - rebond((t - a) / .45))
        dx = -DX * poussee + entree + 24 * math.sin(2 * math.pi * t / 1.7 + 2.1 * k)
        dy = 14 * math.sin(2 * math.pi * t / 2.3 + 1.3 * k)
        m = decaler(masque, dx, dy)
        img = img * (1 - .6 * decaler(ombre, dx - 14, dy)) * (1 - m) + MOTIFS[k] * m
    return img


def _textes(NOM, TITRE, KANA):
    f = ImageFont.truetype(POLICE_NOM, 64)
    nom = Image.new('L', (W, 140))
    d = ImageDraw.Draw(nom)
    larg = sum(f.getlength(c) + 14 for c in NOM) - 14
    x = W / 2 - larg / 2
    for c in NOM:  # lettres espacées
        d.text((x, 50), c, font=f, fill=255, anchor='lm')
        x += f.getlength(c) + 14
    ft = ImageFont.truetype(POLICE_TITRE, 22)
    larg = sum(ft.getlength(c) + 8 for c in TITRE) - 8
    x = W / 2 - larg / 2
    for c in TITRE:
        d.text((x, 110), c, font=ft, fill=235, anchor='lm')
        x += ft.getlength(c) + 8
    kana = Image.new('L', (W, H))
    fk = ImageFont.truetype(POLICE_KANA, 78)
    for k, c in enumerate(KANA):  # écrit à la verticale, à droite
        ImageDraw.Draw(kana).text((W * .8, H * .3 + k * 95), c, font=fk, fill=255, anchor='mm')
    texte = np.zeros((H, W), np.float32)
    texte[40:180] = np.asarray(nom, np.float32)
    texte = np.maximum(texte, np.asarray(kana, np.float32))
    lueur = np.asarray(Image.fromarray(texte.astype(np.uint8)).filter(ImageFilter.GaussianBlur(9)), np.float32)
    return texte / 255, lueur / 255


TEXTES = [_textes(*x) for x in TEXTES_PASSAGES]


def _watermark():
    f = ImageFont.truetype(POLICE_WM, 34)
    m = Image.new('L', (int(f.getlength('@xefixx')) + 40, 70), 0)
    ImageDraw.Draw(m).text((20, 35), '@xefixx', font=f, fill=255, anchor='lm')
    net = np.asarray(m, np.float32) / 255
    ombre = np.asarray(m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    return np.dstack([np.repeat(net[..., None] * 255, 3, 2), np.maximum(net * .75, np.clip(ombre * 1.5, 0, 1) * .45) * 255])


WATERMARK = _watermark()


def zoom(img, z):
    """Avancée de caméra vers le centre."""
    if z <= 1.001: return img
    c = W / z, H / z
    return np.asarray(Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize(
        (W, H), Image.BILINEAR, box=((W - c[0]) / 2, (H - c[1]) / 2, (W + c[0]) / 2, (H + c[1]) / 2)), np.float32)


def scene(n_passage, t):
    eris, masque, ombre = PERSOS[n_passage]
    if t < REVELE:  # silhouettes sur fond brun et or
        img = zoom(silhouettes(FOND_OR.copy(), masque, ombre, t, 0), 1 + .015 * t)
        return img * (.15 + .85 * lisse(t / .2)) if n_passage else img  # 2e passage : sort du noir
    if t < PLAN_2:  # Eris devant ses trois silhouettes, nuit bleue et pétales
        d = t - REVELE
        img = poser(FOND_NUIT.copy(), BRANCHES)
        img = silhouettes(img, masque, ombre, t, 1)
        img = img * (1 - .6 * decaler(ombre, -14))  # ombre d'Eris sur la silhouette dorée
        l = eris.mean(2, keepdims=True) / 255
        froid = eris * .65 + l * np.array([90, 120, 200], np.float32) * .45  # éclairage bleu de nuit
        img = img * (1 - masque) + froid * masque
        img = poser(img, petales(t))
        p = lisse((t - TITRE_T) / .35)
        texte, lueur = TEXTES[n_passage]
        img = img + (lueur[..., None] * 120 + texte[..., None] * 255 - img * texte[..., None]) * p
        img = zoom(img, 1 + .02 * d)
        return img + 255 * max(0, 1 - d / .12) * .5  # éclair, doux (le blanc plein ne plaît pas)
    d = t - PLAN_2  # 2e plan : pousse le plan d'avant vers la gauche, éclair à 5,3 s, avancée lente
    fin = lisse((t - (BOUCLE - .3)) / .3)  # fin de passage : poussée de caméra et fondu au noir
    img = poser(PLANS_2[n_passage].copy(), petales(t))
    img = zoom(img, 1.04 + .03 * d + .12 * fin * fin)
    if d < .3:  # les deux plans glissent ensemble, avec un flou de mouvement au milieu
        x = round(W * lisse(d / .3))
        avant = scene(n_passage, PLAN_2 - .01)
        img = np.concatenate([avant[:, x:], img[:, :x]], 1)
        img = flou_h(img, 70 * math.sin(math.pi * d / .3))
    e = t - ECLAIR_2
    if 0 <= e < .12: img = img + 255 * (1 - e / .12) * .4
    return img * (1 - .85 * fin)


def rendu(n):
    t = n / FPS
    if t >= FIN_IMAGE: return bytes(W * H * 3)
    img = scene(int(t // BOUCLE), t % BOUCLE)
    h, w = WATERMARK.shape[:2]
    img[24:24 + h, W - w - 24:W - 24] = poser(img[24:24 + h, W - w - 24:W - 24], WATERMARK)
    return np.clip(img, 0, 255).astype(np.uint8).tobytes()


import onnxruntime as _ort
SESSION = _ort.InferenceSession(str(MEDIAS / 'isnet-anime.onnx'), providers=['CPUExecutionProvider'])
PERSOS = [placer(i, gros) for i, gros, _, _ in PASSAGES]
PLANS_2 = [plan_2(i, cy) for _, _, i, cy in PASSAGES]
assert len(PASSAGES) * BOUCLE >= FIN_IMAGE

if __name__ == '__main__':
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-i', str(SON), '-map', '0:v', '-map', '1:a', '-af', f'atrim=0:{FIN_MUSIQUE},afade=t=out:st={FIN_MUSIQUE - .4:.2f}:d=0.4,apad',
                           '-c:v', 'libx264', '-crf', '19', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                           '-movflags', '+faststart', '-t', str(FIN), SORTIE], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for octets in pool.imap(rendu, range(int(FIN * FPS)), chunksize=6):
            ff.stdin.write(octets)
    ff.stdin.close()
    ff.wait()
    print('ok', SORTIE)
