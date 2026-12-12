"""Edit « nébuleuse » : copie de la réf. 11 (Bunny Iglesias, Blue Lock), avec Eris, en 16:9.
Sur une nébuleuse rouge, la silhouette d'Eris à motifs (croix ou vagues, puis anneaux dorés, puis pois) : chaque
silhouette arrive en fondu devant la précédente, qui glisse à gauche. Rayon de lumière, éclair : Eris en vrai devant
ses silhouettes, nom en gros italique à gauche. Rayon doré, éclair : 2e plan, Eris en action détourée, sous-titre en
haut à droite, gerbe d'étincelles, puis une lame d'énergie en croissant fonce vers la caméra (le ballon de l'original).
Le tout deux fois (8 s chacun), en rouge-violet puis en rouge-orangé, avec d'autres images et d'autres textes au
2e passage. Instants mesurés sur l'original.

    python3 monter_nebuleuse.py sortie.mp4

Médias dans medias/ (non versionné) : edit*.jpg, nebuleuse.mp3 (le son de la réf. 11) et le modèle de détourage anime :
    curl -L -o medias/isnet-anime.onnx https://github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-anime.onnx
Il faut en plus le module onnxruntime (pip install onnxruntime).
"""
import math, subprocess, sys
from pathlib import Path
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

MEDIAS = Path(__file__).parent / 'medias'
SON = MEDIAS / 'nebuleuse.mp3'
SORTIE = sys.argv[1] if len(sys.argv) > 1 else 'nebuleuse.mp4'
W, H, FPS = 1920, 1080, 30
BOUCLE, FIN_MUSIQUE, FIN = 8.0, 16.9, 17.0
POLICE_GRAND = '/usr/share/fonts/opentype/inter/InterDisplay-BlackItalic.otf'
POLICE_PETIT = '/usr/share/fonts/opentype/inter/Inter-SemiBold.otf'
POLICE_WM = '/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf'

# Instants d'une boucle (mesurés sur l'original)
COUCHE_2, COUCHE_3, RAYON_1, REVELE, NOM_T = .6, 1.07, 1.45, 1.67, 2.0
RAYON_2, PLAN_2, SOUS_TITRE, ETINCELLE = 4.8, 5.0, 5.33, 6.43
# Chaque passage : buste (révélation et silhouettes) et sa taille (1 = Eris entière à l'écran), action (2e plan), 1er motif, couleurs, textes,
# point d'où part la lame (fraction de l'écran) et instant où elle fonce sur la caméra.
PASSAGES = [
    dict(buste=13, taille=1.3, action=1, motif='croix', fond=(20, 5, 22), nuages=((150, 20, 60), (90, 20, 110)), clair=(255, 140, 185),
         sombre=(95, 10, 35), textes=(('ERIS', 'GREYRAT'), ('SWORD GOD STYLE', 'SWORD KING')), lame=(.6, .52), ruee=7.62),
    dict(buste=3, taille=1.9, action=2, motif='vagues', fond=(24, 7, 4), nuages=((190, 40, 20), (200, 95, 20)), clair=(255, 195, 110),
         sombre=(110, 30, 8), textes=(('ERIS', 'BOREAS'), ('DEAD END', 'MAD DOG')), lame=(.62, .5), ruee=8.27),
]
FIN_IMAGE = BOUCLE + 9  # le 2e passage dure plus longtemps et finit au noir
DX = 55  # décalage entre deux silhouettes


def lisse(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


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


def zoom(img, z, cx=.5, cy=.5):
    """Avancée de caméra vers le point (cx, cy)."""
    if z <= 1.001: return img
    w, h = W / z, H / z
    x0, y0 = (W - w) * cx, (H - h) * cy
    return np.asarray(Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize(
        (W, H), Image.BILINEAR, box=(x0, y0, x0 + w, y0 + h)), np.float32)


# ---------- Détourage d'Eris (modèle isnet-anime) ----------
def detourer(i):
    im = Image.open(MEDIAS / f'edit{i}.jpg').convert('RGB')
    a = np.asarray(im.resize((1024, 1024), Image.BILINEAR), np.float32) / 255
    a = (a - [.485, .456, .406]).transpose(2, 0, 1)[None].astype(np.float32)
    m = SESSION.run(None, {'img': a})[0][0, 0]
    m = (m - m.min()) / (m.max() - m.min())
    y, x = np.mgrid[0:1024, 0:1024] / 1023
    m *= np.clip(np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y)) / .08, 0, 1)  # s'efface au bord de l'image (pas de bord droit)
    return im, Image.fromarray((m * 255).astype(np.uint8)).resize(im.size, Image.BILINEAR)


def placer(i, hauteur, cx, haut):
    """Eris détourée : sa hauteur en fraction de l'écran, centrée en cx, le haut de la tête en haut.
    Rend (couleurs, masque doux, centre de la tête en pixels)."""
    im, m = detourer(i)
    x0, y0, x1, y1 = m.point(lambda v: 255 * (v > 128)).getbbox()
    k = hauteur * H / (y1 - y0)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    m = m.resize(im.size, Image.LANCZOS)
    px, py = round(W * cx - (x0 + x1) / 2 * k), round(H * haut - y0 * k)
    toile, masque = Image.new('RGB', (W, H)), Image.new('L', (W, H))
    toile.paste(im, (px, py)), masque.paste(m, (px, py))
    a = np.clip((np.asarray(masque, np.float32) / 255 - .3) / .4, 0, 1)
    lignes = np.nonzero(a[:, :, ].max(1) > .5)[0]
    tete_y = lignes[0] + .12 * H
    tete_x = np.nonzero(a[int(tete_y)] > .5)[0].mean()
    return np.asarray(toile, np.float32), a[..., None], (tete_x, tete_y)


# ---------- Motifs des silhouettes ----------
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)


def croix(fond, trait, pas=72, bras=13, epais=4):
    im = Image.new('RGB', (W, H), fond)
    d = ImageDraw.Draw(im)
    for j in range(H // pas + 2):
        for i in range(W // pas + 2):
            x, y = i * pas + (pas / 2 if j % 2 else 0), j * pas
            d.rectangle((x - bras, y - epais / 2, x + bras, y + epais / 2), fill=trait)
            d.rectangle((x - epais / 2, y - bras, x + epais / 2, y + bras), fill=trait)
    return np.asarray(im, np.float32)


def vagues(fond, trait):
    v = ((_yy - .55 * _xx + 22 * np.sin(_xx / 70)) % 58) < 20
    return np.where(v[..., None], np.float32(trait), np.float32(fond))


def anneaux(fond, trait, centre):
    r = np.hypot(_xx - centre[0], _yy - centre[1])
    v = (r % 52) < 15
    return np.where(v[..., None], np.float32(trait), np.float32(fond))


def pois(fond, trait):
    u, v = (_xx + _yy) / math.sqrt(2), (_xx - _yy) / math.sqrt(2)
    point = np.hypot((u % 46) - 23, (v % 46) - 23) < 4.5
    ligne = ((u % 46) < 1.5)
    a = np.float32(fond) * (1 - .25 * ligne[..., None]) + np.float32(np.subtract(trait, fond)) * .25 * ligne[..., None]
    return np.where(point[..., None], np.float32(trait), a)


# ---------- Nébuleuse ----------
def bruit(graine, n=(27, 48), flou=40):
    g = np.random.default_rng(graine)
    b = Image.fromarray((g.random(n) * 255).astype(np.uint8)).resize((W + 200, H + 100), Image.BICUBIC)
    return np.asarray(b.filter(ImageFilter.GaussianBlur(flou)), np.float32) / 255


def nebuleuse(p):
    """Fond sombre, nuages de deux couleurs plus clairs en haut à droite, petits losanges, vignette."""
    hh, ww = H + 100, W + 200
    yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32)
    n1, n2 = bruit(5), bruit(9, (14, 24), 60)
    clair = np.exp(-(((xx - ww * .62) / (ww * .45)) ** 2 + ((yy - hh * .3) / (hh * .55)) ** 2))
    a = np.float32(p['fond']) + (np.clip(n1 * 1.8 - .5, 0, 1) * clair)[..., None] * p['nuages'][0] \
        + (np.clip(n2 * 1.6 - .5, 0, 1) * (1 - clair * .5))[..., None] * np.float32(p['nuages'][1]) * .55
    losanges = Image.new('L', (ww, hh))
    d = ImageDraw.Draw(losanges)
    g = np.random.default_rng(4)
    for _ in range(60):
        x, y, r = g.uniform(0, ww), g.uniform(0, hh), g.uniform(5, 14)
        d.polygon([(x, y - r), (x + r * .7, y), (x, y + r), (x - r * .7, y)], fill=int(g.uniform(40, 110)))
    los = np.asarray(losanges.filter(ImageFilter.GaussianBlur(1.5)), np.float32)[..., None] / 255
    a = a + los * np.float32(p['clair']) * .35
    vignette = 1 - .55 * (((xx - ww / 2) / (ww * .62)) ** 2 + ((yy - hh / 2) / (hh * .7)) ** 2)
    return a * np.clip(vignette, .25, 1)[..., None]


def fond(n_passage, t):
    """La nébuleuse dérive lentement."""
    x, y = int(100 - 9 * t), int(50 - 4 * t)
    return NEBULEUSES[n_passage][y:y + H, x:x + W].copy()


# ---------- Textes ----------
def bloc_texte(petit, grand, x, y, droite, clair):
    """Petit mot espacé au-dessus d'un grand mot en italique épais (resserré), dégradé blanc vers la couleur claire,
    avec un petit trait dessous. Rend une couche RGBA plein écran."""
    f = ImageFont.truetype(POLICE_GRAND, 150)
    g = Image.new('L', (int(f.getlength(grand)) + 60, 190))
    ImageDraw.Draw(g).text((20, 95), grand, font=f, fill=255, anchor='lm')
    g = g.crop(g.getbbox())
    g = g.resize((int(g.width * .8), g.height), Image.LANCZOS)  # resserré, comme une police condensée
    fp = ImageFont.truetype(POLICE_PETIT, 30)
    larg = sum(fp.getlength(c) + 9 for c in petit) - 9
    couche = Image.new('L', (W, H))
    alpha_petit = Image.new('L', (W, H))
    gx = x - g.width if droite else x
    couche.paste(g, (int(gx), int(y)))
    px = gx + 10
    for c in petit:
        ImageDraw.Draw(alpha_petit).text((px, y - 22), c, font=fp, fill=255, anchor='ls')
        px += fp.getlength(c) + 9
    ImageDraw.Draw(couche).line((gx + 10, y + g.height + 22, gx + 130, y + g.height + 22), fill=200, width=3)
    k = np.clip((_yy - y) / g.height, 0, 1)[..., None]
    couleur = 255 * (1 - k) + np.float32(clair) * k
    a = np.asarray(couche, np.float32)[..., None]
    ap = np.asarray(alpha_petit, np.float32)[..., None]
    rgb = (couleur * a + np.float32(clair) * ap) / np.maximum(a + ap, 1)
    return np.dstack([rgb, np.maximum(a, ap)])


def apparition(couche, d):
    """Le texte glisse un peu depuis la gauche en passant du flou au net (0,25 s)."""
    p = lisse(d / .25)
    if p <= 0: return None
    if p >= 1: return couche
    c = decaler(couche, -60 * (1 - p))
    c = np.asarray(Image.fromarray(c.astype(np.uint8), 'RGBA').filter(ImageFilter.GaussianBlur(14 * (1 - p))), np.float32)
    c[..., 3] *= p
    return c


# ---------- Lumières ----------
def rayon(t, debut, fin, couleur):
    """Rayon de lumière en diagonale qui balaie l'écran de gauche à droite avant un éclair."""
    p = (t - debut) / (fin - debut)
    if not 0 <= p <= 1: return 0
    pos = -.3 * W + p * 1.6 * W
    bande = np.exp(-(((_xx - pos) + (_yy - H / 2) * .6) / 120) ** 2)
    return bande[..., None] * np.float32(couleur) * .55 * p


def etincelle(x, y, d):
    """Gerbe d'étincelles : halo, croix de lumière et rayons fins, qui s'éteignent en 0,5 s."""
    if not 0 <= d < .5: return None
    e = (1 - d / .5) ** 2
    im = Image.new('RGBA', (W, H))
    dr = ImageDraw.Draw(im)
    g = np.random.default_rng(int(x))
    for k in range(14):
        a = g.uniform(0, 2 * math.pi)
        l = g.uniform(60, 260) * (.6 + d)
        dr.line((x, y, x + l * math.cos(a), y + l * math.sin(a)), fill=(255, 220, 150, int(230 * e)), width=2)
    for a, l in ((0, 520), (math.pi / 2, 220)):
        for s in (1, -1):
            dr.line((x, y, x + s * l * math.cos(a), y + s * l * math.sin(a)), fill=(255, 240, 200, int(255 * e)), width=4)
    halo = np.exp(-((_xx - x) ** 2 + (_yy - y) ** 2) / (2 * 55 ** 2))[..., None] * np.float32([255, 200, 120]) * e
    c = np.asarray(Image.alpha_composite(im.filter(ImageFilter.GaussianBlur(5)), im), np.float32)
    return c, halo


def _croissant(r=400):
    """Lame d'énergie en croissant, blanche au cœur, avec une lueur."""
    im = Image.new('L', (2 * r, 2 * r))
    d = ImageDraw.Draw(im)
    d.ellipse((r * .1, r * .1, r * 1.9, r * 1.9), fill=255)
    d.ellipse((r * .35, r * .02, r * 2.05, r * 1.72), fill=0)
    coeur = np.asarray(im, np.float32) / 255
    lueur = np.asarray(im.filter(ImageFilter.GaussianBlur(r * .08)), np.float32) / 255
    return coeur, lueur


COEUR, LUEUR = _croissant()


def lame(img, x, y, taille, angle, clair, flou=0):
    c = Image.fromarray((np.dstack([COEUR, LUEUR, np.zeros_like(COEUR)]) * 255).astype(np.uint8))
    c = c.rotate(angle, Image.BILINEAR).resize((max(2, int(taille)),) * 2, Image.BILINEAR)
    if flou: c = c.filter(ImageFilter.GaussianBlur(flou))
    a = np.asarray(c, np.float32) / 255
    s = a.shape[0]
    x0, y0 = int(x - s / 2), int(y - s / 2)
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + s, W), min(y0 + s, H)
    if X0 >= X1 or Y0 >= Y1: return img
    a = a[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    zone = img[Y0:Y1, X0:X1]
    zone += a[..., 1:2] * np.float32(clair) * .9  # lueur
    img[Y0:Y1, X0:X1] = zone * (1 - a[..., :1]) + 255 * a[..., :1]
    return img


# ---------- Scènes ----------
ARRIVEES = (0, COUCHE_2, COUCHE_3)


def silhouettes(img, n_passage, t, en_plus):
    """Silhouettes arrivées à l'instant t : chacune entre en fondu en glissant un peu, et pousse les précédentes
    vers la gauche ; elles ondulent un peu et leur motif défile, puis s'immobilisent derrière Eris. Chaque silhouette jette une ombre sur celle de derrière."""
    _, masque, ombre, _ = PERSOS[n_passage]
    for k, a in enumerate(ARRIVEES):
        if t < a: break
        poussee = sum(lisse((t - b) / .2) for b in ARRIVEES[k + 1:] if t >= b) + en_plus
        p = 1 if en_plus else lisse((t - a) / .12)
        onde = 0 if en_plus else 1  # petits mouvements seulement tant qu'Eris n'est pas devant
        dx = -DX * poussee + 40 * (1 - p) + 8 * onde * math.sin(2 * math.pi * t / 1.7 + 2.1 * k)
        dy = 5 * onde * (1 + math.sin(2 * math.pi * t / 2.3 + 1.3 * k)) / 2  # vers le bas seulement : pas de trou en bas
        defile = onde * 25 * t * (-1) ** k  # le motif glisse lentement dans la silhouette
        m = decaler(masque, dx, dy) * p
        img = img * (1 - .6 * decaler(ombre, dx - 12, dy) * p) * (1 - m) + decaler(MOTIFS[n_passage][k], dx + defile, dy) * m
    return img


def scene(n_passage, t):
    P = PASSAGES[n_passage]
    eris, masque, ombre, tete = PERSOS[n_passage]
    if t < REVELE:  # silhouettes sur la nébuleuse
        img = silhouettes(fond(n_passage, t), n_passage, t, 0) + rayon(t, RAYON_1, REVELE, P['clair'])
        img = zoom(img, 1.03 + .01 * t)
        return img + (60 * max(0, 1 - t / .15) if n_passage else 0)  # petit éclair au début du 2e passage
    if t < PLAN_2:  # Eris devant ses silhouettes, nom à gauche
        d = t - REVELE
        img = silhouettes(fond(n_passage, t), n_passage, t, 1)
        img = img * (1 - .6 * decaler(ombre, -12))
        img = img + LUEURS[n_passage] * np.float32(P['clair']) * .3  # contre-jour coloré autour d'Eris
        img = img * (1 - masque) + eris * masque
        c = apparition(NOMS[n_passage], t - NOM_T)
        if c is not None: img = poser(img, c)
        img = zoom(img + rayon(t, RAYON_2, PLAN_2, (255, 200, 110)), 1.02 + .012 * d, .6, .4)
        return img + 255 * max(0, 1 - d / .15) * .35  # éclair, doux (le blanc plein ne plaît pas)
    d = t - PLAN_2  # 2e plan : Eris en action, la caméra recule puis avance doucement
    action, m_action, ombre_action = ACTIONS[n_passage]
    img = fond(n_passage, t)
    img = img * (1 - ombre_action * .85) + ombre_action * .85 * np.float32(P['sombre'])  # grande forme sombre derrière
    img = img * (1 - m_action) + action * m_action
    c = apparition(SOUS_TITRES[n_passage], t - SOUS_TITRE)
    if c is not None: img = poser(img, c)
    lx, ly = P['lame'][0] * W, P['lame'][1] * H
    e = etincelle(lx, ly, t - ETINCELLE)
    if e is not None: img = poser(img + e[1], e[0])
    if t >= ETINCELLE:  # la lame tourne sur place, grossit un peu, puis fonce vers la caméra (en bas à gauche)
        f = lisse((t - P['ruee']) / .3)
        x, y = lx + (W * .12 - lx) * f, ly + (H * .95 - ly) * f
        taille = 90 + 40 * min(1, (t - ETINCELLE) / 1) + 1100 * f ** 2
        if f < 1: img = lame(img, x, y, taille, -400 * (t - ETINCELLE), P['clair'], 25 * f)
    img = zoom(img, (1.25 - .25 * lisse(d / .35)) + .012 * d, .3, .3)
    img = img + 255 * max(0, 1 - d / .15) * .35
    if n_passage: img = img * (1 - lisse((t - 8.45) / .5))  # fin : fondu au noir
    return img


def rendu(n):
    t = n / FPS
    if t >= FIN_IMAGE: return bytes(W * H * 3)
    p = min(int(t // BOUCLE), len(PASSAGES) - 1)
    img = scene(p, t - p * BOUCLE)
    h, w = WATERMARK.shape[:2]
    img[24:24 + h, W - w - 24:W - 24] = poser(img[24:24 + h, W - w - 24:W - 24], WATERMARK)
    return np.clip(img, 0, 255).astype(np.uint8).tobytes()


def _watermark():
    f = ImageFont.truetype(POLICE_WM, 34)
    m = Image.new('L', (int(f.getlength('@xefixx')) + 40, 70), 0)
    ImageDraw.Draw(m).text((20, 35), '@xefixx', font=f, fill=255, anchor='lm')
    net = np.asarray(m, np.float32) / 255
    ombre = np.asarray(m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    return np.dstack([np.repeat(net[..., None] * 255, 3, 2), np.maximum(net * .75, np.clip(ombre * 1.5, 0, 1) * .45) * 255])


def flou(a, r):
    return np.asarray(Image.fromarray((np.clip(a[..., 0], 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)),
                      np.float32)[..., None] / 255


def preparer(p):
    eris, masque, tete = placer(p['buste'], p['taille'], .58, .1)
    ombre = flou(masque, 12)
    trait = {'croix': lambda: croix(p['sombre'], p['clair']), 'vagues': lambda: vagues((215, 120, 40), (70, 30, 10))}[p['motif']]
    motifs = [trait(), anneaux((60, 38, 22), (232, 192, 95), tete), pois((150, 95, 120), (245, 230, 240))]
    action, m_action, _ = placer(p['action'], .98, .42, .04)
    forme = np.clip(decaler(flou(m_action, 30), -90, 30) * 1.4, 0, 1)  # la grande forme sombre derrière Eris, décalée
    return (eris, masque, ombre, tete), motifs, flou(masque, 40) * (1 - masque), (action, m_action, forme), \
        bloc_texte(*p['textes'][0], W * .07, H * .43, False, p['clair']), \
        bloc_texte(*p['textes'][1], W * .93, H * .2, True, p['clair']), nebuleuse(p)


import onnxruntime as _ort
SESSION = _ort.InferenceSession(str(MEDIAS / 'isnet-anime.onnx'), providers=['CPUExecutionProvider'])
PERSOS, MOTIFS, LUEURS, ACTIONS, NOMS, SOUS_TITRES, NEBULEUSES = zip(*[preparer(p) for p in PASSAGES])
WATERMARK = _watermark()
assert (len(PASSAGES) - 1) * BOUCLE + 9 == FIN_IMAGE <= FIN and all(p['ruee'] + .3 < FIN_IMAGE - BOUCLE for p in PASSAGES)

if __name__ == '__main__':
    ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-i', str(SON), '-map', '0:v', '-map', '1:a', '-af', f'atrim=0:{FIN_MUSIQUE},afade=t=out:st={FIN_MUSIQUE - .5:.2f}:d=0.5,apad',
                           '-c:v', 'libx264', '-crf', '19', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k',
                           '-movflags', '+faststart', '-t', str(FIN), SORTIE], stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for octets in pool.imap(rendu, range(int(FIN * FPS)), chunksize=6):
            ff.stdin.write(octets)
    ff.stdin.close()
    ff.wait()
    print('ok', SORTIE)
