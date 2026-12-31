"""Découpe un fond de quartier dans assets/carte-tuiles/ (couleurs d'origine de la carte Rockstar).
Usage : python3 outils/fond_quartier.py x y largeur hauteur sortie.webp   (repère 1354x1891, tuiles de 64 unités, 8 px l'unité)"""
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
x, y, w, h = map(int, sys.argv[1:5])
im = Image.new("RGB", (w * 8, h * 8))
for i in range(x // 64, (x + w) // 64 + 1):
    for j in range(y // 64, (y + h) // 64 + 1):
        with Image.open(os.path.join(ROOT, "assets/carte-tuiles", f"{i}-{j}.webp")) as t:
            im.paste(t.convert("RGB"), ((i * 64 - x) * 8, (j * 64 - y) * 8))
im.save(sys.argv[5], quality=82, method=6)
