"""Accueil « téléphone » : fabrique les applis et leurs écrans (marqueurs S:apps, S:dock, S:ecrans, S:pins de index.html).
Une image = une vraie capture ou une image Rockstar, dans assets/accueil/tel/. Pas d'image juste ? On met une ligne sans image."""
import html, json, os, re

ROOT = os.path.dirname(os.path.abspath(__file__))
e = lambda s: html.escape(str(s))
TH, BR, CA = "guide-thrax-andrew-node-antichasse-tags-gta-6", "guide-brooks-boatworks-code-coffre-gta-6", "guide-la-cascara-motel-code-coffre-gta-6"
KE, SU = "guide-tresors-kenton-epaves-plongee-gta-6", "guide-braquer-superette-gta-6"

# appli : (nom, page complète, texte du bouton, [(image, titre, article)], [(titre, article)] sans image)
RUBRIQUES = {
    "argent": ("Argent", "gta-6-argent.html", "Tout pour gagner de l'argent", [
        ("tyrone", "Vendre ton butin au bon receleur", "guide-receleurs-tyrone-dunk-vendre-butin-gta-6"), ("paynspray", "Garder ou vendre une voiture volée", "guide-voiture-volee-tuner-vendre-garder-gta-6"),
        ("caisse", "Vider une supérette", SU), ("buckme", "Gagner de l'argent vite", "guide-gagner-argent-rapidement-gta-6"), ("coffreeau", "Les trésors des épaves", KE)],
        [("Bien gérer son argent au début", "2026-11-19-argent-debut-gta-6"), ("Le perroquet qui cache de l'argent", "2026-11-20-perroquet-argent-cache-gta-6")]),
    "voitures": ("Voitures", "actus.html?c=guide", "Tous les guides", [
        ("thrax", "Avoir la Thrax", TH), ("cle", "Voler une voiture et cloner sa clé", "guide-voler-voiture-cloner-cle-gta-6"), ("meeting", "Les voitures les plus rapides", "guide-voitures-plus-rapides-gta-6"),
        ("kit", "Les meilleures modifs", "guide-meilleures-modifs-voitures-gta-6"), ("scooter", "Se faire livrer sa voiture", "2026-11-23-scooterbros-remorquage-livraison-gta-6"), ("garage", "Garages et propriétés", "guide-garages-proprietes-gta-6")],
        [("La liste de Randy", "guide-liste-de-randy-voitures-gta-6"), ("La conduite automatique", "2026-11-25-conduite-automatique-illimitee-gta-6")]),
    "police": ("Police", "gta-6-police.html", "Tout sur la police", [
        ("police", "Semer la police", "guide-police-semer-les-flics-gta-6"), ("semer", "Ton profil criminel", "guide-profil-criminel-gta-6")],
        [("Laver le sang sur tes habits", "2026-11-26-lavabos-effacer-sang-tenues-gta-6"), ("La voiture qui te livre aux flics", "2026-11-26-voiture-coil-raiden-autopilote-police-gta-6")]),
    "braquages": ("Braquages", "actus.html?c=guide", "Tous les guides", [
        ("mur3", "Brooks : 3 codes sur un mur", BR), ("cascara", "La Cascara : le coffre 6969", CA), ("devanture", "Braquer une supérette", SU), ("banque", "Braquer une banque", "guide-braquer-banque-gta-6"),
        ("bijou", "Braquer la bijouterie", "guide-braquage-bijouterie-gta-6"), ("saber", "Choisir le bon braquage", "guide-choisir-braquage-carte-securite-butin-gta-6")],
        [("Les 39 repaires de gangs", "guide-operations-illegales-gangs-gta-6")]),
    "secrets": ("Secrets", "gta-6-easter-eggs.html#chasse", "Les {nsecrets} secrets à cocher", [
        ("trash", "Les jeux vidéo cachés", "2026-11-21-jeux-video-caches-jouables-gta-6"), ("epave", "Les 33 trésors sous la mer", KE)],
        [("La quête des ovnis", "guide-quete-ovni-aliens-gta-6"), ("Le Bigfoot et le chien en jet-ski", "2026-11-19-bigfoot-chien-jet-ski-secrets-gta-6"), ("Le portail vers Vice City 2002", "2026-11-26-portail-vice-city-2002-tommy-chemise-velo-gta-6"),
         ("La mission en enfer", "2026-11-28-mission-secrete-enfer-satan-port-gellhorn-gta-6"), ("L'appartement de Dexter", "2026-11-19-appartement-dexter-gta-6")]),
    "debuter": ("Débuter", "gta-6-debuter.html", "Tout pour bien débuter", [
        ("duo", "Garder Jason et Lucia proches", "guide-relation-jason-lucia-gta-6"), ("avion", "Piloter un avion", "2026-11-25-piloter-avion-gta-6-commandes")],
        [("Les astuces du début", "2026-11-18-astuces-debut-de-partie-gta-6"), ("Sauvegarder sa partie", "guide-sauvegarder-gta-6"), ("Se soigner", "guide-se-soigner-gta-6"), ("Les raccourcis cachés", "guide-raccourcis-caches-gta-6"),
         ("Enlever le brouillard de la carte", "guide-enlever-brouillard-carte-gta-6")]),
    "cent": ("100 %", "actus/guide-100-pourcent-gta-6.html", "Finir le jeu à 100 %", [
        ("peche", "La pêche", "guide-peche-gta-6"), ("basket", "Golf, basket : tous les défis", "guide-defis-gta-6"), ("epave", "Les épaves de Key Lento", KE), ("helico", "Avions et hélicoptères", "guide-avion-helicoptere-gta-6")],
        [("Tous les objets à collectionner", "guide-tous-les-collectibles-gta-6"), ("Les 25 sauts en parachute", "guide-base-jump-parachute-gta-6"), ("Les 18 séances de méditation", "guide-meditation-gta-6"), ("Les trophées", "guide-trophees-succes-gta-6")]),
}
# Actus et vidéos se remplissent seules. Ici : une plus belle image ou un titre plus court pour certains.
ACTUS = {TH: ("thraxrue", "Thrax d'Andrew Node : les 10 tags et le code du box"), BR: ("mur3", "Brooks Boatworks : la carte qui donne trois codes"), CA: ("cascara", "La Cascara : l'astuce quand tes poches sont pleines"),
         "guide-meilleures-modifs-voitures-gta-6": ("meeting", "Quelles modifs de voiture acheter en premier"), "2026-12-30-relation-jason-lucia-baisse-plus-vite-patch-gta-6": ("duo", "Jason et Lucia : la relation baisserait deux fois plus vite")}
VIDEOS = {"Q6RmkSW3Xdg": ("thrax", "Les 10 tags pour avoir cette Thrax"), "c5YPqBr2_n8": ("police", "Semer la police : 9 astuces, dont 1 piège"), "_PA4SFiz_q0": ("scooter", "Après un crash, le jeu te livre ta voiture"),
          "F_IPymUy13s": ("caisse", "1 925 $ en 20 s dans une supérette"), "NlnG4OaCvYs": ("epave", "33 trésors cachés dans des épaves"), "KE9PViIg3NM": ("cle", "Le prix de chaque voiture avant de la voler"), "d_yVwWGP76Y": ("mur3", "Une carte au mur donne 3 codes de coffres")}
# Codes de triche qui ont une vraie image du jeu (id de codes.json : image). Les filtres ont un aperçu fabriqué (f-<id>.webp).
TRICHE_IMG = {"argent": "buckme", "chaleur": "semer", "recherche": "police", "chute": "chute", "thrax": "thrax", "hydroglisseur": "hydro", "force-attaque": "force"}
CATS = [("joueur", "Joueur"), ("combat", "Combat"), ("vehicule", "Véhicules"), ("monde", "Monde"), ("filtre", "Filtres")]

DPAD = '<svg viewBox="0 0 256 256" aria-hidden="true"><path fill="currentColor" d="M98 34a12 12 0 0 1 12-12h36a12 12 0 0 1 12 12v64h64a12 12 0 0 1 12 12v36a12 12 0 0 1-12 12h-64v64a12 12 0 0 1-12 12h-36a12 12 0 0 1-12-12v-64H34a12 12 0 0 1-12-12v-36a12 12 0 0 1 12-12h64z"/><path fill="#FF3D7F" d="m128 42 17 24h-34zM128 214l-17-24h34zM42 128l24-17v34zM214 128l-24 17v-34z"/></svg>'
CAGOULE = '<svg viewBox="0 0 256 256" aria-hidden="true"><path fill="#F4ECE0" d="M128 20c-52 0-82 38-82 92v46c0 20 6 34 16 46l10 32h112l10-32c10-12 16-26 16-46v-46c0-54-30-92-82-92"/><path fill="#17131F" d="M70 100c0-12 9-19 21-17 24 4 50 4 74 0 12-2 21 5 21 17 0 22-14 34-32 34-12 0-19-5-26-5s-14 5-26 5c-18 0-32-12-32-34"/><circle cx="97" cy="108" r="9" fill="#F4ECE0"/><circle cx="159" cy="108" r="9" fill="#F4ECE0"/><path d="M106 176h44" stroke="#17131F" stroke-width="13" stroke-linecap="round"/></svg>'
FLECHE = '<svg viewBox="0 0 20 20" aria-hidden="true" style="transform:rotate(%ddeg)"><path d="M10 2.5 17 10h-4v7H7v-7H3z"/></svg>'
ANGLE = {"haut": 0, "droite": 90, "bas": 180, "gauche": 270}


def ic(n):
    return open(os.path.join(ROOT, "assets/accueil/tel/ic", n + ".svg"), encoding="utf-8").read().replace("<svg ", '<svg fill="currentColor" aria-hidden="true" ')


def im(n):
    if "/" in n:
        assert os.path.exists(os.path.join(ROOT, n)), ("accueil : image introuvable", n)
        return f'<img src="{e(n)}" alt="" loading="lazy" decoding="async">'
    assert os.path.exists(os.path.join(ROOT, f"assets/accueil/tel/{n}.webp")), ("accueil : image introuvable", n)
    return f'<img src="/assets/accueil/tel/{n}.webp" alt="" loading="lazy" decoding="async" width="1120" height="700">'


def blocs(arts, secrets, vids):
    """Rend {marqueur: html}. vids = vidéos déjà sorties, la plus récente d'abord."""
    J = lambda n: json.load(open(os.path.join(ROOT, n), encoding="utf-8"))
    lieux, codes, by = J("codes-lieux.json")["lieux"], J("codes.json")["codes"], {a["slug"]: a for a in arts}
    def art(s):
        assert s in by, ("accueil : article introuvable", s)
        return f"actus/{e(s)}.html"
    pave = '<span class="pave">' + "".join(f'<i{" class=on" if k == 4 else ""}></i>' for k in range(9)) + "</span>"
    icones = {"codes": pave, "triche": DPAD, "carte": f'<span class="epingle">{ic("map-pin")}</span>', "videos": ic("play"), "argent": '<b class="tx">$</b>', "voitures": ic("car-profile"), "police": ic("siren"),
              "braquages": CAGOULE, "secrets": ic("alien"), "debuter": ic("graduation-cap"), "cent": '<b class="tx p">100</b>', "actus": ic("newspaper")}
    yt = "https://www.youtube.com/@gtastucevice"
    pages = {k: (v[0], v[1]) for k, v in RUBRIQUES.items()} | {"codes": ("Codes", "gta-6-codes-coffres.html"), "triche": ("Triche", "gta-6-codes-triche.html"), "carte": ("Carte", "gta-6-carte.html"), "videos": ("Vidéos", yt), "actus": ("Actus", "actus.html")}
    app = lambda k: f'<a class="app" href="{e(pages[k][1])}" data-app="{k}"><span class="ic i-{k}">{icones[k]}</span><span class="nm">{pages[k][0]}</span></a>'
    ext = lambda h: ' target="_blank" rel="noopener"' if h.startswith("http") else ""
    ct = lambda i, t, h, x="": f'<a class="ct" href="{e(h)}"{ext(h)}{x}>{im(i)}<b>{e(t)}</b></a>'
    bt = lambda h, t: f'<a class="bt" href="{e(h)}"{ext(h)}>{e(t)}</a>'
    ecr = lambda k, corps, brut=False: (f'<section class="ecran" id="e-{k}" hidden aria-label="{pages[k][0]}"><header{"" if brut else f' class="ph" style="background-image:url(/assets/scenes/{k}-v.webp)"'}><button class="ret" type="button" aria-label="Retour à l\'écran d\'accueil"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 4 7 12l8 8"/></svg></button><h2 tabindex="-1">{pages[k][0]}</h2></header>'
                                        + (corps if brut else f'<div class="cont">{corps}</div>') + "</section>\n")
    out = ""
    for k, (_, page, bouton, cartes, lignes) in RUBRIQUES.items():
        out += ecr(k, '<div class="gr">' + "".join(ct(i, t, art(s)) for i, t, s in cartes) + '</div><ul class="li">' + "".join(f'<li><a href="{art(s)}">{e(t)}</a></li>' for t, s in lignes) + "</ul>" + bt(page, bouton.format(nsecrets=len(secrets))))
    # Actus : les 6 plus récentes
    connus = {s: (i, t) for v in RUBRIQUES.values() for i, t, s in v[3]} | ACTUS
    out += ecr("actus", '<div class="gr">' + "".join(ct(*(connus.get(a["slug"]) or (a["img"], a["title"])), art(a["slug"]), f' data-jour="{a["date"][:10]}"') for a in arts[:6]) + "</div>" + bt("actus.html", "Toutes les actus"))
    # Vidéos : les 6 dernières sorties
    def vid(v):
        i, t = VIDEOS.get(v["id"]) or (by.get(os.path.basename(v["page"])[:-5], {}).get("img", "assets/partage.jpg"), v["title"])
        return ct(i, t, "https://www.youtube.com/watch?v=" + v["id"])
    out += ecr("videos", '<div class="gr">' + "".join(map(vid, vids[:6])) + "</div>" + bt(yt, "Toute la chaîne YouTube"))
    # Codes : trois photos, puis la liste complète (écrite par app.js depuis data.js)
    cd = lambda i, n, o, c, s: f'<a class="cd" href="{art(s)}">{im(i)}<span><b>{n}</b><small>{o}</small></span><strong>{c}</strong></a>'
    out += ecr("codes", cd("brooks", "Brooks Boatworks", "Port Gellhorn, à l'étage", "6823", BR) + cd("cascara", "La Cascara Motel", "Port Gellhorn, dernier étage", "6969", CA) + cd("noflush", "Box de No Flusher", "Celui de la Thrax", "8554013", TH)
               + '<h3 class="ss">Tous les lieux</h3><input class="ch2" id="q-codes" type="search" placeholder="Nom du lieu ou quartier" aria-label="Filtrer les codes" autocomplete="off"><div class="og" id="zones"></div><div id="l-codes"></div>' + bt("gta-6-codes-coffres.html", "Toutes les fiches"))
    out += ecr("carte", '<div class="mapbox" id="mapbox"><div class="mw"><img src="/assets/accueil/img/carte.webp" loading="lazy" width="1354" height="1891" alt="Carte de Leonida" draggable="false"></div><div class="zoom"><button type="button" data-z="1.6" aria-label="Zoomer">+</button><button type="button" data-z=".625" aria-label="Dézoomer">−</button></div><div class="card" id="mcard" hidden></div></div>'
               + '<div class="pied">' + bt("gta-6-carte.html", "La grande carte interactive") + "</div>", True)
    # Triche
    seq = lambda c: f'<span class="sq" role="img" aria-label="{", ".join(c["code"])}">' + "".join(FLECHE % ANGLE[x] for x in c["code"]) + "</span>"
    fiche = lambda c, i="": f'<article class="tr{"" if i else " sans"}" id="t-{c["id"]}">{im(i) if i else ""}<h3>{e(c["name"])}</h3>{seq(c)}<p>{e(c["effect"])}</p></article>'
    t = ('<p class="ch">Sors le téléphone du jeu, maintiens L1 + R1 (LB + RB sur Xbox) et tape les flèches.<br><b>Sauvegarde avant :</b> un code bloque les trophées et la sauvegarde.</p>'
         '<div class="og" id="cats">' + "".join(f'<button type="button" data-c="{a}" aria-pressed="{"true" if a == "joueur" else "false"}">{b}</button>' for a, b in CATS) + "</div>")
    for cat, _ in CATS:
        tous = [c for c in codes if c["cat"] == cat]
        img = {c["id"]: f"f-{c['id']}" if cat == "filtre" else TRICHE_IMG.get(c["id"]) for c in tous}
        avec, sans = [c for c in tous if img[c["id"]]], [c for c in tous if not img[c["id"]]]
        t += f'<div class="pan" data-p="{cat}"{"" if cat == "joueur" else " hidden"}>'
        if cat == "filtre":
            t += "<p class=\"note\">Aperçus fabriqués par nous sur une image du jeu. Les vraies captures viendront avec notre vidéo.</p>"
        t += "".join(fiche(c, img[c["id"]]) for c in avec)
        if avec and sans:
            t += "<p class=\"note\">Pas encore d'image du jeu pour ceux-là :</p>"
        t += "".join(fiche(c) for c in sans) + "</div>"
    assert {c["cat"] for c in codes} == {a for a, _ in CATS}, "accueil : catégorie de triche inconnue"
    out += ecr("triche", t + bt("gta-6-codes-triche.html", "Comment débloquer chaque code"))
    out = re.sub(r"(?<=[\w»)]) ([:?!%$;])(?=[ <,.])", "\u00a0\\1", out)
    pins = [l for l in lieux if l.get("x") is not None]
    return {"apps": "".join(map(app, ["argent", "voitures", "police", "braquages", "secrets", "debuter", "cent", "actus"])), "dock": "".join(map(app, ["codes", "triche", "carte", "videos"])), "ecrans": out,
            "pins": "".join(f'<i style="left:{l["x"] / 13.54:.1f}%;top:{l["y"] / 18.91:.1f}%"></i>' for l in pins), "nlieux": str(len(pins))}
