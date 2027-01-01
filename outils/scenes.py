"""Grandes images du site (fonds, en-têtes, cartes) à partir des captures officielles 4K de Rockstar.
Source : https://www.rockstargames.com/VI/downloads (GTAVI_Screenshots.zip). Usage : python3 outils/scenes.py <dossier des .jpg 4K>"""
import os, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "")
# scène : (fichier, centre horizontal du sujet pour le mobile)
S = dict(accueil=("Jason_and_Lucia_09", .55), argent=("Lucia_Caminos_08", .5), voitures=("Jason_and_Lucia_20", .36), police=("Lucia_Caminos_14", .27), braquages=("Jason_and_Lucia_15", .38), secrets=("Leonida_Keys_07", .5),
         debuter=("Leonida_Keys_01", .55), cent=("Mount_Kalaga_National_Park_02", .5), actus=("Vice_City_22", .72), codes=("Jason_and_Lucia_02", .5), triche=("Jason_Duval_16", .4), carte=("Vice_City_27", .5), videos=("Jason_Duval_04", .37),
         matos=("Jason_Duval_01", .5), gellhorn=("Port_Gellhorn_01", .4), nuit=("Vice_City_17", .4), plage=("Vice_City_05", .5))
# carte d'appli : (fichier, gauche, haut, droite en fractions ; 16:10)
C = dict(banque=("Jason_and_Lucia_02", .1, 0, .98), bijou=("Jason_and_Lucia_04", 0, 0, .9), semer=("Vice_City_17", 0, .0, .9), meeting=("Vice_City_24", 0, 0, .9), helico=("Mount_Kalaga_National_Park_02", .1, 0, 1), avion=("Leonida_Keys_01", .1, 0, 1),
         hydro=("Grassrivers_03", .05, 0, .95), basket=("Vice_City_03", .05, 0, .95), duo=("Jason_and_Lucia_03", 0, 0, .9), police=("Jason_Duval_11", .1, 0, 1), caisse=("Jason_and_Lucia_15", 0, 0, .9), devanture=("Jason_and_Lucia_15", .1, 0, 1),
         buckme=("Raul_Bautista_02", .1, 0, 1), cle=("Jason_and_Lucia_17", .1, 0, 1), tyrone=("Port_Gellhorn_03", .1, 0, 1), coffreeau=("Leonida_Keys_04", .1, 0, 1), epave=("Leonida_Keys_07", .1, 0, 1), saber=("Jason_and_Lucia_08", .05, 0, .95), bagarre=("Lucia_Caminos_01", 0, 0, .9))
C["force"] = C.pop("bagarre")


# volets de l'arrivée : bandes hautes (ordinateur) et larges (mobile) d'une scène : (scène source, centre)
V = dict(v1=("Lucia_Caminos_14", .27), v2=("Mount_Kalaga_National_Park_02", .5), v3=("Jason_and_Lucia_15", .36), v4=("Leonida_Keys_07", .44), v5=("Vice_City_22", .78))

# photos des 6 régions (page Carte) : assets/regions/
G = {"keys": "Leonida_Keys_01", "vice-city": "Vice_City_10", "grassrivers": "Grassrivers_03", "gellhorn": "Port_Gellhorn_01", "kalaga": "Mount_Kalaga_National_Park_06", "ambrosia": "Ambrosia_02"}


def region(k):
    Image.open(os.path.join(sys.argv[1], G[k] + ".jpg")).convert("RGB").resize((1280, 720), 3).save(R + f"regions/{k}.webp", quality=76, method=5)


def volet(k):
    f, x = V[k]
    m = Image.open(os.path.join(sys.argv[1], f + ".jpg")).convert("RGB")
    w, h = m.size
    cw = h * .62
    a = min(max(x * w - cw / 2, 0), w - cw)
    m.crop((round(a), 0, round(a + cw), h)).resize((868, 1400), 3).save(R + f"scenes/{k}.webp", quality=66, method=5)
    ch = w * .42
    m.crop((round(w * .08), round(h * .08), round(w * .92), round(h * .08 + ch * .84))).resize((1000, 420), 3).save(R + f"scenes/{k}-m.webp", quality=64, method=5)


def scene(k):
    f, x = S[k]
    m = Image.open(os.path.join(sys.argv[1], f + ".jpg")).convert("RGB")
    w, h = m.size
    m.resize((2560, 1440), 3).save(R + f"scenes/{k}.webp", quality=74, method=5)
    m.resize((960, 540), 3).save(R + f"scenes/{k}-v.webp", quality=76, method=5)
    if k == "accueil":  # mobile : les deux visages et la moto, en haut de l'écran
        m.crop((round(w * .3), 0, round(w * .3) + 2000, h)).resize((1500, 1620), 3).save(R + "scenes/accueil-m.webp", quality=72, method=5)
        return
    cw = h * 9 / 17
    a = min(max(x * w - cw / 2, 0), w - cw)
    m.crop((round(a), 0, round(a + cw), h)).resize((1080, 2040), 3).save(R + f"scenes/{k}-m.webp", quality=72, method=5)


def carte(k):
    f, x0, y0, x1 = C[k]
    m = Image.open(os.path.join(sys.argv[1], f + ".jpg")).convert("RGB")
    w, h = m.size
    cw = min((x1 - x0) * w, h * 1.6)
    m.crop((round(x0 * w), round(y0 * h), round(x0 * w + cw), round(y0 * h + cw / 1.6))).resize((1120, 700), 3).save(R + f"accueil/tel/{k}.webp", quality=76, method=5)


if __name__ == "__main__":
    os.makedirs(R + "scenes", exist_ok=True)
    with ThreadPoolExecutor(6) as p:
        list(p.map(scene, S)); list(p.map(carte, C)); list(p.map(volet, V)); list(p.map(region, G))
