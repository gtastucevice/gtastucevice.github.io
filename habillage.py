"""Habillage commun « téléphone » de toutes les pages sauf l'accueil : barre du haut, grande photo, dock, pied de page.
Style : assets/tel.css (chargé en dernier). Les icônes viennent de l'accueil (index.html), une seule source."""
import html, os, re

ROOT = os.path.dirname(os.path.abspath(__file__))
e = lambda s: html.escape(str(s), quote=True)
_h = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
ICO = {k: re.search(rf'<span class="ic i-{k}">(.*?)</span><span class="nm">', _h, re.S)[1] for k in
       ("codes", "triche", "carte", "actus", "argent", "voitures", "police", "braquages", "secrets", "debuter", "cent")}
ICO["home"] = '<img src="/assets/vico/tete.svg" alt="" width="46" height="40">'
ICO["matos"] = '<svg viewBox="0 0 24 24"><path d="M7.5 6h9a5.5 5.5 0 0 1 5.3 6.9l-1 3.7a2.6 2.6 0 0 1-4.5 1L14.6 15.5H9.4L7.7 17.6a2.6 2.6 0 0 1-4.5-1l-1-3.7A5.5 5.5 0 0 1 7.5 6Z"/></svg>'
RETOUR = '<svg class="t" viewBox="0 0 24 24" aria-hidden="true"><path d="M15 4 7 12l8 8"/></svg>'
LOUPE = '<svg class="t" viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/></svg>'
NOMS = {"codes": "Codes", "triche": "Triche", "carte": "Carte", "actus": "Actus", "argent": "Argent", "voitures": "Voitures", "police": "Police", "braquages": "Braquages",
        "secrets": "Secrets", "debuter": "Débuter", "cent": "100 %", "matos": "Matos"}
# page : (icône, nom dans la barre, scène de assets/scenes/ en haut de page ; None = pas de photo)
PAGES = {"gta-6-codes-coffres.html": ("codes", "Codes", "codes"), "gta-6-codes-triche.html": ("triche", "Triche", "triche"), "gta-6-carte.html": ("carte", "Carte", None),
         "gta-6-easter-eggs.html": ("secrets", "Secrets", "secrets"), "gta-6-argent.html": ("argent", "Argent", "argent"), "gta-6-police.html": ("police", "Police", "police"),
         "gta-6-debuter.html": ("debuter", "Débuter", "debuter"), "actus.html": ("actus", "Actus", "actus"), "matos.html": ("matos", "Matos", "matos"),
         "gta-6-idees-cadeaux.html": ("matos", "Cadeaux", "accueil"), "gta-6-faq.html": ("home", "Questions", "cent"), "a-propos.html": ("home", "Le site", "nuit"),
         "contact.html": ("home", "Contact", "plage"), "mentions-legales.html": ("home", "Mentions légales", None), "recherche.html": ("home", "Recherche", None)}
# article : premier mot trouvé dans l'adresse -> appli de la barre
SLUGS = [("trophees", "cent"), ("100-pourcent", "cent"), ("collectibles", "cent"), ("defis", "cent"), ("thrax", "voitures"), ("voiture", "voitures"), ("scooterbros", "voitures"), ("garage", "voitures"), ("moto", "voitures"),
         ("braqu", "braquages"), ("coffre", "braquages"), ("gangs", "braquages"), ("receleurs", "braquages"), ("police", "police"), ("profil-criminel", "police"), ("carte", "carte")]
SUJETS = {"gta-6-argent": "argent", "gta-6-police": "police", "gta-6-debuter": "debuter", "gta-6-easter-eggs": "secrets", "gta-6-carte": "carte"}
# articles illustrés par une capture (trop petite pour une photo plein écran) : scène officielle au même sujet, la capture reste juste dessous
SCENES = [("brooks", "gellhorn"), ("cascara", "gellhorn"), ("receleurs", "gellhorn"), ("epaves", "secrets"), ("jeux-video", "nuit"), ("voiture", "voitures"), ("thrax", "voitures"), ("scooterbros", "voitures"), ("", "braquages")]


def app_article(a):
    if a["cat"] in ("actu", "drama", "test"):
        return "actus"
    for m, k in SLUGS:
        if m in a["slug"]:
            return k
    return SUJETS.get((a.get("topics") or [""])[0], "actus")


def scene_article(a):
    return next(s for m, s in SCENES if m in a["slug"]) if "/captures/" in a["img"] else None


def barre(prefix="", icone="home", nom=""):
    return (f'<header class="bar"><a class="rt" href="{prefix}index.html" aria-label="Retour à l\'accueil">{RETOUR}</a><span class="ic i-{icone}" aria-hidden="true">{ICO[icone]}</span><b>{e(nom)}</b>'
            f'<a class="marque" href="{prefix}index.html"><img src="/assets/vico/tete.svg" alt="" width="34" height="30"><span>GTASTUCE <i>VICE</i></span></a>'
            f'<a class="lp" href="{prefix}recherche.html" aria-label="Rechercher">{LOUPE}</a></header>')


def affiche(h1, scene=None, img="", texte="", petit=False):
    """Grande photo nette, titre dessus, coupée en biais. scene : nom dans assets/scenes/ ; sinon img = balise déjà prête."""
    if scene:
        img = (f'<picture><source media="(max-width:819px)" srcset="/assets/scenes/{scene}-m.webp"><img src="/assets/scenes/{scene}.webp" alt="" width="2560" height="1440" fetchpriority="high"></picture>')
    return (f'<div class="aff{" pt" if petit else ""}"><div class="ap">{img}</div><div class="at"><h1>{h1}</h1>' + (f"<p>{texte}</p>" if texte else "") + "</div></div>")


def dock(page):
    cur = PAGES.get(page, ("actus",))[0] if page != "recherche.html" else ""
    return ('<nav class="dock" aria-label="Navigation rapide">' + "".join(
        f'<a href="{h}"{" aria-current=\"page\"" if k == cur and k != "home" else ""}><span class="ic i-{k}" aria-hidden="true">{ICO[k]}</span><span>{n}</span></a>'
        for k, n, h in (("home", "Accueil", "/index.html"), ("codes", "Codes", "/gta-6-codes-coffres.html"), ("triche", "Triche", "/gta-6-codes-triche.html"), ("carte", "Carte", "/gta-6-carte.html"), ("actus", "Actus", "/actus.html"))) + "</nav>")


def pied(prefix=""):
    L = lambda t, l: f'<nav aria-label="{t}"><p class="ft">{t}</p>' + "".join(f'<a href="{prefix}{h}">{n}</a>' for h, n in l) + "</nav>"
    return ('<div class="wrap"><div class="fc">'
            + L("Le jeu", [("actus.html", "Actus"), ("actus.html?c=guide", "Guides"), ("gta-6-carte.html", "Carte"), ("gta-6-codes-coffres.html", "Codes"), ("gta-6-codes-triche.html", "Triche"), ("gta-6-easter-eggs.html", "Secrets")])
            + L("Les sujets", [("gta-6-argent.html", "Argent"), ("gta-6-police.html", "Police"), ("gta-6-debuter.html", "Bien débuter"), ("gta-6-faq.html", "FAQ"), ("matos.html", "Matos"), ("gta-6-idees-cadeaux.html", "Idées cadeaux")])
            + L("Le site", [("a-propos.html", "Qui sommes-nous"), ("contact.html", "Contact"), ("recherche.html", "Rechercher"), ("index.html#newsletter", "Newsletter"), ("mentions-legales.html", "Mentions légales"), ("mentions-legales.html#confidentialite", "Confidentialité")])
            + '<nav aria-label="Nous suivre"><p class="ft">Nous suivre</p><a href="https://www.youtube.com/@gtastucevice" rel="noopener">YouTube</a><a href="https://www.tiktok.com/@gtastucevice" rel="noopener">TikTok</a><a href="https://www.instagram.com/gtastucevice/" rel="noopener">Instagram</a></nav></div>'
            '<small>Site de fans non officiel. Non affilié à Rockstar Games ni à Take-Two Interactive. Grand Theft Auto et les éléments associés sont des marques de Take-Two Interactive. Images : Rockstar Games (captures officielles), sauf mention contraire.</small>'
            '<button class="motion-toggle" type="button" aria-pressed="false">Couper les animations</button></div>')
