# edits

Montage automatique d'edits vidéo (1080×1080, 60 i/s) à partir d'images et d'un son : coupes calées sur les battements, étalonnage ciné, texte 3D, effets différents à chaque coupe. Scripts Python + FFmpeg.

## Les edits

| Script | Style |
| --- | --- |
| `monter_edit.py` | L'edit de base, avec toute la palette d'effets (voir [STYLES.md](STYLES.md)) |
| `monter_typo.py` | Photos empilées, nom qui se construit, phrases mot par mot |
| `monter_solo.py` | Illustrations, compteur de personnages, nuage « fiction » |
| `monter_haters.py` | Mème avec commentaires façon TikTok |
| `monter_biographie.py` | Biographie d'un personnage en photos |
| `monter_crayon.py` | Dessins au crayon, très peu de coupes |
| `monter_bd.py` | BD noir et blanc |
| `monter_fiche.py` | Fiche de personnage façon jeu vidéo |
| `monter_ironie.py` | Légendes « WORST WIFE » / vérité en rouge, coupes en traînées de flou |
| `monter_silhouettes.py` | Silhouettes à motifs japonais qui s'empilent, puis Eris devant (16:9) |
| `monter_nebuleuse.py` | Silhouettes à motifs sur une nébuleuse, Eris et son nom en gros, lame qui fonce sur la caméra (16:9) |
| `monter_panneaux.py` | Grille de panneaux qui se remplissent, puis plans délavés, « BOOM », passages bleu et nuit (carré) |
| `monter_meilleure.py` | Mème « i wonder what's the best waifu oat 🧐 » : les concurrentes défilent, la réponse est Eris (carré) |
| `monter_poubelle.py` | Mème « which waifu is better than Eris » : chaque concurrente « IS DEAD », yeux barrés de noir (carré) |
| `monter_isekai.py` | Edit à paroles « me and my bro… ching that mediatalk slay », compteur « -3 → -24 » (carré) |
| `monter_note10.py` | Mème « what would you rate yourself? » puis « what a 10/10 actually looks like » (carré) |
| `monter_mix.py` | Enchaîne les passages des edits aimés |
| `animer_image.py` | Anime une image fixe (cheveux dans le vent) |

[STYLES.md](STYLES.md) garde le catalogue des styles analysés, ce qui marche et ce qui ne marche pas.

## Utilisation

Il faut Python 3, FFmpeg, et les modules `numpy` et `Pillow` :

```
pip install numpy pillow
```

`monter_silhouettes.py` et `monter_nebuleuse.py` demandent en plus `pip install onnxruntime` et le modèle de détourage dans `medias/` (voir le haut du script).

Les images et le son vont dans le dossier `medias/`, à côté des scripts. Ce dossier n'est jamais envoyé sur GitHub : les médias restent sur ton ordinateur.

```
python3 monter_edit.py sortie.mp4               # monte l'edit
python3 monter_edit.py --battements son.mp3     # trouve les battements d'un nouveau son
```

Chaque script dit en tête de fichier quels médias il attend.
