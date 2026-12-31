#!/usr/bin/env python3
"""Génère une vraie page HTML par article (dossier actus/) + sitemap.xml + robots.txt.

Usage : python3 build.py   (à lancer après chaque modification de articles.json)
La mise en forme reprend les styles de actus.html : une seule source de style.
"""
import hashlib, html, json, os, re, struct
from datetime import datetime, timezone
try:
    from PIL import Image  # facultatif : sert à créer les vignettes
except ImportError:  # pragma: no cover
    Image = None

BASE = "https://gtastucevice.fr"
ROOT = os.path.dirname(os.path.abspath(__file__))
CATS = {"actu": "Actu", "test": "Tests", "astuce": "Astuces", "secret": "Secrets", "drama": "Drama", "guide": "Guides"}
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]

e = lambda s: html.escape(str(s), quote=True)
_ML = re.compile(r'\[([^\]]+)\]\((https?://[^)\s]+)\)')
def ml(s):
    # texte échappé, avec liens de sources [texte](https://…) rendus en <a>
    return _ML.sub(lambda m: f'<a href="{m.group(2)}" target="_blank" rel="noopener">{m.group(1)}</a>', e(s))


def fr_date(iso):
    d = datetime.fromisoformat(iso)
    return f"{d.day} {MOIS[d.month - 1]} {d.year}"


def styles():
    src = open(os.path.join(ROOT, "actus.html"), encoding="utf-8").read()
    return "\n".join(re.findall(r"<style>.*?</style>", src, re.S))


# ---------- Images : dimensions + vignettes (le mobile chargeait des JPEG 1280 px pour des vignettes de 104 px) ----------
def jpeg_size(path):
    """(largeur, hauteur) d'un JPEG sans dépendance ; None si inconnu."""
    try:
        with open(path, "rb") as f:
            if f.read(2) != b"\xff\xd8":
                return None
            while True:
                m = f.read(2)
                if len(m) < 2 or m[0] != 0xFF:
                    return None
                ln = struct.unpack(">H", f.read(2))[0]
                if m[1] in (0xC0, 0xC1, 0xC2):
                    h, w = struct.unpack(">xHH", f.read(5))
                    return w, h
                f.seek(ln - 2, 1)
    except OSError:
        return None


THUMB_W = (480, 800)


def thumbs(src):
    """Crée (si besoin) assets/thumbs/<nom>-480.jpg et -800.jpg ; renvoie [(chemin, largeur)]."""
    full = os.path.join(ROOT, src)
    size = jpeg_size(full)
    if not size or not src.endswith(".jpg"):
        return [], size
    out = []
    stem = os.path.splitext(os.path.basename(src))[0]
    for w in THUMB_W:
        if w >= size[0]:
            continue
        rel = f"assets/thumbs/{stem}-{w}.jpg"
        dst = os.path.join(ROOT, rel)
        if Image and (not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(full)):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            im = Image.open(full).convert("RGB")
            im.resize((w, round(size[1] * w / size[0])), Image.LANCZOS).save(dst, "JPEG", quality=78, optimize=True, progressive=True)
        if os.path.exists(dst):
            out.append((rel, w))
    return out, size


SIZES = {"post": "(max-width:640px) 104px, 360px", "mini": "120px", "lead": "(max-width:860px) 100vw, 720px",
         "hero": "(max-width:800px) 100vw, 760px", "search": "(max-width:640px) 104px, 180px", "egg": "(max-width:640px) 100vw, 420px"}


def img_html(src, prefix="", kind="post", alt="", lazy=True, priority=False, extra=""):
    tl, size = thumbs(src)
    attrs = [f'src="{prefix}{e(src)}"', f'alt="{e(alt)}"']
    if tl and size:
        attrs.append('srcset="' + ", ".join(f"{prefix}{e(r)} {w}w" for r, w in tl) + f', {prefix}{e(src)} {size[0]}w"')
        attrs.append(f'sizes="{SIZES[kind]}"')
    if size:
        attrs.append(f'width="{size[0]}" height="{size[1]}"')
    if lazy and not priority:
        attrs.append('loading="lazy"')
    if priority:
        attrs.append('fetchpriority="high"')
    attrs.append('decoding="async"')
    return f"<img {' '.join(attrs)}{extra}>"


# ---------- Texte d'un article (le corps peut contenir des intertitres, étapes et tableaux de commandes) ----------
def text_of(a):
    out = [a["title"], a["chapo"], a.get("quick", "")]
    for b in a["body"]:
        if isinstance(b, str):
            out.append(b)
        elif "h2" in b:
            out.append(b["h2"])
        elif "steps" in b:
            out += [s["t"] + " " + s["d"] for s in b["steps"]]
        elif "controls" in b:
            out += [" ".join(r) for r in b["controls"]["rows"]]
        elif "table" in b:
            out += [" ".join(r) for r in b["table"]["rows"]]
    return " ".join(out)


def trim(s, n=155):
    s = " ".join(str(s).split())
    if len(s) <= n:
        return s
    cut = s[: n - 1].rsplit(" ", 1)[0].rstrip(" ,;:")
    return cut + "…"


def short_title(t, n=62):
    """Titre court pour Google (~60 caractères) quand l'article n'a pas de champ "seo"."""
    if len(t) <= n:
        return t
    head = t.split(" : ")[0]
    if 25 <= len(head) <= n:
        return head
    cut = t[:n].rsplit(" ", 1)[0].rstrip(" ,;:(–-")
    for w in (" et", " ou", " de", " du", " des", " la", " le", " les", " à", " en", " :"):
        if cut.endswith(w):
            cut = cut[: -len(w)].rstrip(" ,;:(")
    if cut.count("«") > cut.count("»"):
        cut = cut[: cut.rfind("«")].rstrip(" ,;:(")
        for w in (" sur les", " une loi", " et", " de", " des", " la", " le", " les"):
            if cut.endswith(w):
                cut = cut[: -len(w)].rstrip(" ,;:(")
    return cut


def title_tag(t):
    """Ajoute « – GTASTUCE VICE » seulement si le titre reste lisible en entier dans Google (~65 caractères)."""
    t = short_title(t)
    full = f"{t} – GTASTUCE VICE"
    return full if len(full) <= 65 else t


# ---------- Statuts des secrets : une seule définition pour toutes les surfaces ----------
STATUS = {
    "confirme": ("Confirmé par une source", "Vu en jeu et documenté (capture, vidéo ou guide précis) par au moins une source identifiée. Ça ne veut pas dire qu'on l'a refait nous-mêmes."),
    "rumeur": ("Rumeur", "Rapporté par des joueurs ou un média, sans preuve vérifiable pour l'instant."),
    "a-tester": ("À tester", "Décrit par une source, mais l'emplacement exact ou la façon de le déclencher reste à vérifier en jeu."),
}
EGG_ST = {k: v[0] for k, v in STATUS.items()}


def status_badge(s):
    return f'<span class="st st-{e(s)}">{e(EGG_ST.get(s, s))}</span>'


def legend_html(open_=False):
    rows = "".join(f"<dt>{status_badge(k)}</dt><dd>{e(d)}</dd>" for k, (_, d) in STATUS.items())
    return (f'<details class="st-legend" data-status-legend{" open" if open_ else ""}><summary>Que veulent dire les statuts ?</summary>'
            f'<dl>{rows}</dl><p>La mention <strong>« Testé par nous »</strong> n\'apparaît que si l\'équipe l\'a refait en jeu. '
            'Une source citée n\'est pas un test.</p></details>')


def tested_html(x):
    if x.get("teste"):
        return f'<span class="tested yes">Testé par nous le {fr_date(x["teste"])}</span>'
    return '<span class="tested">Pas encore refait par nous</span>'


# ---------- En-tête et pied de page : un seul modèle pour toutes les pages ----------
SEARCH_ICO = '<svg class="ico" viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5" fill="none" stroke="currentColor" stroke-width="2.6"/><path d="M15.5 15.5L21 21" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"/></svg>'


def nav_html(prefix="", current=""):
    cur = lambda h: ' aria-current="page"' if h == current else ""
    return (f'<nav class="mainnav" aria-label="Navigation principale">\n'
            f'<a class="tb-dup" href="{prefix}actus.html"{cur("actus.html")}>Actus</a>\n'
            f'<a href="{prefix}index.html#guides">Guides</a>\n'
            f'<a class="tb-dup" href="{prefix}gta-6-carte.html"{cur("gta-6-carte.html")}>Carte</a>\n'
            f'<a class="tb-dup" href="{prefix}gta-6-easter-eggs.html"{cur("gta-6-easter-eggs.html")}>Secrets</a>\n'
            f'<a href="{prefix}{LIEUX_SLUG}.html"{cur(LIEUX_SLUG + ".html")}>Codes</a>\n'
            f'<a href="{prefix}gta-6-codes-triche.html"{cur("gta-6-codes-triche.html")}>Triche</a>\n'
            f'<a href="{prefix}matos.html"{cur("matos.html")}>Matos</a>\n'
            f'<a class="nav-search tb-dup" href="{prefix}recherche.html" aria-label="Rechercher"{cur("recherche.html")}>{SEARCH_ICO}<span>Rechercher</span></a>\n'
            f'<a class="btn" href="{prefix}index.html#newsletter">Newsletter</a>\n</nav>')


def footer_inner(prefix=""):
    return (f'<div class="wrap">\n<div>\n<a class="brand" href="{prefix}index.html"><b>GTASTUCE</b><i>Vice</i></a>\n'
            '<p class="f-social">Suis GTASTUCE VICE : <a href="https://www.youtube.com/@gtastucevice" rel="noopener">YouTube</a> · <a href="https://www.tiktok.com/@gtastucevice" rel="noopener">TikTok</a> · <a href="https://www.instagram.com/gtastucevice/" rel="noopener">Instagram</a></p>\n'
            '<small>Site de fans non officiel. Non affilié à Rockstar Games ni à Take-Two Interactive. Grand Theft Auto et les éléments associés sont des marques de Take-Two Interactive. Images : Rockstar Games (captures officielles), sauf mention contraire.</small>\n'
            '</div>\n<nav aria-label="Liens légaux">\n'
            f'<a href="{prefix}gta-6-faq.html">FAQ</a>\n<a href="{prefix}a-propos.html">Qui sommes-nous</a>\n<a href="{prefix}contact.html">Contact</a>\n'
            f'<a href="{prefix}mentions-legales.html">Mentions légales</a>\n<a href="{prefix}mentions-legales.html#confidentialite">Confidentialité</a>\n'
            '<button class="motion-toggle" type="button" aria-pressed="false">Couper les animations</button>\n'
            '</nav>\n</div>')


VICO_TAGS = {"secret": "LE SECRET DE VICO", "astuce": "L'ASTUCE DE VICO", "verifier": "VICO VÉRIFIE"}


def vico_box(a):
    """Encadré de Vico dans un article : "vico": {"type": "secret|astuce|verifier", "text": "..."}"""
    v = a.get("vico")
    if not v:
        return ""
    t = v.get("type", "astuce"); assert t in VICO_TAGS, (a["slug"], t)
    return (f'<div class="vico-box v-{t}"><img src="../assets/vico/tete.svg" alt="" width="64" height="56">'
            f'<div><span class="tag">{VICO_TAGS[t]}</span><p>{e(v["text"])}</p></div></div>')


def header_html(prefix="", current=""):
    return (f'<header>\n<div class="wrap">\n<a class="brand" href="{prefix}index.html" aria-label="GTASTUCE VICE, accueil"><img class="vico" src="{prefix}assets/vico/tete.svg" alt="" width="46" height="40"><b>GTASTUCE</b><i>Vice</i></a>\n'
            f'{nav_html(prefix, current)}\n</div>\n</header>')


def footer_html(prefix=""):
    return f"<footer>\n{footer_inner(prefix)}\n</footer>"

# Vignettes YouTube : articles (EXTRA_CSS) et pages sujets
VGRID_CSS = """<style>
.vgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,200px));gap:14px}
.yt{margin:0}.yt-play,.yt iframe{display:block;position:relative;width:100%;aspect-ratio:9/16;border:0;border-radius:12px;overflow:hidden;background:#000;padding:0;cursor:pointer}
.yt-play img{width:100%;height:100%;object-fit:cover}
.yt-btn{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:58px;height:58px;border-radius:50%;background:#FF3EA5;color:#fff;font-size:24px;line-height:58px;text-align:center}
.yt figcaption{margin-top:6px;font-size:13px;line-height:1.3}.yt figcaption a{color:var(--white,#fff)}
</style>"""
EXTRA_CSS = VGRID_CSS + """<style>
.vcomp{background:#3a2a66;color:#EDE6FF}.vingame{display:inline-block;background:#FFD23F;color:#1A0F33;font-weight:700;font-size:12px;padding:2px 9px;border-radius:999px;margin-left:8px}
.related{margin-top:40px}
.related h2{font-family:'Archivo Black',sans-serif;font-weight:400;font-size:24px;margin:0 0 14px}
.c-guide{background:#B9A7FF}
.cta{margin-top:28px;padding:20px;border-radius:16px;background:linear-gradient(135deg,#2A0F4A,#6B1E6E);border:1px solid var(--line)}
.cta p{margin:0 0 12px;font-size:16px}
.cta .socials{margin:12px 0 0;font-size:14px}
.cta .socials a,.hublinks a{color:var(--teal,#2EE6D6);font-weight:700}
.hublinks{margin:16px 0 0;font-size:15px}
.srcs h2{margin:0 0 8px;font-family:Inter,system-ui,sans-serif;font-weight:700;font-size:15px;text-transform:uppercase;letter-spacing:2px;color:var(--teal)}
.related .post h3{margin:0;font-size:17px;line-height:1.3}
.affbox{margin:28px 0;padding:20px;border-radius:16px;background:var(--night2,#21104A);border:1px solid var(--line)}
.affbox h2{margin:0 0 6px;font-family:'Archivo Black',sans-serif;font-weight:400;font-size:20px;line-height:1.2}
.affbox p{margin:0 0 14px}
.affbox .alinks{display:flex;flex-wrap:wrap;gap:10px}
.affbox .alinks a{display:inline-flex;align-items:center;min-height:44px;padding:0 16px;border-radius:12px;border:1px solid var(--line);color:var(--white,#fff);text-decoration:none;font-weight:700}
.affbox .alinks a.main{background:var(--pink,#FF3EA5);border-color:transparent}
.affbox .adisc{margin:12px 0 0;font-size:12px;color:var(--mute,#8F84B8)}
.vids{margin:0 0 26px;padding:18px;border-radius:16px;background:var(--night2,#21104A);border:1px solid var(--line)}
.vids h2{margin:0 0 4px;font-family:'Archivo Black',sans-serif;font-weight:400;font-size:20px}
.vids-intro,.vids-more{margin:0 0 12px;font-size:15px}.vids-more{margin:12px 0 0}.vids-more a{color:var(--teal,#2EE6D6);font-weight:700}
</style>"""

# Style des blocs « garages » et « liens », ajouté seulement aux articles qui les utilisent
BLOC_CSS = """<style>
.gmaps{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:0 0 6px}.gmaps figure{margin:0}.gmaps svg{display:block;width:100%;height:auto;border-radius:14px;border:1px solid var(--line)}
.gmaps figcaption{margin-top:6px;font-size:13px;line-height:1.35;color:var(--soft,#C9BFE8)}@media(max-width:640px){.gmaps{grid-template-columns:1fr}}
.pmap .map{position:relative;height:auto;margin:0 0 14px;background:#170A33;border:1px solid var(--line);border-radius:18px;padding:0 0 10px;overflow:hidden}.pmap .map svg{display:block;width:100%;max-width:none;height:auto;background:#08B0CC}
.pmap .map figcaption{margin-top:10px;padding:0 12px;font-size:13px;color:#A99BD6;text-align:center}.pmap .map-ctrl{position:static;flex-direction:row;justify-content:center;padding:10px}.pmap .ppt circle{stroke:#170A33;stroke-width:4}.pmap .ppt text{font:800 22px Inter,sans-serif;fill:#170A33}.pmap .ppt:hover circle,.pmap .ppt:focus-visible circle{stroke:#fff}
.pliste{list-style:none;margin:0 0 22px;padding:0;display:grid;gap:10px 22px}.pliste li{display:grid;grid-template-columns:36px 1fr;gap:12px;align-items:start;margin:0;padding:8px;border-radius:12px;scroll-margin-top:90px}.pliste li:target{background:#33185F}
.pliste b{width:36px;height:36px;border-radius:50%;color:#170A33;font:800 16px/36px Inter,sans-serif;text-align:center}.pliste strong{display:block}.pliste span{font-size:15px;line-height:1.45}@media(min-width:760px){.pliste{grid-template-columns:1fr 1fr}}
.liens{margin:0 0 18px;padding-left:20px}.liens li{padding:6px 0}.liens a{color:var(--teal,#2EE6D6);font-weight:700}
</style>"""


# ---------- Images d'illustration ajoutées automatiquement dans les articles longs (moins de « mur de texte ») ----------
ILLUS = {
    "assets/rs_police_pont.jpg": ("Course-poursuite avec la police sur un pont de Vice City", "police flic étoile recherch poursuite semer fuite arrêt"),
    "assets/rs_grassrivers_poursuite.jpg": ("Pick-up poursuivi par la police dans les marais de Grassrivers", "police poursuite marais grassrivers fuite hélico"),
    "assets/rs_grassrivers_alligators.jpg": ("Alligators dans les marais de Grassrivers", "alligator marais grassrivers faune animaux bigfoot chasse"),
    "assets/rs_grassrivers_hydroglisseur.jpg": ("Hydroglisseur dans les marais", "hydroglisseur bateau marais grassrivers pelican"),
    "assets/rs_grassrivers_pilotis.jpg": ("Restaurants sur pilotis à Grassrivers", "grassrivers pilotis restaurant lieu crabe"),
    "assets/rs_jason_lucia_braquage.jpg": ("Jason et Lucia devant un coffre-fort", "braquage argent coffre billet banque cash dollars"),
    "assets/rs_jason_lucia_voiture.jpg": ("Jason et Lucia en décapotable", "voiture conduite duo jason lucia décapotable"),
    "assets/rs_jason_lucia.jpg": ("Jason et Lucia", "jason lucia personnage histoire duo"),
    "assets/rs_kalaga_canyon_motos.jpg": ("Motos sur une route de Mount Kalaga", "moto route kalaga canyon conduite course"),
    "assets/rs_kalaga_helico_news.jpg": ("Hélicoptère au-dessus des collines", "hélico hélicoptère avion collines kalaga"),
    "assets/rs_kalaga_kayak.jpg": ("Kayak sous un pont ferroviaire", "kayak nature activité rivière kalaga"),
    "assets/rs_keys_aerien.jpg": ("Hydravion au-dessus des Leonida Keys", "keys hydravion avion île pont carte"),
    "assets/rs_keys_bar.jpg": ("Bar de plage dans les Keys", "bar boire keys plage manger soigner"),
    "assets/rs_keys_bateaux_fete.jpg": ("Fête en bateaux et jet-skis", "bateau jet-ski fête mer chien pêche large"),
    "assets/rs_keys_plongee.jpg": ("Plongée près d'un récif", "plongée plonger épave trésor sous l'eau récif"),
    "assets/rs_leonida_iguane.jpg": ("Iguane, île au loin", "iguane faune animal oiseau scanner wain détail"),
    "assets/rs_portgellhorn_motel.jpg": ("Motel néon de Port Gellhorn", "port gellhorn motel nuit planque dormir"),
    "assets/rs_portgellhorn_banlieue.jpg": ("Quartier de mobil-homes à Port Gellhorn", "port gellhorn campagne quartier maison"),
    "assets/rs_vicecity_car.jpg": ("Voiture dans une rue de Vice City", "voiture véhicule garage conduire"),
    "assets/rs_vicecity_meeting_voitures.jpg": ("Meeting de voitures custom à Vice City", "voiture tuning custom personnalisation randy rare garage"),
    "assets/rs_vicecity_gas_nuit.jpg": ("Station-service néon de nuit", "station essence supérette magasin nuit zombix"),
    "assets/rs_vicecity_marina.jpg": ("Marina de Vice City", "marina bateau yacht argent luxe pêche ponton"),
    "assets/rs_vicecity_neon_nuit.jpg": ("Vice Beach de nuit", "nuit néon boîte club radio musique fête police flic"),
    "assets/rs_vicecity_centre_nuit.jpg": ("Centre-ville de Vice City la nuit", "ville nuit activité centre arcade"),
    "assets/rs_vicecity_plage.jpg": ("Plage de Vice City", "plage soleil détente"),
    "assets/rs_vicecity_piscine_hotel.jpg": ("Piscine d'hôtel vue du ciel", "hôtel luxe piscine propriété maison"),
    "assets/rs_vicecity_quartier.jpg": ("Quartier d'hôtels de Vice City", "quartier ville lieu exploration carte"),
    "assets/rs_vicecity_rue_fresques.jpg": ("Rue sous l'autoroute, fresques et motos", "rue moto quartier gang"),
    "assets/rs_vicecity_skyline_nuit.jpg": ("Skyline de Vice City la nuit", "vice city skyline carte nuit"),
    "assets/rs_vicecity_tour_helico.jpg": ("Tours de Vice City au crépuscule", "tour vice city hélico antenne"),
    "assets/rs_vicecity_sign.jpg": ("Panneau Vice City au coucher du soleil", "sortie précommande patch disque ventes"),
    "assets/captures/peche-gta-6-ferrer-bateau.jpg": ("On mouline depuis le bateau, au large des Keys", "pêche pêcher poisson canne leurre"),
    "assets/captures/plongee-gta-6-epave-keys.jpg": ("Une épave au fond des Leonida Keys", "épave plongée trésor sous l'eau"),
    "assets/captures/carte-gta-6-key-lento-kenton.jpg": ("Key Lento sur la carte du jeu", "carte key lento keys map"),
}


def pick_illus(a, ctx, used):
    words = (ctx + " " + a["title"]).lower()
    ranked = []
    for f, (alt, kw) in ILLUS.items():
        if f in used or not os.path.exists(os.path.join(ROOT, f)):
            continue
        score = sum(2 if k in ctx.lower() else 1 for k in kw.split() if k in words)
        ranked.append((score, int(hashlib.md5((a["slug"] + f).encode()).hexdigest()[:6], 16), f))
    ranked.sort(reverse=True)
    return ranked[0][2] if ranked and ranked[0][0] >= 2 else None


def illus_html(f):
    alt = ILLUS[f][0]
    cr = CAPTURE_CREDIT if "/captures/" in f else "Image : Rockstar Games"
    return (f'<figure class="capt illus">{img_html(f, "../", "hero", alt)}'
            f'<figcaption>{e(alt)} · <span>{cr}</span></figcaption></figure>')


def garages():
    """Garages de modification (lieux.json, cat "garage"), dans l'ordre de leur numéro."""
    lieux = json.load(open(os.path.join(ROOT, "lieux.json"), encoding="utf-8"))
    return sorted((l for l in lieux if l["cat"] == "garage"), key=lambda l: l["n"])


def table_html(t):
    """Tableau simple, empilé en fiches sur mobile (style .hubtop) : {"cols": [...], "rows": [[...]], "note": "..."}"""
    c = t["cols"]
    rows = "".join(f'<tr><th scope="row">{e(r[0])}</th>' + "".join(f'<td data-l="{e(c[i])}">{e(v)}</td>' for i, v in enumerate(r[1:], 1)) + "</tr>" for r in t["rows"])
    note = f'<p class="hubnote">{e(t["note"])}</p>' if t.get("note") else ""
    return ('<div class="hubtop"><table><thead><tr>' + "".join(f'<th scope="col">{e(x)}</th>' for x in c) + f"</tr></thead><tbody>{rows}</tbody></table></div>{note}")


def garages_html():
    """Carte numérotée des garages (Leonida + zoom sur Vice City) et tableau assorti."""
    gs = garages()
    def pin(x, y, r, txt, title):
        return (f'<g transform="translate({x} {y})"><title>{e(title)}</title><circle r="{r}" fill="#FFE45C" stroke="#160A2C" stroke-width="{r / 7:.1f}"/>'
                f'<text y="{r * .37:.1f}" text-anchor="middle" font-family="Inter,sans-serif" font-weight="800" font-size="{r * 1.05:.0f}" fill="#160A2C">{e(txt)}</text></g>')
    def fig(vb, pins, label, cap):
        return (f'<figure><svg viewBox="{vb}" role="img" aria-label="{e(label)}"><image href="../assets/carte-leonida-officielle.jpg" width="1354" height="1891"/>{pins}</svg>'
                f"<figcaption>{e(cap)}</figcaption></figure>")
    vc = [g for g in gs if g["zone"] == "vice-city"]
    hors = [g for g in gs if g["zone"] != "vice-city"]
    box = (755, 790, 330, 490)
    cadre = (f'<rect x="{box[0]}" y="{box[1]}" width="{box[2]}" height="{box[3]}" rx="14" fill="none" stroke="#FFE45C" stroke-width="7"/>'
             + pin(box[0] + box[2] / 2, box[1] + box[3] / 2, 52, f'{vc[0]["n"]}-{vc[-1]["n"]}', "Vice City : voir le zoom"))
    big = "".join(pin(g["rx"], g["ry"], 34, str(g["n"]), g["title"]) for g in hors)
    zoom = "".join(pin(g["rx"], g["ry"], 14, str(g["n"]), g["title"]) for g in vc)
    maps = ('<div class="gmaps">'
            + fig("240 320 900 1400", cadre + big, "Carte de Leonida avec les garages hors de Vice City", f'Leonida : garages {hors[0]["n"]} à {hors[-1]["n"]}. Le cadre jaune est agrandi dans la carte de Vice City.')
            + fig(" ".join(map(str, box)), zoom, "Zoom sur Vice City avec ses garages", f'Vice City : garages {vc[0]["n"]} à {vc[-1]["n"]}.')
            + '</div><p class="hubnote">Carte officielle : Rockstar Games. Repères ajoutés par GTASTUCE VICE, placés dans le bon quartier (pas à la rue près).</p>')
    return maps + table_html({"cols": ["Garage", "Où", "Spécialité", "Vas-y pour"],
                              "rows": [[f'{g["n"]}. {g["title"]}', g["ou"], g["spec"], g["pour"]] for g in gs]})


def points_html(b):
    """Carte zoomable d'un quartier avec des points numérotés et leur liste : {"points": [{n, nom, ou, x, y, c}], "cadre": [x, y, l, h] (repère 1354x1891), "fond": "assets/....webp", "titre", "legende"}.
    Fond découpé dans assets/carte-tuiles/ par outils/fond_quartier.py, couleurs d'origine."""
    X0, Y0, W, H = b["cadre"]
    ctrl = ('<div class="map-ctrl" role="group" aria-label="Zoom de la carte"><button type="button" data-zoom="in" aria-label="Zoomer">+</button>'
            '<button type="button" data-zoom="out" aria-label="Dézoomer">−</button><button type="button" data-zoom="reset" aria-label="Voir toute la carte">⟲</button>'
            '<button type="button" data-zoom="full" aria-label="Plein écran" title="Plein écran">⛶</button></div>')
    pins, items = [], []
    for q in b["points"]:
        c, i = q.get("c", "#FFE45C"), "pt-" + str(q["n"]).lower()
        pins.append(f'<a class="ppt" href="#{i}" transform="translate({q["x"] - X0:.1f} {q["y"] - Y0:.1f})" aria-label="{e(str(q["n"]))}, {e(q["nom"])}"><title>{e(q["nom"])}</title>'
                    f'<g class="pg"><circle r="21" fill="{c}"/><text y="8" text-anchor="middle">{e(str(q["n"]))}</text></g></a>')
        items.append(f'<li id="{i}"><b style="background:{c}">{e(str(q["n"]))}</b><span><strong>{e(q["nom"])}</strong>{e(q["ou"])}</span></li>')
    return (f'<div class="pmap"><figure class="map" data-map data-fin="1" data-min="0.35">{ctrl}<svg viewBox="0 0 {W} {H}" role="group" aria-label="{e(b["titre"])}">'
            f'<image href="/{b["fond"]}" width="{W}" height="{H}" preserveAspectRatio="none"/>{"".join(pins)}</svg>'
            f'<figcaption>{e(b["legende"])}</figcaption></figure><ol class="pliste">{"".join(items)}</ol></div>')


RV_FORMES = {  # silhouettes (92 x 60) pour les voitures sans capture
    "super": "M8 41 Q9 34 24 32 Q38 21 52 21 Q64 22 72 31 Q83 33 85 39 L84 43 H76 A7.5 7.5 0 0 0 61 43 H32 A7.5 7.5 0 0 0 17 43 H9 Z M36 31 H63 Q58 25 51 25 Q43 25 36 31 Z",
    "coupe": "M7 41 Q7 33 22 31 L35 21 H56 L69 30 Q84 31 85 37 L84 43 H76 A7.5 7.5 0 0 0 61 43 H32 A7.5 7.5 0 0 0 17 43 H8 Z M30 30 H46 V24 H37 Z M49 30 H63 L55 24 H49 Z",
    "suv": "M8 43 V30 L24 27 L33 15 H72 Q78 15 80 27 L84 31 V43 H77 A8 8 0 0 0 61 43 H33 A8 8 0 0 0 17 43 Z M30 27 H50 V19 H36 Z M54 27 H74 L72 19 H54 Z",
}


def randy_html():
    """Carte des voitures de Randy (voitures-randy.json) : est de la carte officielle en HD, point exact + vignette (capture ou silhouette) reliée par un trait, fiche au clic, liste complète dessous."""
    d = json.load(open(os.path.join(ROOT, "voitures-randy.json"), encoding="utf-8"))
    X0, Y0, W, H = 690, 290, 560, 1130  # zone couverte par carte-leonida-est-hd.webp, dans le repère 1354x1891 de la carte officielle
    TW, TH, PH = 92, 82, 60  # vignette : largeur, hauteur, hauteur de la photo

    def repere(v, nom, dessin):
        """Point à l'endroit exact, trait, vignette centrée en (dx, dy)."""
        x, y = v["dx"] - TW / 2, v["dy"] - TH / 2
        taille = ' textLength="84" lengthAdjust="spacingAndGlyphs"' if len(nom) > 9 else ""
        return (f'<g class="pg"><line class="tr" x2="{v["dx"]}" y2="{v["dy"]}"/><circle class="dot" r="6"/>'
                f'<g class="tuile" transform="translate({x:g} {y:g})"><rect class="fd" width="{TW}" height="{TH}" rx="9"/>{dessin}'
                f'<text x="{TW / 2:g}" y="{TH - 6}" text-anchor="middle"{taille}>{e(nom)}</text><rect class="bd" width="{TW}" height="{TH}" rx="9"/></g></g>')

    traits, items = [], []
    for v in d["voitures"]:
        k = ("fixe" if v["fixe"] else "varie") + ("" if v["exact"] else " rv-approx")
        photo = f'/assets/voitures/randy-{v["photo"]}.jpg' if v["photo"] else ""
        dessin = (f'<image href="{photo}" width="{TW}" height="{PH}" preserveAspectRatio="xMidYMid slice" clip-path="url(#rv-clip)"/>' if photo
                  else f'<path class="sil" fill-rule="evenodd" d="{RV_FORMES[v["forme"]]}"/><circle class="sil" cx="24.5" cy="44" r="5.5"/><circle class="sil" cx="68.5" cy="44" r="5.5"/>')
        traits.append(f'<a class="spot rv-{k}" href="#randy-{v["n"]}" data-n="{v["n"]}" transform="translate({v["x"] - X0} {v["y"] - Y0})" aria-label="{e(v["nom"])}, {e(v["quartier"])}">'
                      + repere(v, v["court"], dessin) + '</a>')
        items.append(f'<li id="randy-{v["n"]}" class="rv-{k}">'
                     + (f'<img src="{photo}" width="480" height="320" loading="lazy" alt="{e(v["nom"])} dans GTA 6">' if photo else "")
                     + f'<h3><i>{v["n"]}</i>{e(v["nom"])}</h3>'
                     f'<p><strong>{e(v["quartier"])}.</strong> {e(v["ou"])}</p>'
                     + (f'<p>Sinon : {e(v["alt"])}.</p>' if v["alt"] else "")
                     + (f'<p>{e(v["note"])}</p>' if v["note"] else "")
                     + ("" if v["exact"] else '<p>Point placé à quelques rues près.</p>')
                     + f'<p class="rv-paie">Paie : {e(v["paie"] or "pas de montant fiable pour l’instant")}</p></li>')
    r = d["randy"]
    traits.append(f'<g class="spot rv-randy" transform="translate({r["x"] - X0} {r["y"] - Y0})"><title>Randy, {e(r["nom"])} ({e(r["quartier"])})</title>'
                  + repere(r, "Randy", '<path class="sil" fill-rule="evenodd" d="M16 52 V26 L46 11 L76 26 V52 Z M27 52 H65 V32 H27 Z M31 36 H61 V40 H31 Z M31 44 H61 V48 H31 Z"/>') + '</g>')
    ctrl = ('<div class="map-ctrl" role="group" aria-label="Zoom de la carte"><button type="button" data-zoom="in" aria-label="Zoomer">+</button>'
            '<button type="button" data-zoom="out" aria-label="Dézoomer">−</button><button type="button" data-zoom="reset" aria-label="Voir toute la carte">⟲</button>'
            '<button type="button" data-zoom="full" aria-label="Plein écran" title="Plein écran">⛶</button></div>')
    modifs = "guide-meilleures-modifs-voitures-gta-6.html"
    lien = (f'<p>Tu gardes une de ces voitures ? <a href="{modifs}">Les meilleures modifs et où les faire</a>.</p>'
            if any(x["slug"] + ".html" == modifs for x in json.load(open(os.path.join(ROOT, "articles.json"), encoding="utf-8"))) else "")
    return ('<div class="randy"><p class="rv-leg"><span class="rv-fixe"><i></i>Lieu fixe</span><span class="rv-varie"><i></i>Peut varier</span><span class="rv-randy"><i></i>Randy (livraison)</span></p>'
            f'<figure class="map" data-map data-tuiles>{ctrl}<svg viewBox="0 0 {W} {H}" role="group" aria-label="Carte de l\'est de Leonida avec les 22 voitures de Randy">'
            f'<defs><clipPath id="rv-clip"><path d="M0 {PH} V9 A9 9 0 0 1 9 0 H{TW - 9} A9 9 0 0 1 {TW} 9 V{PH} Z"/></clipPath></defs>'
            f'<image data-hd="/assets/carte-leonida-est-zoom.webp" href="/assets/carte-leonida-est-hd.webp" width="{W}" height="{H}" preserveAspectRatio="none"/>{"".join(traits)}</svg>'
            '<figcaption>Carte officielle : Rockstar Games. Captures en jeu et repères : GTASTUCE VICE. Une silhouette remplace les voitures pas encore photographiées.</figcaption></figure>'
            '<div class="spot-info" aria-live="polite"><p class="si-hint">Touche une voiture pour voir où elle est. Zoome pour séparer celles qui sont côte à côte.</p></div>'
            f'<ol class="rv-list">{"".join(items)}</ol>{lien}</div>'
            '<script>(function(){var R=document.querySelector(".randy"),box=R.querySelector(".spot-info");R.querySelectorAll("a.spot").forEach(function(a){a.addEventListener("click",function(ev){'
            'ev.preventDefault();R.querySelectorAll(".spot.on").forEach(function(x){x.classList.remove("on")});a.classList.add("on");a.parentNode.appendChild(a);'
            'var li=document.getElementById("randy-"+a.dataset.n);box.className="spot-info "+li.className;box.innerHTML=li.innerHTML;'
            'if(!document.documentElement.classList.contains("map-open"))box.scrollIntoView({block:"nearest",behavior:"smooth"});});});})();</script>')


def body_html(a):
    """Corps d'article : paragraphes, intertitres (sommaire auto), étapes numérotées, tableau de commandes PS5/Xbox."""
    out, toc, n = [], [], 0
    texts = sum(1 for b in a["body"] if isinstance(b, str) or "steps" in b)
    budget = 0 if texts < 4 or a.get("illus") is False else 1 if texts < 8 else 2 if texts < 13 else 3
    used = {a.get("img")} | {b["capture"] for b in a["body"] if isinstance(b, dict) and "capture" in b}
    since = 0
    def maybe(ctx, need):
        nonlocal budget, since
        if budget > 0 and since >= need:
            f = pick_illus(a, ctx, used)
            if f:
                used.add(f); budget -= 1; since = 0
                out.append(illus_html(f))
    for b in a["body"]:
        if isinstance(b, dict) and ("capture" in b or "controls" in b):
            since = 0
        if isinstance(b, dict) and "h2" in b:
            maybe(b["h2"], 3)
        if isinstance(b, str):
            out.append(f"<p>{ml(b)}</p>")
            since += 1
            maybe(b, 4)
        elif "h2" in b:
            n += 1
            sid = f"s{n}"
            toc.append((sid, b["h2"]))
            out.append(f'<h2 class="sec2" id="{sid}">{e(b["h2"])}</h2>')
        elif "steps" in b:
            out.append('<ol class="steps">' + "".join(f"<li><strong>{e(s['t'])}</strong>{ml(s['d'])}</li>" for s in b["steps"]) + "</ol>")
            since += 2
        elif "retenir" in b:  # tableau « À retenir » : {"retenir": [["Où", "..."], ["Prix", "..."]]}
            rows = "".join(f'<tr><th scope="row">{e(r[0])}</th><td>{e(r[1])}</td></tr>' for r in b["retenir"])
            out.append(f'<div class="retenir"><p class="rt">À retenir</p><table>{rows}</table></div>')
        elif "capture" in b:  # capture en jeu (PS5) : {"capture": "assets/captures/x.jpg", "legende": "...", "credit": "..."}
            leg = e(b.get("legende", ""))
            cr = e(b.get("credit", CAPTURE_CREDIT))
            out.append(f'<figure class="capt">{img_html(b["capture"], "../", "hero", b.get("legende", ""))}'
                       f'<figcaption>{leg}{" · " if leg else ""}<span>{cr}</span></figcaption></figure>')
        elif "table" in b:
            out.append(table_html(b["table"]))
            since = 0
        elif "garages" in b:  # carte + tableau des garages de modification (lieux.json)
            out.append(garages_html())
            since = 0
        elif "liens" in b:  # liens internes : {"liens": [["Texte", "slug-ou-page"], ...]}
            for _, u in b["liens"]:
                assert os.path.exists(os.path.join(ROOT, "actus", u.split("#")[0])), ("liens : page introuvable", u)
            out.append('<ul class="liens">' + "".join(f'<li><a href="{e(u)}">{e(t)}</a></li>' for t, u in b["liens"]) + "</ul>")
        elif b.get("codes") == "gangs":
            out.append(codes_gangs_table())
            since = 0
        elif "points" in b:  # carte d'un quartier avec points numérotés
            out.append(points_html(b))
            since = 0
        elif b.get("carte") == "randy":
            out.append(randy_html())
        elif "controls" in b:
            c = b["controls"]
            rows = "".join(f'<tr><th scope="row">{e(r[0])}</th><td data-label="PS5">{e(r[1])}</td><td data-label="Xbox">{e(r[2])}</td></tr>' for r in c["rows"])
            out.append(f'<div class="ctrl-wrap"><table class="controls"><caption>{e(c["caption"])}</caption>'
                       f'<thead><tr><th scope="col">Action</th><th scope="col">PS5</th><th scope="col">Xbox</th></tr></thead><tbody>{rows}</tbody></table></div>')
    toc_html = ""
    if len(toc) >= 3:
        toc_html = ('<nav class="toc" aria-labelledby="toc-t"><h2 id="toc-t">Sommaire</h2><ol>'
                    + "".join(f'<li><a href="#{sid}">{e(h)}</a></li>' for sid, h in toc) + "</ol></nav>")
    return toc_html, "".join(out)


GAMEPLAY = ("guide", "astuce", "secret")

# ---------- Encart « matos / cadeaux » en bas des articles (liens affiliés Amazon) ----------
# Choix automatique : "tech" pour les articles sur la console (stockage, réglages, plantages), "none" pour les dramas,
# "fan" sinon. Un article peut forcer son encart avec le champ "aff": "fan" | "tech" | "none".
AFF_TECH_WORDS = ("plantage", "reglages", "xbox-one", "heure-de-sortie", "psn", "60-fps", "sans-disque", "telecharg", "stockage")
AFF_FAN_WORDS = ("cadeau", "collector", "edition", "manette", "dualsense", "casque", "poster", "precommande")
NOEL_FIN = "2026-12-25"
AFF_DISC_SHORT = ('<p class="adisc">Liens affiliés Amazon : si tu achètes après avoir cliqué, GTASTUCE VICE touche une petite commission, '
                  'sans que ça te coûte plus cher. En tant que Partenaire Amazon, nous réalisons un bénéfice sur les achats remplissant les conditions requises.</p>')


def aff_link(label, q, track, main=False):
    cls = ' class="main"' if main else ""
    return (f'<a{cls} href="{amazon(q)}" target="_blank" rel="sponsored noopener" '
            f'data-goatcounter-click="aff-{track}" data-goatcounter-title="{e(label)}">{e(label)}<span class="sr-only"> (Amazon, lien affilié)</span></a>')


def aff_box(a, prefix="../"):
    kind = a.get("aff")
    if not kind:
        # D3 (17/12) : encart seulement quand l'achat est le sujet de la page ; jamais au milieu d'un guide de jeu
        if a["cat"] == "drama":
            kind = "none"
        elif any(w in a["slug"] for w in AFF_TECH_WORDS):
            kind = "tech"
        elif any(w in a["slug"] for w in AFF_FAN_WORDS):
            kind = "fan"
        else:
            kind = "none"
    if kind == "none":
        return ""
    if kind == "tech":
        return ('<aside class="affbox" aria-labelledby="aff-t"><h2 id="aff-t">Plus de place pour GTA 6&nbsp;?</h2>'
                '<p>Le jeu remplit vite la console. Un SSD M.2 sur PS5 ou une carte d\'extension sur Xbox Series règle le problème sans désinstaller tes autres jeux.</p>'
                '<div class="alinks">' + aff_link("SSD compatibles PS5", "ssd m.2 nvme pcie 4.0 dissipateur ps5 1to", "ssd", True)
                + aff_link("Cartes d'extension Xbox", "carte extension stockage xbox series 1to", "xbox-carte")
                + f'<a href="{prefix}matos.html#ssd">Les critères à vérifier</a></div>{AFF_DISC_SHORT}</aside>')
    if datetime.now(timezone.utc).strftime("%Y-%m-%d") <= NOEL_FIN:
        return ('<aside class="affbox" aria-labelledby="aff-t"><h2 id="aff-t">Un cadeau GTA 6 pour Noël&nbsp;?</h2>'
                '<p>Le jeu, la manette DualSense édition limitée GTA VI, une carte PlayStation Store ou Xbox : on a fait la liste, avec ce qu\'il faut vérifier avant d\'acheter.</p>'
                f'<div class="alinks"><a class="main" href="{prefix}gta-6-idees-cadeaux.html" data-goatcounter-click="aff-cadeaux">Les idées cadeaux GTA 6</a>'
                + aff_link("DualSense GTA VI", "manette dualsense gta 6 blanche edition limitee", "dualsense-gta")
                + aff_link("GTA 6 sur PS5", "gta 6 ps5", "jeu-ps5") + f"</div>{AFF_DISC_SHORT}</aside>")
    return ('<aside class="affbox" aria-labelledby="aff-t"><h2 id="aff-t">Bien équipé pour Leonida</h2>'
            '<p>Une deuxième manette chargée, un casque pour les radios, de la place pour le jeu : notre sélection, avec les critères à vérifier.</p>'
            f'<div class="alinks"><a class="main" href="{prefix}matos.html" data-goatcounter-click="aff-matos">Le matos GTA 6</a>'
            + aff_link("DualSense GTA VI", "manette dualsense gta 6 blanche edition limitee", "dualsense-gta")
            + aff_link("Casques PS5", "casque gaming ps5 sans fil", "casque") + f"</div>{AFF_DISC_SHORT}</aside>")



# ---------- Vidéos YouTube (videos.json) ----------
# Chaque Short : {"id", "date", "title", "page" (page du site vers laquelle pointe la description YouTube),
# "embed" (facultatif : slugs d'articles où l'intégrer ; par défaut l'article de "page" s'il est dans actus/)}.
def load_videos():
    p = os.path.join(ROOT, "videos.json")
    vids = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []
    vids = [v for v in vids if not v.get("publie") or datetime.fromisoformat(v["publie"]) <= datetime.now(timezone.utc)]  # vidéo programmée : pas de lien avant sa sortie
    by_slug = {}
    for v in vids:
        assert re.fullmatch(r"[A-Za-z0-9_-]{11}", v["id"]), v["id"]
        assert os.path.exists(os.path.join(ROOT, v["page"])), (v["id"], v["page"])
        emb = v.get("embed")
        if emb is None:
            emb = [v["page"][6:-5]] if v["page"].startswith("actus/") else []
        for slug in emb:
            by_slug.setdefault(slug, []).append(v)
    for slug in by_slug:
        by_slug[slug].sort(key=lambda v: v["date"], reverse=True)
    return vids, by_slug


VIDEOS, VIDEOS_BY_SLUG = load_videos()


def vgrid_html(vids):
    return '<div class="vgrid">' + "".join(
        f'<figure class="yt"><button type="button" class="yt-play" data-yt="{v["id"]}" aria-label="Lire la vidéo : {e(v["title"])}">'
        f'<img src="https://i.ytimg.com/vi/{v["id"]}/hqdefault.jpg" alt="" loading="lazy" width="480" height="360"><span class="yt-btn" aria-hidden="true">▶</span></button>'
        f'<figcaption><a href="https://www.youtube.com/shorts/{v["id"]}" target="_blank" rel="noopener">{e(v["title"])}</a></figcaption></figure>'
        for v in vids) + "</div>"


def hub_videos(h, arts, n=6):
    """Tutos en vidéo d'une page sujet : les plus récents dont l'article porte ce sujet (ou qui pointent vers la page)."""
    slugs = {a["slug"] for a in arts if h["slug"] in a.get("topics", [])[:1]}
    vids = [v for v in VIDEOS if v["page"] == h["slug"] + ".html" or v["page"][6:-5] in slugs]
    return sorted(vids, key=lambda v: v["date"], reverse=True)[:n]


def videos_html(a):
    vids = VIDEOS_BY_SLUG.get(a["slug"], [])[:3]
    if not vids:
        return ""
    titre = "En vidéo" if len(vids) == 1 else "En vidéo (Shorts)"
    return (f'<section class="vids" aria-labelledby="vid-t"><h2 id="vid-t" class="h3">{titre}</h2>'
            f'<p class="vids-intro">L\'essentiel en moins d\'une minute, puis tout le détail juste en dessous :</p>{vgrid_html(vids)}'
            f'<p class="vids-more"><a href="https://www.youtube.com/@gtastucevice?sub_confirmation=1" target="_blank" rel="noopener">Abonne-toi à la chaîne YouTube</a> : une astuce par jour.</p></section>')


def videos_ld(a, url):
    return [{"@context": "https://schema.org", "@type": "VideoObject", "name": v["title"],
             "description": f'{v["title"]}. Short de GTASTUCE VICE, le détail est dans l\'article.',
             "thumbnailUrl": [f'https://i.ytimg.com/vi/{v["id"]}/hqdefault.jpg'],
             "uploadDate": v["date"] + "T18:00:00+01:00",
             "embedUrl": f'https://www.youtube-nocookie.com/embed/{v["id"]}',
             "contentUrl": f'https://www.youtube.com/shorts/{v["id"]}',
             "isPartOf": url}
            for v in VIDEOS_BY_SLUG.get(a["slug"], [])[:3]]


def page(a, arts, css, secrets_by_id):
    url = f"{BASE}/actus/{a['slug']}.html"
    img_abs = f"{BASE}/{a['img']}"
    size = jpeg_size(os.path.join(ROOT, a["img"]))
    cat = CATS.get(a["cat"], a["cat"])
    desc = a.get("desc") or trim(a["chapo"])
    toc_html, body = body_html(a)
    bloc_css = "\n" + BLOC_CSS if any(isinstance(b, dict) and ("garages" in b or "liens" in b or "points" in b) for b in a["body"]) else ""
    quick = f'<section class="quick" aria-labelledby="q-t"><h2 id="q-t">Réponse rapide</h2><p>{e(a["quick"])}</p></section>' if a.get("quick") else ""
    srcs = "".join(f'<li><a href="{e(s["u"])}" target="_blank" rel="noopener">{e(s["t"])}</a></li>' for s in a["sources"])
    verif = ""
    own = [b for b in a["body"] if isinstance(b, dict) and b.get("capture")] or (a.get("credit", "").startswith("Capture en jeu") and a["img"].startswith("assets/captures/"))
    if a["cat"] in GAMEPLAY:
        if a.get("teste"):
            verif = f'<p class="verif"><strong>Testé par nous en jeu :</strong> oui, sur PS5, le {fr_date(a["teste"])}.</p>'
        elif own and a["sources"]:
            verif = '<p class="verif"><strong>Testé par nous en jeu :</strong> en partie. Les captures viennent de nos parties sur PS5 ; le reste s\'appuie sur les sources ci-dessus.</p>'
        elif own:
            verif = '<p class="verif"><strong>Testé par nous en jeu :</strong> oui, sur PS5 : les captures de cet article viennent de nos parties.</p>'
        else:
            verif = '<p class="verif"><strong>Testé par nous en jeu :</strong> pas encore. Les infos viennent des sources ci-dessus ; on mettra la page à jour après vérification.</p>'
    badge = ""
    if a["cat"] in GAMEPLAY:
        if a.get("teste"):
            badge = '<span class="vingame" title="Preuve de Roméo : captures ou extraits de ses parties sur PS5">📸 Testé en jeu</span>'
        else:
            badge = '<span class="vingame vcomp" title="Page construite à partir de sources citées, pas encore testée en jeu par Roméo">📚 Compilé depuis les sources</span>'
    sbox = ""
    ids = [i for i in a.get("secrets", []) if i in secrets_by_id]
    if ids:
        items = "".join(f'<li>{status_badge(secrets_by_id[i]["status"])}<a href="../gta-6-easter-eggs.html#egg-{e(i)}">{e(secrets_by_id[i]["title"])}</a>{tested_html(secrets_by_id[i])}</li>' for i in ids)
        sbox = (f'<section class="statusbox" aria-labelledby="sb-t"><h2 id="sb-t">Le statut des secrets de cet article</h2><ul>{items}</ul>'
                f'{legend_html()}</section>')
    upd = f'<p class="updated">Mis à jour le {fr_date(a.get("updated") or a["date"])}</p>'
    # « À lire aussi » : d'abord les articles du même sujet (champ topics), puis même rubrique, puis les plus récents
    # (meilleur maillage interne que « les 3 derniers de la rubrique »).
    tops = a.get("topics", [])
    def _score(x):
        xt = x.get("topics", [])
        return (3 if tops[:1] and xt[:1] == tops[:1] else 0) + len(set(tops) & set(xt)) + (1 if x["cat"] == a["cat"] else 0)
    cands = [x for x in arts if x["slug"] != a["slug"]]
    rel = sorted(cands, key=_score, reverse=True)[:3]  # tri stable : à score égal, le plus récent d'abord
    hubs_of = [h for t in tops for h in HUBS if h["slug"] == t]
    hub_links = ("<p class=\"hublinks\">Tout le dossier : " + " · ".join(f'<a href="../{h["slug"]}.html">{e(h["nav"])}</a>' for h in hubs_of) + "</p>") if hubs_of else ""
    rel_html = "".join(
        f'<a class="post" href="{e(x["slug"])}.html">{img_html(x["img"], "../")}<div class="b"><div class="meta"><span class="cat c-{e(x["cat"])}">{e(CATS.get(x["cat"], x["cat"]))}</span><span>{fr_date(x["date"])}</span></div><h3>{e(x["title"])}</h3></div></a>'
        for x in rel)
    if a["cat"] == "secret":
        cta = '<div class="cta"><p><strong>Tu l\'as trouvé ?</strong> Coche-le dans la chasse aux secrets et monte en grade.</p><a class="btn" href="../gta-6-easter-eggs.html#chasse">La chasse aux secrets</a></div>'
    else:
        cta = ('<div class="cta"><p><strong>Une astuce GTA 6 par jour</strong>, en français et sans spoiler, en vidéo sur YouTube (rangées en playlists : secrets, astuces, argent, guides complets).</p>'
               '<a class="btn" href="https://www.youtube.com/@gtastucevice/playlists" target="_blank" rel="noopener">Nos playlists YouTube</a>'
               '<p class="socials">Aussi sur <a href="https://www.tiktok.com/@gtastucevice" target="_blank" rel="noopener">TikTok</a> et <a href="https://www.instagram.com/gtastucevice/" target="_blank" rel="noopener">Instagram</a> : @gtastucevice</p></div>')
    ld = {
        "@context": "https://schema.org",
        "@type": "Article" if a["cat"] in ("guide", "astuce") else "NewsArticle",
        "headline": a["title"][:110],
        "description": desc,
        "image": [img_abs],
        "datePublished": a["date"],
        "dateModified": a.get("updated", a["date"]),
        "inLanguage": "fr-FR",
        "mainEntityOfPage": url,
        "author": {"@type": "Person", "name": "Roméo", "url": BASE + "/a-propos.html#romeo", "description": AUTHOR_BIO, "image": BASE + "/assets/romeo.jpg", "worksFor": {"@type": "Organization", "name": "GTASTUCE VICE", "url": BASE + "/"}},
        "publisher": {"@type": "Organization", "name": "GTASTUCE VICE", "url": BASE + "/", "logo": {"@type": "ImageObject", "url": f"{BASE}/favicon-512.png"}},
    }
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Accueil", "item": BASE + "/"},
        {"@type": "ListItem", "position": 2, "name": "Actus", "item": f"{BASE}/actus.html"},
        {"@type": "ListItem", "position": 3, "name": a["title"], "item": url}]}
    # FAQPage : la section « Questions fréquentes » (h2 suivi d'un bloc steps)
    faq_q = []
    _b = a.get("body", [])
    for _i, _x in enumerate(_b):
        if isinstance(_x, dict) and "h2" in _x and "uestions" in _x["h2"]:
            for _y in _b[_i + 1:]:
                if isinstance(_y, dict) and "steps" in _y:
                    pairs = [(_s.get("t", ""), _s.get("d", "")) for _s in _y["steps"]]
                elif isinstance(_y, str) and "?" in _y:
                    _q, _, _r = _y.partition("?")
                    pairs = [(_q + "?", _r)]
                else:
                    break
                for _q, _r in pairs:
                    if _q.strip() and _r.strip():
                        faq_q.append({"@type": "Question", "name": _q.strip(), "acceptedAnswer": {"@type": "Answer", "text": _r.strip()}})
            break
    ld_all = [ld, crumbs] + videos_ld(a, url) + ([{"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": faq_q}] if faq_q else [])
    dims = f'<meta property="og:image:width" content="{size[0]}">\n<meta property="og:image:height" content="{size[1]}">' if size else ""
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title_tag(a.get('seo') or a['title']))}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:title" content="{e(a['title'])}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{img_abs}">
{dims}
<meta property="og:url" content="{url}">
<meta property="og:locale" content="fr_FR">
<meta property="og:site_name" content="GTASTUCE VICE">
<meta property="og:image:alt" content="{e(a.get('img_alt') or a['title'])}">
<meta property="article:published_time" content="{e(a['date'])}">
<meta name="twitter:card" content="summary_large_image">
{ICONS}
{FONTS}
{css}
{EXTRA_CSS}{bloc_css}
<script type="application/ld+json">{json.dumps(ld_all, ensure_ascii=False)}</script>
</head>
<body>
{header_html("../")}
<main class="page" id="contenu"><div class="wrap">
<article class="full">
<a class="back" href="../actus.html">← Toutes les actus</a>
<div class="meta"><span class="cat c-{e(a['cat'])}">{e(cat)}</span><time datetime="{e(a['date'])}">{fr_date(a['date'])}</time><span class="by">Par <a href="../a-propos.html#romeo">Roméo</a></span>{badge}</div>
<h1>{e(a['title'])}</h1>
<p class="chapo">{e(a['chapo'])}</p>
{upd}
{quick}
{img_html(a["img"], "../", "hero", a.get("img_alt", ""), priority=True, extra=' style="margin-bottom:6px"')}
<p style="font-size:13px;color:#8F84B8;margin:0 0 22px">{e(a.get('credit', ''))}</p>
{videos_html(a)}
{vico_box(a)}
{toc_html}
{sbox}
{body}
{aff_box(a)}
{(f'<div class="srcs"><h2 class="h3">Sources</h2><ul>{srcs}</ul>{verif}</div>' if srcs else (f'<div class="srcs"><h2 class="h3">Vérification</h2>{verif}</div>' if verif else ""))}
<aside class="authorbox"><img src="../assets/romeo.jpg" alt="Roméo, fondateur de GTASTUCE VICE" width="64" height="64" loading="lazy"><div><p class="an"><a href="../a-propos.html#romeo">Roméo</a> · fondateur de GTASTUCE VICE</p><p>{e(AUTHOR_BIO)}</p><p class="aidea"><a href="../contact.html">Une idée pour le site ? Écris-moi</a></p></div></aside>
{cta}
</article>
<section class="related" aria-labelledby="rel-t"><h2 id="rel-t">À lire aussi</h2><div class="feed">{rel_html}</div>{hub_links}</section>
</div></main>
{footer_html("../")}
</body>
</html>
"""


ICONS = """<link rel="icon" href="/favicon.ico" sizes="any">
<link rel="icon" type="image/png" sizes="32x32" href="/favicon-32.png">
<link rel="icon" type="image/png" sizes="192x192" href="/favicon-192.png">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="theme-color" content="#170A33">
<meta name="robots" content="max-image-preview:large">
<script data-goatcounter="https://gtastucevice.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
<script>function loadScript(a){var b=document.getElementsByTagName("head")[0],c=document.createElement("script");c.type="text/javascript",c.src="https://tracker.metricool.com/resources/be.js",c.onreadystatechange=a,c.onload=a,b.appendChild(c)}loadScript(function(){beTracker.t({hash:"4e9f3088e0b1aaa130a3f08644ec4fe8"})});</script>"""

SHARE_IMG = f"{BASE}/assets/partage.jpg"


def head_block(path, title, desc, image=None, kind="website"):
    """Bloc <head> commun : icônes + aperçu de partage (Open Graph / Twitter)."""
    image = image or SHARE_IMG
    url = f"{BASE}/{path}" if path else f"{BASE}/"
    return f"""
<link rel="canonical" href="{url}">
{ICONS}
<meta property="og:type" content="{kind}">
<meta property="og:site_name" content="GTASTUCE VICE">
<meta property="og:locale" content="fr_FR">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:url" content="{url}">
<meta name="twitter:card" content="summary_large_image">
"""


def fill(src, key, html_):
    """Remplace le contenu entre <!--S:key--> et <!--E:key-->."""
    if key == "css":  # dans un <style>, les repères doivent être des commentaires CSS
        pat = re.compile(r"/\*S:css\*/.*?/\*E:css\*/", re.S)
        assert pat.search(src), key
        return pat.sub(lambda m: f"/*S:css*/{html_}/*E:css*/", src)
    pat = re.compile(r"<!--S:%s-->.*?<!--E:%s-->" % (key, key), re.S)
    assert pat.search(src), key
    return pat.sub(lambda m: f"<!--S:{key}-->{html_}<!--E:{key}-->", src)


def meta_html(a):
    if a.get("updated") and a["updated"][:10] > a["date"][:10]:
        d = f'<time datetime="{e(a["updated"])}">Mis à jour le {fr_date(a["updated"])}</time>'
    else:
        d = f'<time datetime="{e(a["date"])}">{fr_date(a["date"])}</time>'
    return f'<div class="meta"><span class="cat c-{e(a["cat"])}">{e(CATS.get(a["cat"], a["cat"]))}</span>{d}</div>'


def post_card(a, prefix="", h="h3", attrs=""):
    return (f'<a class="post" href="{prefix}actus/{e(a["slug"])}.html"{attrs}>{img_html(a["img"], prefix)}'
            f'<div class="b">{meta_html(a)}<{h}>{e(a["title"])}</{h}><p>{e(a["chapo"])}</p></div></a>')


# Tableau « en un coup d'œil » en tête de page sujet : une seule source pour les chiffres (alignés sur les guides détaillés).
HUB_TOP = {
    "gta-6-argent": {
        "h2": "Les meilleures méthodes pour gagner de l'argent dans GTA 6",
        "cols": ("Méthode", "Gain estimé", "Disponible", "Guide"),
        "rows": [
            ("Coffres de banques", "jusqu'à environ 205 000 $ par grande banque", "fin du chapitre 4", "guide-braquer-banque-gta-6"),
            ("Supercars de la liste de Randy", "environ 3 000 à 21 000 $ par voiture, plus 5 000 à 10 000 $ si elle est intacte", "milieu du chapitre 3", "guide-liste-de-randy-voitures-gta-6"),
            ("Animaux uniques de la chasse (Bret)", "11 250 à 28 250 $ par animal intact (9 en tout)", "chapitre 2, avec Jason", "guide-chasse-animaux-uniques-gta-6"),
            ("Les 25 base jumps (prime Berserker)", "20 000 $ une seule fois, selon Vandal et GTAVice.net", "dès le début, avec un parachute", "guide-base-jump-parachute-gta-6"),
            ("Bijouteries", "9 000 à 25 000 $ par casse", "chapitre 3", "guide-braquage-bijouterie-gta-6"),
            ("Repaires de gangs (39 opérations illégales)", "9 000 à 39 500 $ de butin annoncé, sur quatre fiches relevées dans notre partie", "dès le début, selon le repaire", "guide-operations-illegales-gangs-gta-6"),
            ("Voitures avec traceur (Pay 'n' Spray)", "environ 4 000 $ ou plus par voiture", "début du chapitre 3", "guide-gagner-argent-rapidement-gta-6"),
            ("Voitures sans traceur pour Moses", "un peu plus de 1 000 $ par voiture", "chapitre 2", "guide-gagner-argent-rapidement-gta-6"),
        ],
        "note": "Montants rapportés par les guides cités dans chaque article (PowerPyx, GTABase, Gameblog, Gamewave) : ils peuvent varier selon ta partie. Dans notre partie, une voiture inspectée dans la rue affichait une valeur de revente de 5 700 $ (capture du 13/12) : c'est le même ordre de grandeur que l'estimation des guides.",
        "direct": "Les plus gros gains viennent des coffres de banque (jusqu'à environ 205 000 $), puis des supercars de la liste de Randy (jusqu'à environ 21 000 $ pièce, plus une prime) et des bijouteries (9 000 à 25 000 $). Au début du jeu, revendre des voitures reste le moyen le plus accessible.",
        "figs": [
            ("inspecter-voiture-valeur-revente-gta-6.jpg", "Menu d'inspection d'une voiture garée : valeur de revente 5 700 $, frais d'immatriculation 29 450 $, traceur standard, alarme"),
            ("pay-n-spray-refuse-camion-gta-6.jpg", "Camion de livraison violet dans une ruelle, avec le message « Les Pay n' Spray ne proposent pas de services pour ce véhicule »"),
        ],
    },
    "gta-6-police": {
        "h2": "Police dans GTA 6 : les réflexes qui marchent, du premier crime à la fuite",
        "cols": ("Situation", "Ce qu'il faut faire", "À savoir", "Guide"),
        "rows": [
            ("Tu viens de commettre un crime", "change de tenue, abandonne la voiture repérée, change d'arme : chaque icône rouge effacée rend la recherche plus facile à rompre", "la police retient ta tenue, ton véhicule et ton arme (GTABase)", "guide-police-semer-les-flics-gta-6"),
            ("Tu cherches à comprendre les étoiles", "regarde les icônes rouges sous les étoiles : elles disent ce que la police sait de toi", "jusqu'à six étoiles, contre cinq dans GTA 5", "guide-police-semer-les-flics-gta-6"),
            ("Tu sors d'un braquage de banque", "ne reste pas dans la zone où ils t'ont perdu et ne transporte pas le butin trop longtemps", "la fuite se prépare avant d'entrer dans la banque", "guide-braquer-banque-gta-6"),
            ("Tu veux éviter la reddition impossible", "joue proprement : le profil criminel se rattrape sur les 4 premiers niveaux", "Irrécupérable est définitif ; recharge une sauvegarde antérieure", "guide-profil-criminel-gta-6"),
            ("Tu tentes de voler une Coil Raiden", "ne le fais pas sans plan : la voiture peut t'emmener au commissariat", "rapporté par un joueur et Supercar Blondie, pas testé par nous", "2026-11-26-voiture-coil-raiden-autopilote-police-gta-6"),
        ],
        "note": "Sources : GTABase pour la mémoire de la police, Insider Gaming, MetaForge, PC Gamer et Beebom pour le profil criminel (détail dans chaque guide). Les efficacités de fuite non vérifiées en jeu sont marquées « à tester ». Notre conseil : change d'abord de voiture et de tenue, puis quitte la zone, et ne reviens pas tout de suite.",
        "figs": [
            ("poursuite-police-autoroute-vice-city-gta-6.jpg", "Voiture de sport abîmée sur l'autoroute de Vice City, poursuivie à 3 étoiles"),
            ("plonger-sous-l-eau-semer-police-gta-6.jpg", "Vue sous l'eau pendant une fuite à 3 étoiles, avec les invites PLONGER et REFAIRE SURFACE (efficacité pour semer la police : à tester)"),
        ],
    },
    "gta-6-carte": {
        "h2": "Les 6 régions de Leonida : où aller et pour quoi faire",
        "cols": ("Région", "Ce qu'on y trouve", "Pour qui / quand", "Guide"),
        "rows": [
            ("Leonida Keys", "chapelet d'îles reliées par des ponts, point de départ du jeu, meilleur coin pour la plongée et les épaves", "dès le début : bateau et plongée", "guide-tresors-kenton-epaves-plongee-gta-6"),
            ("Vice City", "la grande ville au sud-est : plages, néons, tours, ports, une bonne partie de l'action", "braquages et courses en ville", "guide-lieux-evenements-caches-gta-6"),
            ("Grassrivers", "marais façon Everglades, alligators, hydroglisseurs", "avec un bateau ou un 4x4", "guide-carte-leonida-6-regions"),
            ("Port Gellhorn", "côte ouest : motels, centres commerciaux vides, port industriel", "plus tard, pour les lieux cachés", "guide-carte-leonida-6-regions"),
            ("Ambrosia", "région rurale et industrielle au bord du lac, grosse raffinerie de sucre", "conduite et exploration", "guide-carte-leonida-6-regions"),
            ("Mount Kalaga", "parc national au nord : canyons, rivières, forêts", "tout-terrain, pêche, photos", "guide-peche-gta-6"),
        ],
        "note": "Régions nommées par Rockstar ; Rockstar n'a donné aucune taille officielle de carte, les chiffres qui circulent sont des estimations. Notre conseil : commence par les Keys, monte vers Vice City, garde les marais et Mount Kalaga pour quand tu as un véhicule tout-terrain.",
        "figs": [
            ("route-campagne-soleil-gta-6.jpg", "Voiture rouge sur une route de campagne en plein soleil, hors de la ville"),
            ("bateau-en-mer-keys-gta-6.jpg", "Petit bateau à moteur en pleine mer près des Keys, avec des bouées autour"),
            ("autoroute-vice-city-voiture-rouge-gta-6.jpg", "Voiture rouge sur l'autoroute, gratte-ciel de Vice City et panneau Bayside Downtown"),
        ],
    },
    "gta-6-debuter": {
        "h2": "Bien démarrer GTA 6 : les 6 réflexes des premières heures",
        "cols": ("Tu veux…", "Ce qu'il faut faire", "À savoir", "Guide"),
        "rows": [
            ("Ne pas perdre ta progression", "sauvegarde à la main depuis le menu pause, n'importe où en monde ouvert, et refais-le avant chaque grosse mission", "15 emplacements ; l'autosave ne marche pas pendant une mission ni le prologue", "guide-sauvegarder-gta-6"),
            ("Ne rien rater pour de bon", "fais une sauvegarde manuelle avant chacune des cinq missions qui ferment des quêtes, des armes et des objets", "GTA 6 n'a pas de rejouabilité des missions", "guide-points-de-non-retour-gta-6"),
            ("Ne pas être bloqué par la difficulté", "ouvre les options d'accessibilité : ennemis moins résistants, voiture plus solide, mini-jeux simplifiés", "pas de choix de difficulté ; selon Push Square, aucun trophée n'est bloqué", "2026-11-20-mode-facile-gta-6-accessibilite"),
            ("Régler l'image et le son", "passe les réglages PS5 en revue avant de jouer", "30 images par seconde sur toutes les consoles : Rockstar a répondu non au 60 FPS", "guide-reglages-ps5-gta-6"),
            ("Te soigner sans galérer", "Zombix pour un soin direct, nourriture, trousses de soins, régénération hors combat", "la régénération naturelle s'arrête à un seuil", "guide-se-soigner-gta-6"),
            ("Garder l'histoire intacte", "coupe les mots-clés et comptes qui spoilent avant de scroller", "des streamers ont déjà fini le jeu, les vidéos circulent", "guide-eviter-spoilers-gta-6"),
        ],
        "note": "Chiffres tirés des guides cités dans chaque article (Push Square pour l'accessibilité, Rockstar pour les 30 images par seconde). Notre conseil : sauvegarde à la main dès la première heure, active l'accessibilité si une mission te bloque, et lis les points de non-retour avant d'avancer dans l'histoire. Les raccourcis manette (guide « Raccourcis cachés ») viennent ensuite.",
        "direct": "Pour bien débuter GTA 6 : sauvegarde à la main (15 emplacements), garde les options d'accessibilité en réserve si une mission te bloque, règle l'image sur PS5 (le jeu reste à 30 images par seconde) et fais une sauvegarde avant chacune des cinq missions qui ferment des quêtes.",
        "figs": [
            ("quartier-street-art-wonderland-gta-6.jpg", "Jason marche devant des fresques colorées et l'enseigne « Wonderland », quartier street-art de Vice City"),
            ("telephone-contacts-jason-gta-6.jpg", "Le téléphone de Jason en jeu, avec la liste des contacts"),
        ],
    },
}

# Pages « sujet » : chacune regroupe automatiquement les articles qui en parlent.
HUBS = [
    {"slug": "gta-6-argent", "sujet": "pour gagner de l'argent", "nav": "Argent", "title": "GTA 6 argent : comment gagner de l'argent vite (sans glitch)",
     "h1": "Gagner de l'argent dans GTA 6", "desc": "Toutes nos astuces pour gagner de l'argent dans GTA 6 sans glitch : premières heures, braquages, plongées, voitures à revendre.",
     "intro": "Au début de GTA 6, l'argent est rare, c'est voulu. Ici on rassemble toutes nos astuces pour remplir ton compte proprement, sans glitch ni triche qui risquent de te faire bannir. La page se met à jour à chaque nouvel article.",
     "kw": ["argent", "cash", "fauché"], "maj": "2026-12-20", "pin": ["2026-11-19-argent-debut-gta-6"]},
    {"slug": "gta-6-carte", "sujet": "sur la carte et les lieux", "nav": "Carte & lieux", "title": "Carte de GTA 6 : Leonida, Vice City et tous les lieux",
     "h1": "La carte de GTA 6 : Leonida et Vice City", "desc": "Les régions de Leonida, les quartiers de Vice City et les lieux à ne pas rater dans GTA 6, mis à jour en continu.",
     "intro": "La carte de GTA 6 compte six régions nommées par Rockstar : les Leonida Keys, Vice City, Grassrivers, Port Gellhorn, Ambrosia et Mount Kalaga. Le tableau ci-dessous dit où aller et pour quoi faire, puis viennent la carte interactive et nos guides détaillés.",
     "kw": ["carte", "leonida", "région"], "maj": "2026-12-15"},
    {"slug": "gta-6-easter-eggs", "sujet": "sur les easter eggs et secrets", "nav": "Easter eggs", "title": "Easter eggs GTA 6 : tous les secrets trouvés",
     "h1": "Tous les easter eggs et secrets de GTA 6", "desc": "Bigfoot, l'œuf de Pâques, l'appartement de Dexter… tous les easter eggs de GTA 6 trouvés par les joueurs, avec où les trouver.",
     "intro": "Rockstar a caché des dizaines de clins d'œil dans Leonida. On liste ici ceux qui sont trouvés et relayés, avec leur statut (confirmé, rumeur, à tester) et où les chercher. Coche ceux que tu as trouvés dans la chasse aux secrets.",
     "kw": ["easter egg", "secret"], "eggs": True},
    {"slug": "gta-6-police", "sujet": "sur la police et les étoiles", "nav": "Police", "title": "Police GTA 6 : étoiles, recherche et comment semer les flics",
     "h1": "La police dans GTA 6", "desc": "Comment marche le système de recherche de GTA 6 et comment semer la police : étoiles, icônes, zones chaudes.",
     "intro": "Dans GTA 6, la police a de la mémoire : elle retient ta tenue, ta voiture et ton arme, donc il ne suffit plus d'attendre que les étoiles disparaissent. Le tableau ci-dessous donne le bon réflexe selon la situation, avec nos captures, puis viennent les guides détaillés.",
     "kw": ["police", "flics"], "maj": "2026-12-16"},
    {"slug": "gta-6-debuter", "sujet": "pour bien débuter", "nav": "Bien débuter", "title": "Bien débuter GTA 6 : astuces, réglages et erreurs à éviter",
     "h1": "Bien débuter sur GTA 6", "desc": "Les astuces, réglages et réflexes à avoir pour bien démarrer GTA 6 sans spoiler.",
     "intro": "Tu lances GTA 6 pour la première fois ? Réglages, premiers réflexes, erreurs à éviter, spoilers à bloquer : tout ce qu'il faut savoir pour bien démarrer, sans rien te gâcher.",
     "kw": ["débuter", "démarrer", "réglages"], "maj": "2026-12-21"},
]


def hub_articles(h, arts):
    """Articles d'une page sujet, triés par pertinence puis par date.
    - champ « topics » de l'article : sujets choisis à la rédaction (le premier = sujet principal) ;
    - sans « topics » (vieux articles) : mot-clé entier dans le titre ou le chapô seulement, jamais dans le corps
      (avant, « dollars » dans un article sur les licenciements le faisait apparaître dans « Argent »).
    Renvoie (principaux, secondaires)."""
    main_, side = [], []
    for a in arts:
        if "topics" in a:
            if a["topics"][:1] == [h["slug"]]:
                main_.append(a)
            elif h["slug"] in a["topics"]:
                side.append(a)
        else:
            txt = (a["title"] + " " + a["chapo"]).lower()
            if any(re.search(r"(?<!\w)" + re.escape(k) + r"(?!\w)", txt) for k in h["kw"]):
                side.append(a)
    pin = h.get("pin", [])
    main_.sort(key=lambda a: pin.index(a["slug"]) if a["slug"] in pin else len(pin))  # tri stable : la date reste l'ordre secondaire
    return main_, side


CAPTURE_CREDIT = "Capture en jeu : GTASTUCE VICE"


def egg_card(x, check=False, found_label="Je l'ai trouvé", prefix="", short=False):
    # short=True (accueil) : seulement « Où » + lien vers la fiche complète de la page easter eggs, pour ne pas
    # dupliquer gta-6-easter-eggs.html (18/12 : Google ignorait cette page, contenue à 90 % dans l'accueil).
    btn = (f'<button class="check" type="button" data-id="{e(x["id"])}" aria-pressed="false">{found_label}</button>' if check else "")
    z = zone_of(x)
    cap = ""
    if x.get("capture"):  # capture en jeu de l'emplacement (mini-carte visible), affichée à l'ouverture de « Où et comment »
        cap = (f'<figure class="capt">{img_html(x["capture"], prefix, "egg", x.get("capture_alt", "Emplacement : " + x["title"]))}'
               f'<figcaption><span>{e(x.get("capture_credit", CAPTURE_CREDIT))}</span></figcaption></figure>')
    return (f'<article class="egg" id="egg-{e(x["id"])}" data-st="{e(x["status"])}" data-zone="{z}">'
            f'<div class="egg-top">{status_badge(x["status"])}{tested_html(x)}</div>'
            f'<h4>{e(x["title"])}</h4>'
            + (f'<details><summary>Où et comment</summary><p><strong>Où :</strong> {e(x["where"])}</p>'
               f'<p><a href="{prefix}gta-6-easter-eggs.html#egg-{e(x["id"])}">Comment faire, capture et source : la fiche complète</a></p></details>' if short else
               f'<details><summary>Où et comment</summary>{cap}<p><strong>Où :</strong> {e(x["where"])}</p><p>{e(x["how"])}</p>'
               f'<p><a class="src" href="{e(x["source"]["u"])}" target="_blank" rel="noopener">Source : {e(x["source"]["t"])}</a></p></details>')
            + f'{btn}</article>')


SIMPLE_CSS = """<style>
:root{--night:#170A33;--night2:#221042;--line:#3A2366;--pink:#FF3D7F;--pink2:#FF5FA2;--teal:#2EE6D6;--yel:#FFE45C;--orange:#FF9A3D;--soft:#C9BFE8;--mute:#A99BD6;--white:#fff}
*{box-sizing:border-box}body{margin:0;background:var(--night);color:var(--white);font-family:Inter,system-ui,sans-serif;line-height:1.55}
a{color:var(--teal)}a:hover{color:var(--white)}img{display:block;max-width:100%}
.wrap{max-width:1100px;margin:0 auto;padding:0 20px}
.brand{display:flex;align-items:baseline;gap:8px;text-decoration:none;color:var(--white)}
.brand b{font-family:'Archivo Black',sans-serif;font-weight:400;font-size:22px;text-shadow:2px 2px 0 var(--pink)}
.brand i{font-family:Yellowtail,cursive;font-style:normal;font-size:32px;color:var(--pink2);text-shadow:0 0 10px var(--pink)}
header{position:sticky;top:0;z-index:10;background:rgba(23,10,51,.94);backdrop-filter:blur(8px);border-bottom:1px solid #2E1A57}
header .wrap{max-width:1200px;display:flex;flex-wrap:wrap;gap:10px 24px;justify-content:space-between;align-items:center;padding-top:12px;padding-bottom:12px}
nav{display:flex;flex-wrap:wrap;gap:4px 18px;align-items:center;font-weight:700;font-size:15px}nav a{color:var(--white);text-decoration:none;padding:8px 0}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 20px;border-radius:12px;background:var(--pink);color:var(--night);font-family:'Archivo Black',sans-serif;font-size:15px;text-decoration:none}
nav .btn{min-height:38px;padding:0 16px;border-radius:999px;font-size:14px}
main{padding:36px 0 0}.kicker{font-size:12px;font-weight:700;letter-spacing:3px;color:var(--teal);text-transform:uppercase}
h1{margin:6px 0 12px;font-family:'Archivo Black',sans-serif;font-weight:400;font-size:clamp(28px,4.4vw,46px);line-height:1.05}
h2{font-family:'Archivo Black',sans-serif;font-weight:400;font-size:26px;margin:40px 0 14px}
.lead{color:var(--soft);font-size:18px;max-width:760px}
.feed{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:18px}
.post{display:flex;flex-direction:column;background:var(--night2);border:1px solid var(--line);border-radius:16px;overflow:hidden;color:var(--white);text-decoration:none}
.post:hover{border-color:var(--pink2);color:var(--white)}.post img{width:100%;aspect-ratio:16/9;object-fit:cover}
.post .b{padding:16px;display:flex;flex-direction:column;gap:8px}.post h3{margin:0;font-size:17px;line-height:1.3}.post p{margin:0;color:var(--soft);font-size:14px}
.meta{display:flex;gap:8px;align-items:center;flex-wrap:wrap;font-size:12px;color:var(--mute)}
.cat{color:var(--night);font-size:11px;font-weight:700;padding:2px 8px;border-radius:6px;text-transform:uppercase}
.c-actu{background:var(--teal)}.c-test{background:var(--yel)}.c-astuce{background:var(--orange)}.c-secret{background:var(--pink2)}.c-drama{background:#FF4D4D;color:#fff}.c-guide{background:#B9A7FF}
.eggs{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:14px}
.egg{display:flex;flex-direction:column;gap:8px;background:var(--night2);border:1px solid var(--line);border-radius:16px;padding:18px}.egg h3{margin:0;font-size:17px}.egg p{margin:0;font-size:14px;color:var(--soft)}
.egg .row{display:flex;justify-content:space-between;gap:10px;margin-top:4px}.src{font-size:13px}
.st{font-size:11px;font-weight:700;padding:2px 8px;border-radius:6px;text-transform:uppercase}.st-confirme{background:var(--teal);color:var(--night)}.st-rumeur{background:var(--orange);color:var(--night)}.st-a-tester{background:#5A3B8F;color:#fff}
.topics{display:flex;flex-wrap:wrap;gap:10px}
.map .pin{cursor:pointer}.topics a{min-height:44px;display:inline-flex;align-items:center;padding:0 18px;border-radius:999px;background:var(--night2);border:1px solid var(--line);color:var(--white);text-decoration:none;font-weight:700}
.box{background:var(--night2);border:1px solid var(--line);border-radius:20px;padding:26px;margin:18px 0}.box p,.box li{color:#F2ECFF}
footer{border-top:4px solid var(--teal);background:#12062A;padding:36px 0;margin-top:56px}footer small{display:block;max-width:640px;color:var(--mute);font-size:13px;margin-top:8px}
</style>"""

FONTS = """<link rel="preload" href="/assets/fonts/inter-latin-8143a9.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/fonts/fonts.css">"""


def topics_html(prefix=""):
    return (f'<a href="{prefix}gta-6-faq.html">FAQ</a><a href="{prefix}{LIEUX_SLUG}.html">Codes des coffres et garages</a><a href="{prefix}gta-6-codes-triche.html">Codes de triche</a>'
            + "".join(f'<a href="{prefix}{h["slug"]}.html">{e(h["nav"])}</a>' for h in HUBS))


def simple_page(path, title, desc, h1, kicker, body, ld=None, topics=True):
    ldj = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' if ld else ""
    title, desc = title_tag(title), trim(desc)
    more = f'<h2>Les autres dossiers GTA 6</h2>\n<div class="topics">{topics_html()}</div>' if topics else ""
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{head_block(path, title, desc)}
{FONTS}
{SIMPLE_CSS}
<style>{MAP_CSS}{SEARCH_CSS}{MOBILE_CSS}</style>
{ldj}
</head>
<body>
{header_html("", path)}
<main id="contenu"><div class="wrap">
<div class="kicker">{e(kicker)}</div>
<h1>{e(h1)}</h1>
{body}
{more}
</div></main>
{footer_html()}
</body>
</html>
"""


AUTHOR_BIO = ("Fan de jeux vidéo depuis tout petit (ça a commencé en cachette, sur la console de ses grands frères), il a lancé GTASTUCE VICE pour créer le site qu'il aurait aimé avoir. "
              "Il joue sur PS5, teste les astuces en jeu dès qu'il peut et capture lui-même les images. Une info pas encore vérifiée est toujours sourcée et marquée « à tester ».")
ABOUT_BODY = """<p class="lead">GTASTUCE VICE, c'est le fil français de GTA 6 : l'actu, les astuces, les guides et les secrets de Leonida, expliqués simplement, en français et sans spoiler.</p>
<div class="box"><h2 style="margin-top:0">Qui on est</h2>
<p>Un projet de joueurs passionnés, lancé pour la sortie de GTA 6. On joue sur PS5, on suit tout ce qui sort sur le jeu, et on le partage sur ce site et sur TikTok, Instagram et YouTube (@gtastucevice).</p></div>
<div class="box" id="romeo"><img class="romeo" src="assets/romeo-portrait.jpg" alt="Roméo, fondateur de GTASTUCE VICE" width="160" height="160"><h2 style="margin-top:0">Roméo, le fondateur</h2>
<p>Salut, moi c'est Roméo ! Fan de jeux vidéo depuis tout petit : tout a commencé en cachette, sur la console de mes grands frères (chut).</p>
<p>Aujourd'hui, j'ai décidé de lancer le site que j'aurais aimé avoir : un endroit qui regroupe tout ce qu'il faut savoir sur un jeu, les astuces, les secrets, la carte, les actus, expliqués simplement et en français. Pour chaque page, je me mets à ta place : qu'est-ce que j'aurais voulu trouver, là, tout de suite, manette en main ?</p>
<p>Pour l'instant, GTASTUCE VICE, c'est <strong>le site des gamers de GTA 6</strong>. Et ensuite, d'autres jeux ? Pourquoi pas…</p>
<p>Je joue sur PS5, je filme mes parties et je teste les astuces en jeu quand c'est possible : les images « Capture en jeu : GTASTUCE VICE » viennent de mes parties.</p>
<p><strong>Le site est en plein développement.</strong> Une idée pour l'améliorer, un secret à partager, une erreur à signaler ? Je suis preneur : écris-moi via la page <a href="contact.html">Contact</a> ou sur TikTok <a href="https://www.tiktok.com/@gtastucevice" target="_blank" rel="noopener">@gtastucevice</a>.</p></div>
<div class="box"><h2 style="margin-top:0">Comment on travaille</h2>
<ul>
<li><strong>On cite toujours nos sources.</strong> Chaque article se termine par la liste des médias d'où viennent les infos, pour que tu puisses vérifier.</li>
<li><strong>On te dit quand ce n'est pas sûr.</strong> Une info qui ne vient que de joueurs est marquée « rumeur » ou « à tester en jeu », un chiffre non officiel « estimation ».</li>
<li><strong>Zéro spoiler, zéro leak, zéro glitch.</strong> Pas de fin d'histoire, pas de contenu volé, pas de glitch d'argent ni de mod qui risque de te faire bannir. Les seuls codes de triche dont on parle sont ceux prévus par Rockstar dans le mode histoire.</li>
<li><strong>Transparence :</strong> nos articles sont rédigés avec l'aide d'outils d'intelligence artificielle, à partir des sources citées, et mis à jour dès qu'une info évolue.</li>
</ul></div>
<div class="box"><h2 style="margin-top:0">Nous contacter</h2>
<p>Une info, une correction, un secret trouvé en jeu, une proposition de partenariat ? Écris-nous à <a href="mailto:gtastucevice@gmail.com">gtastucevice@gmail.com</a> ou en commentaire sur nos réseaux. Tous les moyens de nous joindre sont sur la <a href="contact.html">page Contact</a>.</p>
<p style="color:var(--mute);font-size:14px">Site de fans non officiel. Non affilié à Rockstar Games ni à Take-Two Interactive. Grand Theft Auto est une marque de Take-Two Interactive. Images : Rockstar Games, sauf mention contraire.</p></div>"""


CONTACT_BODY = """<p class="lead">Une info, une correction, un secret trouvé en jeu, une proposition de partenariat ? Voici comment nous joindre.</p>
<div class="box legal"><h2 style="margin-top:0">Par email</h2>
<p><a class="btn" href="mailto:gtastucevice@gmail.com">gtastucevice@gmail.com</a></p>
<p>Pour une correction, indique l'adresse de la page et ce qui ne va pas. On corrige et on met la date de mise à jour sur l'article.</p></div>
<div class="box legal"><h2 style="margin-top:0">Tu as trouvé un secret en jeu ?</h2>
<p>Utilise le formulaire <a href="gta-6-easter-eggs.html#proposer">Proposer un secret</a> : on vérifie et on te crédite avec ton pseudo.</p></div>
<div class="box legal"><h2 style="margin-top:0">Sur les réseaux</h2>
<p><a href="https://www.tiktok.com/@gtastucevice" rel="noopener">TikTok</a> · <a href="https://www.instagram.com/gtastucevice/" rel="noopener">Instagram</a> · <a href="https://www.youtube.com/@gtastucevice" rel="noopener">YouTube</a> : @gtastucevice</p></div>
<div class="box legal"><h2 style="margin-top:0">La newsletter</h2>
<p>Le Brief de Vice arrive chaque vendredi. <a href="index.html#newsletter">Inscris-toi sur l'accueil</a>.</p></div>"""

LEGAL_BODY = """<div class="box legal"><h2 style="margin-top:0" id="editeur">Éditeur</h2>
<p>GTASTUCE VICE, site édité par un particulier à titre non professionnel.</p>
<p><strong>Directeur de la publication :</strong> Roméo Clément. Contact : <a href="mailto:gtastucevice@gmail.com">gtastucevice@gmail.com</a>.</p></div>
<div class="box legal"><h2 style="margin-top:0" id="hebergeur">Hébergeur</h2>
<p>GitHub, Inc. (GitHub Pages), 88 Colin P. Kelly Jr. Street, San Francisco, CA 94107, États-Unis.</p></div>
<div class="box legal"><h2 style="margin-top:0" id="confidentialite">Confidentialité</h2>
<p><strong>Newsletter :</strong> ton adresse est transmise via le service FormSubmit (formsubmit.co) à la boîte mail du projet. Elle sert uniquement à l'envoi du Brief de Vice : elle n'est ni vendue ni partagée. Tu peux te désinscrire depuis chaque email ou demander la suppression de tes données à gtastucevice@gmail.com.</p>
<p><strong>Proposer un secret :</strong> ton pseudo et ta proposition sont transmis par FormSubmit à la boîte mail du projet, uniquement pour vérifier le secret et te créditer. Ne mets pas d'information personnelle.</p>
<p><strong>Chasse aux secrets :</strong> ta progression est enregistrée uniquement dans ton navigateur (stockage local). Rien n'est envoyé. Le choix « Couper les animations » est enregistré de la même façon.</p>
<p><strong>Mesure d'audience :</strong> le site utilise GoatCounter (gtastucevice.goatcounter.com), qui compte les visites de façon agrégée sans déposer de cookie, et Metricool pour compter les visites de façon agrégée. D'après la <a href="https://help.metricool.com/fr/utilisation-des-cookies-dans-metricool-v5dg7" rel="noopener">documentation de Metricool</a>, ce traceur n'utilise aucun cookie, ne stocke rien sur l'appareil du visiteur et n'enregistre pas l'adresse IP ; nous n'avons pas vérifié son code nous-mêmes, d'où ce renvoi à la source. Aucun bandeau de consentement n'est donc affiché.</p>
<p><strong>Polices de caractères :</strong> elles sont hébergées sur ce site (dossier /assets/fonts/) : ton navigateur ne contacte pas les serveurs de Google pour les afficher.</p></div>
<div class="box legal"><h2 style="margin-top:0" id="rgpd">Tes données et tes droits</h2>
<p><strong>Responsable du traitement :</strong> Roméo Clément, éditeur du site (gtastucevice@gmail.com).</p>
<p><strong>Base légale :</strong> ton consentement pour la newsletter et les propositions de secrets (tu remplis le formulaire toi-même) ; l'intérêt légitime de l'éditeur pour la mesure d'audience agrégée.</p>
<p><strong>Durée de conservation :</strong> l'adresse de la newsletter est gardée jusqu'à ta désinscription ; les propositions de secrets sont gardées au plus 12 mois, le temps de les vérifier et de te créditer.</p>
<p><strong>Tes droits :</strong> tu peux demander l'accès à tes données, leur correction, leur suppression, ou t'opposer à leur utilisation, en écrivant à gtastucevice@gmail.com. Réponse sous un mois. Si tu estimes que tes droits ne sont pas respectés, tu peux saisir la CNIL (<a href="https://www.cnil.fr/fr/plaintes" target="_blank" rel="noopener">cnil.fr</a>).</p></div>
<div class="box legal"><h2 style="margin-top:0" id="affiliation">Liens affiliés</h2>
<p>Les pages <a href="matos.html">Le matos</a> et <a href="gta-6-idees-cadeaux.html">Idées cadeaux</a>, ainsi que l'encart en bas de certains articles, contiennent des liens affiliés Amazon, toujours signalés. En tant que Partenaire Amazon, GTASTUCE VICE réalise un bénéfice sur les achats remplissant les conditions requises. Ça ne change pas le prix que tu paies.</p></div>
<div class="box legal"><h2 style="margin-top:0" id="marques">Marques et images</h2>
<p>Site de fans non officiel. Non affilié à Rockstar Games ni à Take-Two Interactive. Grand Theft Auto est une marque de Take-Two Interactive. Images : Rockstar Games (captures officielles), sauf mention contraire.</p></div>"""


# ---------- Carte des secrets (schéma, positions approximatives) ----------
ZONES = {
    "kalaga": ("Mount Kalaga", 118, 78), "ambrosia": ("Ambrosia", 238, 112), "gellhorn": ("Port Gellhorn", 92, 196),
    "grassrivers": ("Grassrivers", 196, 290), "vice-city": ("Vice City", 308, 318), "keys": ("Leonida Keys", 262, 420),
    "mer": ("En mer", 352, 432),
}
LEONIDA_PTS = [(14, 58), (120, 50), (232, 50), (344, 44), (354, 84), (342, 124), (340, 172), (352, 222), (368, 272),
               (376, 322), (366, 362), (334, 386), (300, 392), (268, 378), (234, 362), (204, 356), (176, 340), (158, 314),
               (146, 284), (128, 258), (104, 238), (78, 226), (52, 222), (30, 210), (18, 170), (12, 110)]


def smooth_path(pts):
    """Contour arrondi (Catmull-Rom -> Bézier) à partir de points : côtes moins anguleuses."""
    n = len(pts); d = f"M{pts[0][0]} {pts[0][1]}"
    for i in range(n):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6); c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p2[0]} {p2[1]}"
    return d + " Z"


LEONIDA_PATH = smooth_path(LEONIDA_PTS)
KEYS = [(300, 398, 16, 6), (272, 404, 18, 7), (242, 418, 20, 7), (212, 434, 20, 7), (182, 448, 18, 6), (154, 460, 14, 5), (130, 468, 10, 4)]


def land_svg():
    """Le fond de carte : terre, lac Leonida, relief de Mount Kalaga, marais, Vice City et ses îles, chapelet des Keys, ponts."""
    keys = "".join(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}"/>' for x, y, rx, ry in KEYS)
    bridge = " ".join(f"{x},{y}" for x, y, _, _ in KEYS)
    marsh = "".join(f'<path d="M{x} {y} q8 -6 16 0 t16 0"/>' for x, y in [(170, 276), (196, 290), (150, 300), (182, 318), (214, 306), (204, 334), (226, 322), (160, 330)])
    peaks = "".join(f'<path d="M{x} {y} l9 -16 l9 16 z"/>' for x, y in [(96, 92), (112, 84), (128, 94), (142, 86), (106, 106), (152, 100)])
    blocks = "".join(f'<rect x="{x}" y="{y}" width="7" height="7" rx="1"/>' for x, y in [(318, 300), (328, 300), (318, 310), (328, 310), (338, 310), (328, 320), (338, 320), (318, 320), (338, 330), (328, 330)])
    return (f'<g class="land"><path d="{LEONIDA_PATH}"/>{keys}<ellipse class="isle" cx="364" cy="312" rx="5" ry="30"/><ellipse class="isle" cx="352" cy="352" rx="7" ry="5"/></g>'
            f'<polyline class="bridge" points="{bridge}"/>'
            f'<g class="relief">{peaks}</g><ellipse class="lake" cx="262" cy="166" rx="28" ry="20"/>'
            f'<g class="marsh">{marsh}</g><path class="river" d="M120 120 q20 40 10 80 t30 60"/><g class="city">{blocks}</g>')


ZONE_ORDER = ["vice-city", "keys", "grassrivers", "mer", "gellhorn", "ambrosia", "kalaga"]
LOOSE = ("partout", "Partout ou lieu à préciser")


def zone_of(s):
    return s.get("zone") if s.get("zone") in ZONES else LOOSE[0]


def map_svg(secrets, link_prefix=""):
    """Chasse aux secrets sur la vraie carte officielle de Leonida (Rockstar), zoomable, un repère par secret localisé."""
    pts, per = [], {}
    for s in secrets:
        z = s.get("zone")
        if z not in ZONES:
            continue
        k = per.get(z, 0); per[z] = k + 1
        rx, ry = REAL_ZONES[z]
        pts.append([s, rx + [0, 22, -22, 12, -12, 30, -30, 0][k % 8] * 2.6, ry + [18, 30, 30, 44, 44, 14, 14, 58][k % 8] * 2.6 - 40])
    for _ in range(80):
        moved = False
        for a in range(len(pts)):
            for b in range(a + 1, len(pts)):
                dx, dy = pts[b][1] - pts[a][1], pts[b][2] - pts[a][2]; d = (dx * dx + dy * dy) ** .5
                if d < 44:
                    if d < .01: dx, dy, d = 1.0, 0.0, 1.0
                    f = (44 - d) / 2 / d; moved = True
                    pts[a][1] -= dx * f; pts[a][2] -= dy * f; pts[b][1] += dx * f; pts[b][2] += dy * f
        if not moved: break
    pins = [f'<a class="pin" data-id="{e(s["id"])}" data-zone="{e(s["zone"])}" href="{link_prefix}#egg-{e(s["id"])}" aria-label="{e(s["title"])}" transform="translate({x:.1f} {y:.1f})">'
            f'<title>{e(s["title"])}</title><g class="pg"><circle class="halo" r="32"/><circle class="dot" r="18"/><text class="ico" y="6.5" text-anchor="middle">🔍</text></g></a>' for s, x, y in pts]
    ctrl = ('<div class="map-ctrl" role="group" aria-label="Zoom de la carte">'
            '<button type="button" data-zoom="in" aria-label="Zoomer">+</button>'
            '<button type="button" data-zoom="out" aria-label="Dézoomer">−</button>'
            '<button type="button" data-zoom="reset" aria-label="Voir toute la carte">⟲</button><button type="button" data-zoom="full" aria-label="Plein écran" title="Plein écran">⛶</button></div>')
    return (f'<figure class="map map-real" data-map>{ctrl}<svg viewBox="0 0 {MAP_W} {MAP_H}" role="img" aria-label="Carte officielle de Leonida avec les secrets à trouver">'
            f'<image href="/assets/carte-leonida-officielle.jpg" x="0" y="0" width="{MAP_W}" height="{MAP_H}"/>{"".join(pins)}</svg>'
            f'<figcaption>Carte officielle de Leonida : Rockstar Games. Repères placés dans la bonne région (le lieu exact est dans la fiche). Zoome avec + et −, un double-clic ou deux doigts ; '
            f'fais glisser pour te déplacer. Rose = à trouver, turquoise = trouvé.</figcaption></figure>')


MAP_W, MAP_H = 1354, 1891

CARTE_ICO = {"secret": "🔍", "arme": "🎯", "plongee": "🤿", "peche": "🎣", "activite": "⭐", "garage": "🔧"}
CARTE_CATS = {"secret": ("Secrets", "#FF3D7F"), "arme": ("Armes gratuites", "#FFE45C"), "plongee": ("Plongée et épaves", "#2EE6D6"),
              "peche": ("Pêche", "#7FB2FF"), "activite": ("Activités", "#FF9A3D"), "garage": ("Garages de modification", "#B98CFF")}


REAL_ZONES = {"kalaga": (671, 407), "ambrosia": (756, 652), "gellhorn": (391, 667), "grassrivers": (606, 1270), "vice-city": (926, 986), "keys": (776, 1608), "mer": (1101, 1392)}


def carte_html(secrets):
    """Grande carte interactive de la page Carte : secrets + lieux utiles (lieux.json), filtres par catégorie, fiche au clic, liste sous la carte."""
    lieux = json.load(open(os.path.join(ROOT, "lieux.json"), encoding="utf-8"))
    pts, per = [], {}
    for x in secrets:
        z = x.get("zone")
        if z not in ZONES:
            continue
        k = per.get(z, 0); per[z] = k + 1; _, zx, zy = ZONES[z]
        pts.append({"id": "s-" + x["id"], "cat": "secret", "title": x["title"], "where": x.get("where", ""), "zone": z,
                    "x": zx + [0, 22, -22, 12, -12, 30, -30, 0][k % 8], "y": zy + [18, 30, 30, 44, 44, 14, 14, 58][k % 8],
                    "link": f"gta-6-easter-eggs.html#egg-{x['id']}", "st": x.get("status", "")})
    pts += [dict(l) for l in lieux if l.get("zone") in ZONES]
    # Passage du repère schématique (400x500) à la vraie carte officielle de Rockstar (1452x1988) : ancre de la zone + écart agrandi
    for q in pts:
        _, zx, zy = ZONES[q["zone"]]; rx, ry = REAL_ZONES[q["zone"]]
        if "rx" in q:  # position donnée directement sur la carte officielle (garages)
            q["x"], q["y"] = q["rx"], q["ry"]
        else:
            q["x"], q["y"] = rx + (q["x"] - zx) * 2.6, ry + (q["y"] - zy) * 2.6
    for _ in range(80):  # écarte les repères qui se chevauchent
        moved = False
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                dx, dy = pts[j]["x"] - pts[i]["x"], pts[j]["y"] - pts[i]["y"]; d = (dx * dx + dy * dy) ** .5
                if d < 40:
                    if d < .01: dx, dy, d = 1.0, 0.0, 1.0
                    k = (40 - d) / 2 / d; moved = True
                    pts[i]["x"] -= dx * k; pts[i]["y"] -= dy * k; pts[j]["x"] += dx * k; pts[j]["y"] += dy * k
        if not moved: break
    for q in pts: q["x"], q["y"] = round(q["x"], 1), round(q["y"], 1)
    spots = "".join(
        f'<a class="spot" href="{e(p["link"])}" data-i="{i}" data-cat="{p["cat"]}" transform="translate({p["x"]} {p["y"]})" aria-label="{e(p["title"])}">'
        f'<title>{e(p["title"])}</title><g class="pg"><circle class="halo" r="30" fill="{CARTE_CATS[p["cat"]][1]}"/><circle class="dot" r="17" fill="{CARTE_CATS[p["cat"]][1]}"/><text class="ico" y="6.5" text-anchor="middle">{CARTE_ICO[p["cat"]]}</text></g></a>'
        for i, p in enumerate(pts))
    LBL = {"keys": (150, 488)}
    labels = "".join(f'<text x="{LBL.get(k, (x, y))[0]}" y="{LBL.get(k, (x, y))[1]}" text-anchor="middle">{e(n)}</text>' for k, (n, x, y) in ZONES.items())
    ctrl = ('<div class="map-ctrl" role="group" aria-label="Zoom de la carte"><button type="button" data-zoom="in" aria-label="Zoomer">+</button>'
            '<button type="button" data-zoom="out" aria-label="Dézoomer">−</button><button type="button" data-zoom="reset" aria-label="Voir toute la carte">⟲</button><button type="button" data-zoom="full" aria-label="Plein écran" title="Plein écran">⛶</button></div>')
    chips = "".join(f'<button type="button" class="chip cchip" data-cat="{k}" aria-pressed="true"><i style="background:{c}"></i>{CARTE_ICO[k]} {e(n)} '
                    f'<b>{sum(p["cat"] == k for p in pts)}</b></button>' for k, (n, c) in CARTE_CATS.items())
    lists = ""
    for k, (n, c) in CARTE_CATS.items():
        items = [p for p in pts if p["cat"] == k]
        if items:
            lists += (f'<section class="clist" data-cat="{k}"><h3><i style="background:{c}"></i>{e(n)}</h3><ul>'
                      + "".join(f'<li><a href="{e(p["link"])}"><strong>{e(p["title"])}</strong></a> <span class="cz">{e(p.get("zn") or ZONES[p["zone"]][0])}</span><br>{e(p["where"])}</li>' for p in items)
                      + "</ul></section>")
    data = json.dumps([{k: p[k] for k in ("title", "where", "link", "cat", "x", "y")} | {"zone": p.get("zn") or ZONES[p["zone"]][0]} for p in pts], ensure_ascii=False).replace("</", "<\\/")
    return ('<h2>La carte interactive de Leonida</h2>'
            f'<div class="carte-tools" role="group" aria-label="Afficher sur la carte">{chips}</div>'
            f'<div class="carte-grid"><figure class="map map-big" data-map>{ctrl}<svg viewBox="0 0 1354 1891" role="img" aria-label="Carte officielle de Leonida (Rockstar Games) avec les secrets et les lieux utiles">'
            '<image href="assets/carte-leonida-officielle.jpg" x="0" y="0" width="1354" height="1891"/>'
            f'{spots}</svg>'
            '<figcaption>Carte officielle de Leonida : Rockstar Games (carte imprimable offerte sur rockstargames.com). Repères ajoutés par GTASTUCE VICE, placés dans la bonne région : '
            'l\'emplacement exact est dans la fiche. Zoome avec + ou en pinçant, touche un repère pour voir où et comment.</figcaption></figure>'
            '<aside class="spot-info" id="spot-info" aria-live="polite"><p class="si-hint">Touche un repère sur la carte pour voir ce qu\'il cache.</p></aside></div>'
            '<h2>Les 22 voitures de Randy</h2><p>Elles ont leur propre carte, avec le lieu et la paie de chacune : <a href="actus/guide-liste-de-randy-voitures-gta-6.html">voir la carte des voitures de Randy</a>.</p>'
            '<h2>Tous les codes à taper</h2><p>Coffres, garages, bunkers et portes : <a href="gta-6-codes-coffres.html">voir la carte des codes</a>.</p>'
            '<h2>Zoom sur Key Lento, sur la vraie carte du jeu</h2><p>Nos captures de la carte en jeu (PS5), autour de Key Lento, là où démarre l\'aventure (la boutique de Kenton et l\'épave Nuestra Señora de la Ética Laxa), puis l\'arrivée à Vice City par Little Cuba et Downtown.</p>'
            '<div class="cmaps">' + "".join(f'<figure><img src="assets/captures/{f}.jpg" alt="{e(a)}" loading="lazy" width="1280" height="715"><figcaption>{e(a)} · Capture en jeu : GTASTUCE VICE</figcaption></figure>'
            for f, a in [("carte-gta-6-key-lento-kenton", "Key Lento sur la carte du jeu, avec la fiche de Kenton (plongées au trésor)"),
                         ("carte-gta-6-epave-nuestra-senora", "Le site de plongée Nuestra Señora de la Ética Laxa, au large de Key Lento"),
                         ("carte-gta-6-little-cuba", "Arrivée dans Little Cuba par l'autoroute, avec Vice City au fond"),
                         ("carte-gta-6-downtown-vice-city", "Entrée dans Downtown, le centre-ville de Vice City et ses tours"),
                         ("vice-city-gta-6-vue-balcon", "Vice City vue d'un balcon : les tours de Downtown derrière le parc"),
                         ("superette-gta-6-devanture-nuit", "Une supérette de quartier, de nuit : on peut presque toutes les braquer"),
                         ("vice-city-gta-6-vc-heights-apts", "L'escalier de VC Heights Apts, un immeuble de Vice City")]) + '</div>'
            '<section class="aff" aria-labelledby="poster-t"><h2 id="poster-t">Avoir la carte de Leonida en vrai</h2>'
            '<p>La version standard de GTA 6 n\'a ni disque ni poster dans la boîte. Deux façons d\'avoir la carte chez toi :</p><ol>'
            '<li><strong>Gratuit :</strong> selon Ayther, Rockstar propose depuis le 19 novembre la carte de Leonida en version imprimable sur le site officiel de GTA 6 (à vérifier sur rockstargames.com).</li>'
            '<li><strong>Officiel :</strong> le grand poster recto verso (91 x 66 cm environ) avec la carte complète est inclus dans le coffret collector « The Goodtime State – Vice City Collection », vendu sans le jeu.</li>'
            '</ol></section>'
            f'<h2>Tous les lieux, région par région</h2><div class="clists">{lists}</div>'
            f'<script>(function(){{var D={data},C={json.dumps({k: v for k, v in CARTE_CATS.items()}, ensure_ascii=False)},box=document.getElementById("spot-info");'
            'function esc(t){return String(t).replace(/[&<>"]/g,function(c){return {"&":"&amp;","<":"&lt;",">":"&gt;",\'"\':"&quot;"}[c]})}'
            'function show(a){var p=D[+a.dataset.i];document.querySelectorAll(".spot.on").forEach(function(x){x.classList.remove("on")});a.classList.add("on");'
            'box.innerHTML="<p class=\\"si-cat\\"><i style=\\"background:"+C[p.cat][1]+"\\"></i>"+esc(C[p.cat][0])+" · "+esc(p.zone)+"</p><h3>"+esc(p.title)+"</h3><p>"+esc(p.where)+"</p><a class=\\"btn\\" href=\\""+esc(p.link)+"\\">Voir le guide</a>";}'
            'document.querySelectorAll(".spot").forEach(function(a){a.addEventListener("click",function(ev){ev.preventDefault();var p=D[+a.dataset.i],near=[];'
            'document.querySelectorAll(".spot").forEach(function(x){if(x.style.display==="none")return;var q=D[+x.dataset.i];if(Math.hypot(q.x-p.x,q.y-p.y)<24)near.push(x);});'
            'if(near.length>1){box.innerHTML="<p class=\\"si-cat\\">"+near.length+" lieux à cet endroit</p><h3>Lequel tu cherches ?</h3><div class=\\"si-pick\\"></div>";var pk=box.querySelector(".si-pick");'
            'near.forEach(function(x){var q=D[+x.dataset.i],b=document.createElement("button");b.type="button";b.innerHTML="<i style=\\"background:"+C[q.cat][1]+"\\"></i>"+esc(q.title);b.addEventListener("click",function(){show(x)});pk.appendChild(b);});}else show(a);'
            'if(window.innerWidth<900)box.scrollIntoView({block:"nearest",behavior:"smooth"});});});'
'document.querySelectorAll(".cchip").forEach(function(b){b.addEventListener("click",function(){var on=b.getAttribute("aria-pressed")!=="true";b.setAttribute("aria-pressed",String(on));'
            'document.querySelectorAll(\'.spot[data-cat="\'+b.dataset.cat+\'"]\').forEach(function(x){x.style.display=on?"":"none"});});});})();</script>')


# ---------- Chasse aux secrets (page des secrets ; elle était sur l'accueil jusqu'au 31/12/2026) ----------
CHASSE_CSS = """<style>
.egg.found{border-color:var(--teal);background:#1C2A4A}
.check{display:inline-flex;align-items:center;gap:8px;min-height:40px;padding:0 14px;border-radius:999px;border:2px solid var(--teal);background:transparent;color:var(--white);font:700 14px Inter,sans-serif;cursor:pointer}
.egg.found .check{background:var(--teal);color:var(--night)}
.score{display:flex;align-items:center;gap:16px;flex-wrap:wrap;background:var(--night);border:1px solid var(--line);border-radius:16px;padding:16px 18px;margin-bottom:20px}
.score .big{font-family:'Archivo Black',sans-serif;font-size:34px;line-height:1;color:var(--yel);text-shadow:3px 3px 0 var(--pink)}
.score .bar{flex:1 1 200px;height:12px;border-radius:6px;background:#2E1A57;overflow:hidden}
.score .bar i{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--pink),var(--yel));transition:width .4s}
.score .rank{font-weight:700;color:var(--teal)}
.hint{margin-top:18px;color:var(--soft);font-size:14px}
.msg{min-height:22px;font-weight:700;font-size:14px}
.propose{margin-top:22px;padding:20px;border-radius:16px;background:linear-gradient(135deg,#2A0F4A,#4A1660);border:1px solid var(--line)}
.propose summary{cursor:pointer;font-weight:800;font-size:17px;list-style:none}
.propose summary::-webkit-details-marker{display:none}
.propose summary::after{content:' +';color:var(--yel)}
.propose[open] summary::after{content:' −'}
.propose form{display:grid;gap:10px;margin-top:14px}
.propose label{font-size:13px;font-weight:700;color:var(--soft)}
.propose input,.propose textarea{width:100%;border-radius:10px;border:2px solid var(--line);background:var(--night);color:var(--white);padding:10px 12px;font:15px Inter,sans-serif;box-sizing:border-box}
.propose textarea{min-height:90px;resize:vertical}
.propose .hp{position:absolute;left:-9999px}
.propose .btn{justify-self:start;background:var(--yel)}
</style>
"""
CHASSE_SCORE = """<div class="score" aria-live="polite">
<span class="big" id="sc">0/__N__</span>
<span class="bar"><i id="scbar"></i></span>
<span class="rank" id="rank">Touriste à Vice City</span>
</div>
"""
CHASSE_BAS = r"""<p class="hint">Coche ce que tu as trouvé en jeu : ta progression reste enregistrée sur ton appareil. Tu as découvert un secret qui n'est pas dans la liste ? Propose-le juste en dessous (ou en commentaire sur <a href="https://www.tiktok.com/@gtastucevice">TikTok</a>) : on vérifie et on t'ajoute avec ton pseudo.</p>
<details class="propose" id="proposer">
<summary>Proposer un secret</summary>
<form id="sec-form" novalidate>
<input class="hp" type="text" name="_honey" tabindex="-1" autocomplete="off" aria-hidden="true">
<label for="s-pseudo">Ton pseudo (pour te créditer)</label>
<input id="s-pseudo" aria-describedby="sec-msg" name="pseudo" maxlength="40" required>
<label for="s-titre">Le secret, en une phrase</label>
<input id="s-titre" aria-describedby="sec-msg" name="secret" maxlength="120" placeholder="Ex : un requin géant au large des Keys" required>
<label for="s-ou">Où exactement ? Comment le déclencher ?</label>
<textarea id="s-ou" aria-describedby="sec-msg" name="details" maxlength="1500" required></textarea>
<label for="s-lien">Lien vers une capture ou un clip (optionnel)</label>
<input id="s-lien" aria-describedby="sec-msg" name="lien" type="url" placeholder="https://…">
<p style="margin:0;font-size:12px;color:var(--soft)">Pas de leak, pas de spoiler d'histoire, pas de glitch d'argent : ces propositions ne seront pas publiées.</p>
<button class="btn" type="submit">Envoyer</button>
<div class="msg" id="sec-msg" role="status" aria-live="polite"></div>
</form>
</details>
<script>
/* Chasse aux secrets : on coche sans réécrire la page (le focus reste sur le bouton). */
(function(){
 const KEY='gtv_secrets';let found={};
 try{found=JSON.parse(localStorage.getItem(KEY)||'{}')||{}}catch(_){found={}}
 const RANKS=[[0,'Touriste à Vice City'],[0.34,'Explorateur de Leonida'],[0.67,'Chasseur de secrets'],[1,'Légende de Vice City 🌴']];
 const eggs=[...document.querySelectorAll('#eggs .egg')];
 function paint(){
  const n=eggs.filter(e=>found[e.id.slice(4)]).length,t=eggs.length,r=t?n/t:0;
  document.getElementById('sc').textContent=n+'/'+t;
  document.getElementById('scbar').style.width=(r*100)+'%';
  document.getElementById('rank').textContent=RANKS.filter(x=>r>=x[0]).pop()[1];
  eggs.forEach(e=>{const id=e.id.slice(4),b=e.querySelector('.check'),on=!!found[id];e.classList.toggle('found',on);
   if(b){b.setAttribute('aria-pressed',String(on));b.textContent=on?'✓ Trouvé':'Je l\'ai trouvé';}});
  document.querySelectorAll('[data-zone-count]').forEach(c=>{const z=c.dataset.zoneCount,in_=eggs.filter(e=>e.dataset.zone===z);
   c.textContent=in_.filter(e=>found[e.id.slice(4)]).length+'/'+in_.length;});
  document.querySelectorAll('.map .pin').forEach(p=>p.classList.toggle('found',!!found[p.dataset.id]));
  if(window.gtvEggFilter)window.gtvEggFilter();
 }
 document.getElementById('eggs').addEventListener('click',ev=>{const b=ev.target.closest('.check');if(!b)return;const id=b.dataset.id;
  if(found[id])delete found[id];else found[id]=1;try{localStorage.setItem(KEY,JSON.stringify(found))}catch(_){}paint();});
 window.gtvIsFound=id=>!!found[id];
 paint();
})();

/* Formulaires : message d'erreur relié au champ, focus sur le champ fautif */
function fieldError(input,msgEl,text){msgEl.textContent=text;msgEl.style.color='var(--yel)';input.setAttribute('aria-invalid','true');input.focus();}
function clearErrors(form){form.querySelectorAll('[aria-invalid]').forEach(i=>i.removeAttribute('aria-invalid'));}
function sendForm(data){return fetch('https://formsubmit.co/ajax/gtastucevice@gmail.com',{method:'POST',headers:{'Content-Type':'application/json',Accept:'application/json'},body:JSON.stringify(Object.assign({_template:'table',_captcha:'false'},data))}).then(r=>r.json()).then(j=>{if(String(j.success)!=='true')throw j;return j;});}
document.getElementById('sec-form').addEventListener('submit',e=>{
 e.preventDefault();const f=e.target,m=document.getElementById('sec-msg');clearErrors(f);
 if(f._honey.value)return;
 for(const [n,label] of [['pseudo','ton pseudo'],['secret','le secret en une phrase'],['details','l\'endroit et comment le déclencher']]){if(!f[n].value.trim())return fieldError(f[n],m,'Il manque '+label+'.');}
 if(f.lien.value.trim()&&!f.lien.checkValidity())return fieldError(f.lien,m,'Le lien doit commencer par https://');
 const b=f.querySelector('button');b.disabled=true;m.textContent='Envoi…';m.style.color='var(--soft)';
 sendForm({pseudo:f.pseudo.value.trim(),secret:f.secret.value.trim(),details:f.details.value.trim(),lien:f.lien.value.trim(),_subject:'Secret proposé : '+f.secret.value.trim().slice(0,60),type:'secret'})
 .then(()=>{m.textContent='Merci ! On vérifie en jeu et on te crédite si c\'est bon.';m.style.color='var(--teal)';f.reset();})
 .catch(()=>{m.textContent='Oups, ça n\'a pas marché. Réessaie ou écris à gtastucevice@gmail.com.';m.style.color='var(--yel)';}).finally(()=>b.disabled=false);
});
</script>"""


def hunt_html(secrets, check=True, link_prefix="", short=False):
    """Chasse aux secrets, version simple : barre collante Carte | Liste + progression ; vue Carte (fiche qui monte au toucher d'un repère) ; vue Liste par zone."""
    zones = [z for z in ZONE_ORDER if any(zone_of(s) == z for s in secrets)]
    if any(zone_of(s) == LOOSE[0] for s in secrets):
        zones.append(LOOSE[0])
    name = lambda z: ZONES[z][0] if z in ZONES else LOOSE[1]
    loose = sum(zone_of(s) == LOOSE[0] for s in secrets)
    bar = ('<div class="h2bar"><div class="seg" role="group" aria-label="Affichage">'
           '<button type="button" data-v="map" aria-pressed="true">🗺️ Carte</button><button type="button" data-v="list" aria-pressed="false">📋 Liste</button></div>'
           + (f'<span class="h2n"><b id="h2n">0/{len(secrets)}</b> trouvés<i class="h2bar-fill"><i id="h2fill"></i></i></span>' if check else f'<span class="h2n"><b>{len(secrets)}</b> secrets</span>')
           + '</div>')
    sheet = ('<div class="h2sheet" id="h2sheet" hidden role="dialog" aria-label="Le secret"><button type="button" class="h2x" aria-label="Fermer">×</button><div id="h2body"></div></div>')
    mapv = (f'<div class="h2map" data-pane="map">{map_svg(secrets, link_prefix)}'
            + (f'<p class="h2loose">+ {loose} secrets sans lieu précis : <button type="button" class="linkbtn" data-v="list">voir la liste</button></p>' if loose else "")
            + sheet + '</div>')
    groups = []
    for z in zones:
        items = [s for s in secrets if zone_of(s) == z]
        groups.append(f'<section class="egg-group" data-zone="{z}" aria-labelledby="zg-{z}"><h3 class="zg" id="zg-{z}">{e(name(z))} '
                      f'<span class="zgn" data-zone-count="{z}">{"0/" if check else ""}{len(items)}</span></h3><div class="eggs">'
                      + "".join(egg_card(x, check, short=short).replace("</article>", (f'<button type="button" class="tomap" data-id="{e(x["id"])}">📍 Voir sur la carte</button>' if z in ZONES else "") + "</article>") for x in items)
                      + "</div></section>")
    listv = ('<div class="h2list" data-pane="list" hidden>'
             + ('<label class="hide-found"><input type="checkbox" id="egg-hide"> Masquer ceux que j\'ai trouvés</label>' if check else "")
             + f'<div id="eggs">{"".join(groups)}</div></div>')
    return f'<div class="hunt2" data-check="{int(check)}">{bar}{mapv}{listv}</div>'


MAP_CSS = """
.map{margin:0 0 20px;background:var(--night);border:1px solid var(--line);border-radius:18px;padding:14px}
.map svg{display:block;width:100%;max-width:420px;margin:0 auto;height:auto}
.map .land path,.map .land ellipse{fill:#3A1D6B;stroke:#FF5FA2;stroke-width:2}
.map .lbl text{fill:#C9BFE8;font:700 13px Inter,sans-serif;letter-spacing:.5px}
.map .pin .dot{fill:#FF3D7F;stroke:#fff;stroke-width:2}
.map .pin .halo{fill:#FF3D7F;opacity:.25;animation:pinpulse 1.6s infinite;transform-box:fill-box;transform-origin:center}
.map .pin.found .dot{fill:#2EE6D6}.map .pin.found .halo{fill:#2EE6D6;animation:none;opacity:.2}
.map .pin:focus-visible .dot{stroke:#FFE45C;stroke-width:4}
@keyframes pinpulse{50%{transform:scale(1.5);opacity:0}}
.map figcaption{margin-top:10px;font-size:13px;color:var(--mute);text-align:center}
.map .land .isle{fill:#3A1D6B}.map .bridge{fill:none;stroke:#FF5FA2;stroke-width:1;stroke-dasharray:2 3;opacity:.7}.map .relief path{fill:#4C2A85;stroke:#7B5BB8;stroke-width:1}.map .lake{fill:#1F0E45;stroke:#7FB2FF;stroke-width:1.5;opacity:.9}.map .marsh path{fill:none;stroke:#2EE6D6;stroke-width:1.2;opacity:.45}.map .river{fill:none;stroke:#7FB2FF;stroke-width:1.5;opacity:.5}.map .city rect{fill:#FFE45C;opacity:.35}.map-big svg{max-width:760px;background:#08B0CC;border-radius:14px}.map-real svg{background:#08B0CC;border-radius:14px}.carte-tools{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 14px}.cchip i,.clist h3 i,.si-cat i{display:inline-block;width:12px;height:12px;border-radius:50%;margin-right:6px;vertical-align:-1px}.cchip{display:inline-flex;align-items:center;min-height:40px;padding:0 14px;border-radius:999px;background:var(--night2);border:1px solid var(--line);color:var(--white);font:700 14px Inter,sans-serif;cursor:pointer}.cchip[aria-pressed=false]{opacity:.45}.cchip b{margin-left:4px;color:var(--mute)}.spot{cursor:pointer}.spot .dot{stroke:#fff;stroke-width:2}.spot .halo{opacity:.22}.spot.on .dot{stroke:#FFE45C;stroke-width:4}.spot:focus-visible .dot{stroke:#FFE45C;stroke-width:4}.spot-info{background:var(--night2);border:1px solid var(--line);border-radius:18px;padding:18px;margin:0 0 20px}.spot-info h3{margin:6px 0 8px}.si-cat{font-size:13px;color:var(--mute);margin:0}.si-hint{color:var(--soft);margin:0}.si-pick{display:grid;gap:8px}.si-pick button{display:flex;align-items:center;text-align:left;min-height:44px;padding:8px 14px;border-radius:12px;background:var(--night);border:1px solid var(--line);color:var(--white);font:700 15px Inter,sans-serif;cursor:pointer}.si-pick i{flex:none;width:12px;height:12px;border-radius:50%;margin-right:10px}.cmaps{display:grid;gap:16px;margin:0 0 10px}.cmaps img{width:100%;height:auto;border-radius:14px;border:1px solid var(--line)}.cmaps figcaption{font-size:13px;color:var(--mute);margin-top:6px}@media (min-width:900px){.cmaps{grid-template-columns:1fr 1fr}}.clists{display:grid;gap:16px}.clist ul{margin:0;padding-left:18px}.clist li{margin:0 0 10px;color:var(--soft)}.cz{font-size:12px;color:var(--mute)}@media (min-width:900px){.carte-grid{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:22px;align-items:start}.spot-info{position:sticky;top:90px}.clists{grid-template-columns:1fr 1fr}}.map-loose{margin:10px 0 0;font-size:14px;color:var(--soft);text-align:center}
.egg.flash{border-color:var(--yel);box-shadow:0 0 0 3px var(--yel)}
@media (min-width:900px){.hunt-grid{display:grid;grid-template-columns:380px minmax(0,1fr);gap:22px;align-items:start}.hunt-grid .map{position:sticky;top:90px}}
"""

SEARCH_CSS = """
.nav-search{display:inline-flex;align-items:center;gap:6px}
.nav-search .ico{flex:none}
.homesearch{display:flex;align-items:center;gap:8px;margin:0 0 18px;background:var(--night2);border:2px solid var(--line);border-radius:14px;padding:6px 6px 6px 14px;max-width:720px}
.homesearch:focus-within{border-color:var(--teal)}
.homesearch .hs-ico{color:var(--mute);flex:none}
.homesearch input{flex:1;min-width:0;height:44px;border:0;background:transparent;color:var(--white);font:16px Inter,sans-serif;outline:none}
.homesearch input::placeholder{color:var(--mute)}
.homesearch .btn{min-height:42px;padding:0 16px}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.sres{display:flex;flex-direction:column;gap:10px;margin-top:18px}
.sres .post{display:grid;grid-template-columns:180px minmax(0,1fr);align-items:center}
.sres .post img{width:180px;height:100%;min-height:110px;aspect-ratio:auto;object-fit:cover}
.sres .post p{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.sres .egglink{display:block;padding:14px 16px;border-radius:14px;background:var(--night2);border:1px solid var(--line);color:var(--white);text-decoration:none}
.sres .egglink:hover{border-color:var(--pink2)}
.sres .egglink small{display:block;color:var(--soft);margin-top:4px}
.sugg{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.sugg button{min-height:38px;padding:0 14px;border-radius:999px;border:1px solid var(--line);background:var(--night2);color:var(--white);font:700 14px Inter,sans-serif;cursor:pointer}
.scount{color:var(--mute);font-size:14px;margin-top:14px}
mark{background:rgba(255,228,92,.3);color:inherit;border-radius:3px}
@media (max-width:640px){.nav-search span{display:none}.homesearch .btn{display:none}.homesearch{margin-bottom:14px}}
"""

MOBILE_CSS = """
@media (max-width:640px){
 header .wrap{gap:4px 12px;padding-top:8px;padding-bottom:6px}
 .brand b{font-size:17px}.brand i{font-size:24px}
 header nav a{white-space:nowrap}
 section{padding:34px 0}
 .une{padding-top:18px}
 a.lead{min-height:300px}a.lead .txt{padding:18px}
 a.lead p{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;font-size:15px}
 .facts{display:flex;overflow-x:auto;gap:8px;margin-top:16px;padding-bottom:4px;scroll-snap-type:x mandatory;scrollbar-width:none}
 .facts::-webkit-scrollbar{display:none}
 .fact{flex:0 0 auto;padding:10px 14px;scroll-snap-align:start}.fact b{font-size:16px}.fact span{font-size:12px}
 .chips,.topics{flex-wrap:nowrap;overflow-x:auto;scrollbar-width:none;padding-bottom:4px}
 .chips::-webkit-scrollbar,.topics::-webkit-scrollbar{display:none}
 .chip,.topics a{flex:none}
 .feed{grid-template-columns:1fr;gap:10px}
 .post{display:grid;grid-template-columns:104px minmax(0,1fr);align-items:center;border-radius:14px}
 .post img{width:104px;height:100%;min-height:92px;aspect-ratio:auto}
 .post .b{padding:10px 12px;gap:5px}
 .post h2,.post h3{font-size:15px}
 .post p{display:none}
 .eggs{gap:10px}.egg{padding:14px}.egg h3{font-size:16px}
 .eggs.short .egg:nth-child(n+5){display:none}
 .more-eggs{display:flex!important}
 h1.page,h1{font-size:26px}
}
.more-eggs{display:none;justify-content:center;margin-top:14px}
"""


SEARCH_JS = r"""<script>
const HUBS=__HUBS__;
const CATS={actu:'Actu',test:'Tests',astuce:'Astuces',secret:'Secrets',drama:'Drama',guide:'Guides'};
const ST=__ST__;
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const norm=s=>String(s).normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
let ARTS=[],EGGS=[];
const q=document.getElementById('q'),out=document.getElementById('sres'),cnt=document.getElementById('scount');
const flat=a=>(a.body||[]).map(b=>typeof b==='string'?b:b.h2||(b.steps||[]).map(s=>s.t+' '+s.d).join(' ')||((b.controls||{}).rows||[]).map(r=>r.join(' ')).join(' ')).join(' ')+' '+(a.quick||'');
const thumb=src=>/^assets\/[^/]+\.jpg$/.test(src)?src.replace(/^assets\/(.+)\.jpg$/,'assets/thumbs/$1-480.jpg'):src;
function score(words,fields){let t=0;for(const w of words){let hit=false;fields.forEach(([txt,wt])=>{if(norm(txt).includes(w)){t+=wt;hit=true}});if(!hit)return 0}return t}
function hl(s,words){let h=esc(s);words.forEach(w=>{if(w.length<2)return;const n=norm(h);let i=n.indexOf(w);if(i>=0)h=h.slice(0,i)+'<mark>'+h.slice(i,i+w.length)+'</mark>'+h.slice(i+w.length)});return h}
function run(){
 const v=q.value.trim();history.replaceState(null,'',v?'?q='+encodeURIComponent(v):location.pathname);
 const words=norm(v).split(/\s+/).filter(w=>w.length>1);
 if(!words.length){out.innerHTML='';cnt.textContent='';return}
 const r=[];
 HUBS.forEach(h=>{const s=score(words,[[h.nav,6],[h.title,3],[h.desc,1]]);if(s)r.push([s+5,`<a class="egglink" href="${h.slug}.html"><span class="cat c-guide">Sujet</span> <strong>${hl(h.title,words)}</strong><small>${esc(h.desc)}</small></a>`])});
 ARTS.forEach(a=>{const s=score(words,[[a.title,6],[a.chapo,3],[flat(a),1]]);if(s)r.push([s,`<a class="post" href="actus/${esc(a.slug)}.html"><img src="${esc(thumb(a.img))}" alt="" loading="lazy" width="480" height="270"><div class="b"><div class="meta"><span class="cat c-${esc(a.cat)}">${CATS[a.cat]||esc(a.cat)}</span></div><h3>${hl(a.title,words)}</h3><p>${esc(a.chapo)}</p></div></a>`])});
 EGGS.forEach(e=>{const s=score(words,[[e.title,6],[e.where,3],[e.how,2]]);if(s)r.push([s,`<a class="egglink" href="gta-6-easter-eggs.html#egg-${esc(e.id)}"><span class="cat c-secret">Secret</span> <span class="st st-${esc(e.status)}">${ST[e.status]||''}</span> <strong>${hl(e.title,words)}</strong><small>Où : ${esc(e.where)}</small></a>`])});
 r.sort((a,b)=>b[0]-a[0]);
 cnt.textContent=r.length?r.length+' résultat'+(r.length>1?'s':''):'';
 out.innerHTML=r.length?r.map(x=>x[1]).join(''):'<p>Rien trouvé pour « '+esc(v)+' ». Essaie un autre mot, ou demande-nous en commentaire sur <a href="https://www.tiktok.com/@gtastucevice" target="_blank" rel="noopener">TikTok</a> : on en fera peut-être un guide.</p>';
}
q.addEventListener('input',run);
document.querySelectorAll('.sugg button').forEach(b=>b.onclick=()=>{q.value=b.textContent;run();q.focus()});
Promise.all([fetch('articles.json').then(r=>r.json()),fetch('secrets.json').then(r=>r.json())]).then(([a,e])=>{ARTS=a.filter(x=>!x.merged_into).sort((x,y)=>y.date.localeCompare(x.date));EGGS=e;const p=new URLSearchParams(location.search).get('q');if(p){q.value=p}run()});
</script>"""

SEARCH_BODY = """<form class="homesearch" role="search" onsubmit="return false"><label class="sr" for="q">Rechercher</label>__ICON__<input id="q" type="search" placeholder="Une astuce, un secret, un lieu…" autocomplete="off" autofocus></form>
<div class="sugg" aria-label="Recherches populaires"><button type="button">argent</button><button type="button">police</button><button type="button">Bigfoot</button><button type="button">carte</button><button type="button">réglages PS5</button><button type="button">spoilers</button></div>
<p class="scount" id="scount" role="status" aria-live="polite"></p>
<div class="sres feed" id="sres"></div>"""


def chips_html(cats, label, current="all"):
    return (f'<div class="chips" role="group" aria-label="{e(label)}">'
            + "".join(f'<button class="chip" type="button" data-c="{c}" aria-pressed="{str(c == current).lower()}">{"Tout" if c == "all" else e(CATS[c])}</button>' for c in cats)
            + "</div>")


def shared_chrome(t, prefix="", current=""):
    """Remplace la navigation et le pied de page d'une page écrite à la main par les modèles communs."""
    t = fill(t, "nav", nav_html(prefix, current))
    t = fill(t, "footer", footer_inner(prefix))
    return t


# ---------- Le matos (piloté par matos.json) ----------
CADEAUX_SLUG = "gta-6-idees-cadeaux.html"
CADEAUX_TITLE = "Idées cadeaux GTA 6 pour Noël 2026 : quoi offrir (PS5 et Xbox)"
CADEAUX_DESC = "Quoi offrir à un fan de GTA 6 pour Noël : le jeu, la manette DualSense édition limitée, une carte PlayStation ou Xbox, un SSD. Ce qu'il faut vérifier avant d'acheter."
AMAZON_TAG = "gtastucevice-21"
MATOS_CSS = """
.mfilters{margin:0 0 6px}
.mfilters .chips{display:flex;flex-wrap:wrap;gap:8px}
.mfilters .chip{min-height:44px;padding:0 16px;border-radius:999px;border:1px solid var(--line);background:var(--night2);color:var(--white);font:700 14px Inter,sans-serif;cursor:pointer}
.mfilters .chip[aria-pressed="true"]{background:var(--white);color:var(--night);border-color:var(--white)}
.scount{color:var(--soft);font-size:14px;margin:8px 0 0;min-height:1em}
.msec{margin:34px 0 14px;font-family:'Archivo Black',sans-serif;font-weight:400;font-size:clamp(24px,3vw,30px)}
.item h3{margin:0 0 6px;font-family:'Archivo Black',sans-serif;font-weight:400;font-size:22px;line-height:1.15}
.item.noill{grid-template-columns:1fr}
.item .plats{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 10px}
.item .plat{font-size:11px;font-weight:700;padding:2px 8px;border-radius:6px;border:1px solid var(--line);color:var(--soft)}
.item .msrc{font-size:13px;color:var(--mute);margin:0 0 12px}
.kit{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:18px 0 8px}.kit a{display:flex;flex-direction:column;background:var(--night2);border:1px solid var(--line);border-radius:18px;overflow:hidden;text-decoration:none;color:var(--white)}
.kit a:hover{border-color:var(--yellow,#FFE45C);transform:translateY(-2px)}.kit img{width:100%;aspect-ratio:16/9;object-fit:cover;display:block}.kit b{display:block;padding:12px 14px 2px;font:400 18px 'Archivo Black',sans-serif}.kit small{display:block;padding:0 14px 14px;color:var(--soft);font-size:13px}
.kit-t{font:400 20px 'Archivo Black',sans-serif;margin:26px 0 0}.kit-n{display:inline-flex;width:28px;height:28px;border-radius:50%;background:var(--pink);color:var(--night);align-items:center;justify-content:center;font:400 14px 'Archivo Black',sans-serif;margin:12px 0 0 14px}
.mnav{display:flex;gap:8px;overflow-x:auto;padding:4px 0 10px;margin:8px 0 0;scrollbar-width:none}.mnav a{flex:0 0 auto;padding:8px 14px;border-radius:999px;background:var(--night2);border:1px solid var(--line);color:var(--white);text-decoration:none;font:700 14px Inter,sans-serif}
.keys{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 12px}.keys span{background:#2B1257;border:1px solid #5B3A9A;color:#fff;font:700 13px Inter,sans-serif;padding:6px 10px;border-radius:10px}
.keys span:first-child{background:#FFE45C;color:#170A33;border-color:#FFE45C}
.item details{margin:0 0 12px}.item summary{cursor:pointer;color:var(--teal);font-weight:700;font-size:14px;padding:6px 0}.item details ul{margin-top:6px}
.item .links .btn.aff{font-size:16px;padding:12px 18px}
@media (max-width:640px){.kit{grid-template-columns:1fr}.kit a{flex-direction:row;align-items:center}.kit img{width:120px;flex:0 0 120px;aspect-ratio:4/3}.kit-n{display:none}}
.item .why a,.item li a{color:var(--teal)}
@media (max-width:640px){.item h3{font-size:20px}}
"""


MATOS_DISC = "<p class=\"disc\">Transparence : certains liens de cette page sont des liens affiliés. Si tu achètes après avoir cliqué, GTASTUCE VICE touche une petite commission, sans que ça te coûte plus cher. C'est ce qui nous permet de rester gratuits. On ne recommande que des critères qu'on vérifierait pour nous-mêmes. <strong>En tant que Partenaire Amazon, GTASTUCE VICE réalise un bénéfice sur les achats remplissant les conditions requises.</strong> Les prix et la disponibilité sont ceux affichés par le vendeur au moment de ta visite. Site non affilié à Sony ni à Microsoft.</p>"


def amazon(q):
    from urllib.parse import quote_plus
    return f"https://www.amazon.fr/s?k={quote_plus(q)}&amp;tag={AMAZON_TAG}"


def matos_html(m):
    labels = {p["id"]: p["label"] for p in m["platforms"]}
    IT = {x["id"]: x for x in m["items"]}
    out = ['<div class="mfilters"><div class="chips" role="group" aria-label="Filtrer par plateforme">'
           + "".join(f'<button class="chip" type="button" data-p="{p["id"]}" aria-pressed="{str(p["id"] == "all").lower()}">{e(p["label"])}</button>' for p in m["platforms"])
           + '</div><p class="scount" id="mcount" role="status" aria-live="polite"></p></div>',
           f'<section class="quick" aria-labelledby="mq-t"><h2 id="mq-t">L\'essentiel</h2><p>{e(m["intro_quick"])}</p></section>',
           '<p class="kit-t">Le kit en 3 achats</p><div class="kit">' + "".join(
               f'<a href="#{e(k["id"])}"><span class="kit-n">{n}</span><img src="{e(IT[k["id"]]["ill"])}" alt="" width="640" height="360" loading="lazy"><span><b>{e(k["t"])}</b><small>{e(k["s"])}</small></span></a>'
               for n, k in enumerate(m.get("kit", []), 1)) + '</div>',
           '<nav class="mnav" aria-label="Rubriques">' + "".join(f'<a href="#sec-{e(sc["id"])}">{e(sc["title"])}</a>' for sc in m["sections"]) + '</nav>',
           MATOS_DISC]
    for sec in m["sections"]:
        items = [x for x in m["items"] if x["section"] == sec["id"]]
        if not items:
            continue
        out.append(f'<div class="mgroup" data-sec="{sec["id"]}"><h2 class="msec" id="sec-{sec["id"]}">{e(sec["title"])}</h2>')
        for x in items:
            ill = f'<img class="ill" src="{e(x["ill"])}" alt="{e(x.get("ill_alt", ""))}" width="640" height="360" loading="lazy">' if x.get("ill") else ""
            tag = status_badge(x["status"]) if x.get("status") else f'<span class="tag">{e(x["tag"])}</span>'
            plats = "".join(f'<span class="plat">{e(labels[p])}</span>' for p in x["plats"])
            lis = "".join(f"<li>{li}</li>" for li in x["list"])  # HTML écrit à la main dans matos.json (liens internes, gras)
            src = f'<p class="msrc">Source : <a href="{e(x["source"]["u"])}" target="_blank" rel="noopener">{e(x["source"]["t"])}</a></p>' if x.get("source") else ""
            links = []
            for i, l in enumerate(x["links"]):
                if l.get("url"):
                    links.append(f'<a class="ghost" href="{e(l["url"])}" target="_blank" rel="noopener">{e(l["label"])}</a>')
                else:
                    cls = "btn aff" if i == 0 else "ghost aff"
                    links.append(f'<a class="{cls}" href="{amazon(l["q"])}" target="_blank" rel="sponsored noopener" data-goatcounter-click="matos-{e(x["id"])}-{i + 1}" data-goatcounter-title="{e(l["label"])}">{e(l["label"])}<span class="sr-only"> (Amazon, lien affilié)</span></a>')
            lk = f'<div class="links">{"".join(links)}</div>' if links else ""
            out.append(f'<section class="item{"" if ill else " noill"}" id="{e(x["id"])}" data-plats="{" ".join(x["plats"])}">{ill}<div class="itxt">'
                       f'{tag}<h3>{e(x["title"])}</h3><div class="plats">{plats}</div>'
                       + ('<div class="keys">' + "".join(f"<span>{e(k)}</span>" for k in x.get("key", [])) + '</div>' if x.get("key") else "")
                       + f'<p class="why">{x["why"]}</p>{src}{lk}<details><summary>Ce qu\'il faut vérifier avant d\'acheter ({len(x["list"])} points)</summary><ul>{lis}</ul></details></div></section>')
        out.append("</div>")
    return "\n".join(out)


# ---------- Accueil « espace » (assets/accueil/) ----------
# Porte « Tutos » de l'accueil : guides choisis par besoin, le reste va tout seul dans « Tous les autres guides ».
ACCUEIL_TUTOS = [
    ("Gagner de l'argent", "sac", ["guide-gagner-argent-rapidement-gta-6", "guide-choisir-braquage-carte-securite-butin-gta-6", "guide-receleurs-tyrone-dunk-vendre-butin-gta-6"]),
    ("Avoir une voiture", "garage", ["guide-voler-voiture-cloner-cle-gta-6", "guide-voitures-plus-rapides-gta-6", "guide-liste-de-randy-voitures-gta-6", "guide-meilleures-modifs-voitures-gta-6"]),
    ("Semer la police", "recherche", ["guide-police-semer-les-flics-gta-6", "guide-profil-criminel-gta-6"]),
    ("Réussir un braquage", "masque", ["guide-braquer-superette-gta-6", "guide-braquer-banque-gta-6", "guide-braquage-bijouterie-gta-6"]),
    ("Trouver les secrets", "loupe", ["guide-quete-ovni-aliens-gta-6", "2026-11-26-portail-vice-city-2002-tommy-chemise-velo-gta-6", "guide-armes-uniques-gta-6"]),
    ("Finir à 100 %", "trophee", ["guide-100-pourcent-gta-6", "guide-trophees-succes-gta-6", "guide-points-de-non-retour-gta-6"]),
]


ACCUEIL_CODES = [  # id de codes-lieux.json, capture où l'on voit le code ou le coffre
    ("brooks", "brooks-boatworks-coffre-code-6823-gta-6"), ("cascara", "la-cascara-coffre-code-6969-gta-6"),
    ("kingpin", "brooks-boatworks-carte-murale-3-codes-gta-6"), ("noflushers", "box-no-flusher-code-8554013-fiche-gta-6")]
ACCUEIL_TRICHE = ["argent", "armure", "munitions-infinies", "reparer", "tank", "lazer", "thrax", "parachute"]


def vignette(a):
    """Petite image d'un article (480 px si elle existe)."""
    tl, _ = thumbs(a["img"])
    return tl[0][0] if tl else a["img"]


def ligne_article(a):
    return (f'<a class="la" href="actus/{e(a["slug"])}.html"><img src="{e(vignette(a))}" alt="" width="480" height="270" loading="lazy" decoding="async"><span>{e(a["title"])}</span></a>')


def accueil_data(arts):
    """assets/accueil/data.js : codes, triches et titres d'articles pour les portes de l'accueil."""
    J = lambda n: json.load(open(os.path.join(ROOT, n), encoding="utf-8"))
    lieux = [dict({k: x[k] for k in ("id", "cat", "nom", "zone", "codes", "ou", "gain", "x", "y", "exact") if x.get(k) is not None}, vu=bool(x.get("vu"))) for x in J("codes-lieux.json")["lieux"]]
    triche = [{k: c[k] for k in ("id", "cat", "name", "effect", "code", "unlock") if k in c} for c in J("codes.json")["codes"]]
    art = [{"s": a["slug"], "t": a["title"], "i": vignette(a)} for a in arts]
    js = "".join(f"const {n}={json.dumps(v, ensure_ascii=False)};\n" for n, v in (("LIEUX", lieux), ("TRICHE", triche), ("ARTICLES", art)))
    open(os.path.join(ROOT, "assets/accueil/data.js"), "w", encoding="utf-8").write(js)


def build_static_pages(arts, secrets):
    # Le plus récent d'abord, en comptant les mises à jour : une page refaite remonte en tête.
    arts = sorted(arts, key=lambda a: a.get("updated", a["date"]), reverse=True)
    home = arts
    guides = [a for a in arts if a["cat"] in ("guide", "astuce")]
    guides.sort(key=lambda a: 0 if a.get("teste") else 1)  # guides testés en jeu en tête
    # ---------- Accueil (rendu complet au build : plus de second rendu en JavaScript) ----------
    p = os.path.join(ROOT, "index.html"); t = open(p, encoding="utf-8").read()
    t = fill(t, "head", head_block("", "GTAstuce Vice – Astuces, actus et secrets GTA 6 en français",
                                   "GTASTUCE VICE (GTAstuce) : astuces GTA 6, actus, guides, easter eggs et secrets de Leonida, en français, sourcés et sans spoiler."))
    accueil_data(arts)
    lieux = json.load(open(os.path.join(ROOT, "codes-lieux.json"), encoding="utf-8"))["lieux"]
    t = fill(t, "ncodes", str(sum(len(x["codes"]) for x in lieux)))
    t = fill(t, "ntriche", str(len(json.load(open(os.path.join(ROOT, "codes.json"), encoding="utf-8"))["codes"])))
    t = fill(t, "nsecrets", f"Les {len(secrets)} secrets à cocher")
    par_id = {x["id"]: x for x in lieux}
    t = fill(t, "hcodes", "".join(
        f'<a href="gta-6-codes-coffres.html#{i}" data-code="{i}"><img src="{e(thumbs(f"assets/captures/{im}.jpg")[0][0][0])}" alt="" width="480" height="360" loading="lazy" decoding="async">'
        f'<strong>{e(par_id[i]["codes"][-1][1])}</strong><b>{e(par_id[i]["nom"])}</b><small>{e(par_id[i]["zone"])}</small></a>' for i, im in ACCUEIL_CODES))
    triche = {c["id"]: c for c in json.load(open(os.path.join(ROOT, "codes.json"), encoding="utf-8"))["codes"]}
    t = fill(t, "htriche", "".join(
        f'<a href="gta-6-codes-triche.html#code-{i}" data-t="{i}"><img src="/assets/objets/{i}.webp" alt="" width="480" height="360" loading="lazy" decoding="async"><b>{e(triche[i]["name"])}</b></a>' for i in ACCUEIL_TRICHE))
    jour = lambda a: a.get("updated", a["date"])
    t = fill(t, "news", "".join(f'<li><a href="actus/{e(a["slug"])}.html"><img src="{e(vignette(a))}" alt="" width="480" height="270" loading="lazy" decoding="async"><span>{e(a["title"])}</span><time datetime="{jour(a)[:10]}">{fr_date(jour(a)).rsplit(" ", 1)[0]}</time></a></li>' for a in home[:6]))
    by = {a["slug"]: a for a in arts}
    groupes = []
    for titre, objet, slugs in ACCUEIL_TUTOS:
        for x in slugs:
            assert x in by, ("ACCUEIL_TUTOS : guide introuvable", x)
        groupes.append((titre, objet, [by[x] for x in slugs]))
    choisis = {x for *_, l in ACCUEIL_TUTOS for x in l}
    groupes.append(("Tous les autres guides", "telephone", [a for a in guides if a["slug"] not in choisis]))
    t = fill(t, "tutos", "".join(f'<details class="g" name="tuto"{" open" if not i else ""}><summary><img src="/assets/objets/{o}.webp" alt="" width="480" height="360" loading="lazy">{e(n)}</summary>' + "".join(map(ligne_article, l)) + "</details>" for i, (n, o, l) in enumerate(groupes)))
    t = fill(t, "tout", "".join(map(ligne_article, home)))
    t = fill(t, "ld", '<script type="application/ld+json">' + json.dumps([
        {"@context": "https://schema.org", "@type": "WebSite", "name": "GTASTUCE VICE", "alternateName": ["GTAstuce", "GTA Stuce", "GTAstuce Vice", "gtastucevice"], "url": BASE + "/", "inLanguage": "fr-FR",
         "potentialAction": {"@type": "SearchAction", "target": BASE + "/recherche.html?q={search_term_string}", "query-input": "required name=search_term_string"}},
        {"@context": "https://schema.org", "@type": "Organization", "name": "GTASTUCE VICE", "alternateName": "GTAstuce", "url": BASE + "/", "logo": BASE + "/favicon-512.png", "email": "gtastucevice@gmail.com",
         "sameAs": ["https://www.tiktok.com/@gtastucevice", "https://www.instagram.com/gtastucevice/", "https://www.youtube.com/@gtastucevice"]}], ensure_ascii=False) + "</script>")
    # Version des fichiers de l'accueil : change dès qu'un fichier change (sinon le navigateur garde l'ancien)
    v = hashlib.sha1(b"".join(open(os.path.join(ROOT, "assets/accueil", f), "rb").read() for f in ("style.css", "app.js", "scene.js", "ile.js", "data.js"))).hexdigest()[:8]
    t = re.sub(r"(/assets/accueil/(?:style\.css|app\.js|data\.js))\?v=\w+", rf"\1?v={v}", t)
    open(p, "w", encoding="utf-8").write(t)
    # ---------- Liste des actus (statique + filtre) ----------
    p = os.path.join(ROOT, "actus.html"); t = open(p, encoding="utf-8").read()
    t = fill(t, "head", head_block("actus.html", "Actus GTA 6 – GTASTUCE VICE", "Toute l'actu GTA 6 en français : news, tests, astuces, secrets et dramas, sourcés."))
    t = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="Toute l\'actu GTA 6 en français : news, tests, astuces, secrets et dramas, sourcés.">', t, count=1)
    t = shared_chrome(t, "", "actus.html")
    t = fill(t, "css", SEARCH_CSS + MOBILE_CSS)
    cats = ["all"] + [c for c in CATS if any(a["cat"] == c for a in arts)]
    t = fill(t, "actuslist", '<div class="kicker">Le fil GTA 6</div><h1 class="ptitle">Les actus</h1>'
             '<p class="plead">News, tests, astuces, guides, secrets et dramas de GTA 6. Chaque info est sourcée : si c\'est une rumeur ou à tester en jeu, on te le dit.</p>'
             + chips_html(cats, "Filtrer par catégorie") + '<p class="scount" id="fcount" role="status" aria-live="polite"></p>'
             '<div class="feed">' + "".join(post_card(a, h="h2", attrs=f' data-cat="{e(a["cat"])}"') for a in arts) + "</div>"
             '<p class="note">Images : Rockstar Games (captures officielles), sauf mention contraire. Site de fans non officiel, non affilié à Rockstar Games ni à Take-Two.</p>')
    open(p, "w", encoding="utf-8").write(t)
    # ---------- Matos ----------
    p = os.path.join(ROOT, "matos.html"); t = open(p, encoding="utf-8").read()
    t = fill(t, "head", head_block("matos.html", "Le matos pour GTA 6 : PS5, Xbox, PC et créateurs", "Le matos utile pour GTA 6 sur PS5 et Xbox Series, et pour filmer tes parties : stockage, casque, manette, écran, réseau. Les critères à vérifier avant d'acheter."))
    t = re.sub(r"<title>.*?</title>", "<title>Le matos pour GTA 6 : PS5, Xbox, PC et créateurs</title>", t, count=1)
    t = re.sub(r'<meta name="description" content="[^"]*">', '<meta name="description" content="Le matos utile pour GTA 6 sur PS5 et Xbox Series, et pour filmer tes parties : stockage, casque, manette, écran, réseau. Les critères avant d\'acheter.">', t, count=1)
    t = shared_chrome(t, "", "matos.html")
    t = fill(t, "css", SEARCH_CSS + MOBILE_CSS + MATOS_CSS)
    matos = json.load(open(os.path.join(ROOT, "matos.json"), encoding="utf-8"))
    for x in matos["items"]:  # garde-fous
        assert x["section"] in {s["id"] for s in matos["sections"]}, x["id"]
        assert set(x["plats"]) <= {p["id"] for p in matos["platforms"]}, x["id"]
    t = fill(t, "matos", matos_html(matos))
    open(p, "w", encoding="utf-8").write(t)
    # ---------- Idées cadeaux (même moteur que Le matos, piloté par cadeaux.json) ----------
    p = os.path.join(ROOT, CADEAUX_SLUG); t = open(p, encoding="utf-8").read()
    t = fill(t, "head", head_block(CADEAUX_SLUG, CADEAUX_TITLE, CADEAUX_DESC))
    t = re.sub(r"<title>.*?</title>", f"<title>{e(CADEAUX_TITLE)}</title>", t, count=1)
    t = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{e(CADEAUX_DESC)}">', t, count=1)
    t = shared_chrome(t, "", CADEAUX_SLUG)
    t = fill(t, "css", SEARCH_CSS + MOBILE_CSS + MATOS_CSS)
    cad = json.load(open(os.path.join(ROOT, "cadeaux.json"), encoding="utf-8"))
    for x in cad["items"]:
        assert x["section"] in {s["id"] for s in cad["sections"]}, x["id"]
        assert set(x["plats"]) <= {p["id"] for p in cad["platforms"]}, x["id"]
    t = fill(t, "matos", matos_html(cad).replace('data-goatcounter-click="matos-', 'data-goatcounter-click="cadeau-'))
    open(p, "w", encoding="utf-8").write(t)
    # ---------- Pages simples ----------
    org = {"@context": "https://schema.org", "@type": "Organization", "name": "GTASTUCE VICE", "url": BASE + "/", "logo": f"{BASE}/favicon-512.png", "email": "gtastucevice@gmail.com",
           "sameAs": ["https://www.tiktok.com/@gtastucevice", "https://www.instagram.com/gtastucevice/", "https://www.youtube.com/@gtastucevice"]}
    open(os.path.join(ROOT, "a-propos.html"), "w", encoding="utf-8").write(
        simple_page("a-propos.html", "Qui sommes-nous", "Qui est derrière GTASTUCE VICE, comment on choisit et vérifie nos infos sur GTA 6, et comment nous contacter.",
                    "Qui sommes-nous ?", "GTASTUCE VICE", ABOUT_BODY, org))
    open(os.path.join(ROOT, "contact.html"), "w", encoding="utf-8").write(
        simple_page("contact.html", "Contact", "Contacter GTASTUCE VICE : email, correction d'un article, secret trouvé en jeu, réseaux sociaux.",
                    "Nous contacter", "GTASTUCE VICE", CONTACT_BODY, {"@context": "https://schema.org", "@type": "ContactPage", "url": f"{BASE}/contact.html", "about": org}, topics=False))
    open(os.path.join(ROOT, "mentions-legales.html"), "w", encoding="utf-8").write(
        simple_page("mentions-legales.html", "Mentions légales et confidentialité", "Mentions légales, hébergeur, données personnelles, mesure d'audience et liens affiliés du site GTASTUCE VICE.",
                    "Mentions légales et confidentialité", "GTASTUCE VICE", LEGAL_BODY, topics=False))
    # ---------- Recherche ----------
    hubs_js = json.dumps([{"slug": LIEUX_SLUG, "nav": "Codes coffres portes garages code coffre", "title": LIEUX_TITLE, "desc": "Tous les codes à taper dans GTA 6 et leur position : coffres de gangs, garages, bunkers et portes."}, {"slug": "gta-6-codes-triche", "nav": "Codes de triche cheats", "title": "Codes de triche GTA 6 : les 61 cheats PS5 et Xbox", "desc": "Les 61 combinaisons de GTA 6 : argent, tank, munitions, véhicules, météo, filtres, et comment les débloquer."}]
                         + [{k: h[k] for k in ("slug", "nav", "title", "desc")} for h in HUBS], ensure_ascii=False)
    sp = simple_page("recherche.html", "Rechercher", "Cherche une astuce, un guide ou un secret de GTA 6 sur GTASTUCE VICE.",
                     "Rechercher", "GTASTUCE VICE", SEARCH_BODY.replace("__ICON__", SEARCH_ICO.replace('class="ico"', 'class="ico hs-ico"')) + legend_html())
    sp = sp.replace("</body>", SEARCH_JS.replace("__HUBS__", hubs_js).replace("__ST__", json.dumps(EGG_ST, ensure_ascii=False)) + "\n</body>")
    sp = sp.replace('<meta name="robots" content="max-image-preview:large">', '<meta name="robots" content="noindex,follow">')
    open(os.path.join(ROOT, "recherche.html"), "w", encoding="utf-8").write(sp)
    # ---------- Pages sujets ----------
    hub_dates = {}
    for h in HUBS:
        main_, side = hub_articles(h, arts)
        lst = main_ + side
        hub_dates[h["slug"]] = max([a.get("updated", a["date"]) for a in lst] + [h.get("maj", "")], default="")[:10]
        body = f'<p class="lead">{e(h["intro"])}</p>'
        if hub_dates[h["slug"]]:
            body += f'<p class="updated">Mis à jour le {fr_date(hub_dates[h["slug"]])}</p>'
        top = HUB_TOP.get(h["slug"])
        if top:
            known = {a["slug"] for a in arts}
            for r in top["rows"]:
                assert r[3] in known, ("HUB_TOP : guide introuvable", r[3])
            c = top["cols"]
            rows = "".join(f'<tr><th scope="row">{e(r[0])}</th><td data-l="{e(c[1])}">{e(r[1])}</td><td data-l="{e(c[2])}">{e(r[2])}</td><td><a href="actus/{e(r[3])}.html">Le guide</a></td></tr>' for r in top["rows"])
            if top.get("direct"):
                body += f'<div class="quickans"><p><strong>{e(top["direct"])}</strong></p></div>'
            toc = [("en-bref", top["h2"])] + ([("captures", "Vu dans notre partie")] if top.get("figs") else []) + [("guides", "Nos guides complets " + h["sujet"])]
            body += '<nav class="toc" aria-label="Sommaire"><h2>Sommaire</h2><ol>' + "".join(f'<li><a href="#{i}">{e(t)}</a></li>' for i, t in toc) + '</ol></nav>'
            body += (f'<h2 id="en-bref">{e(top["h2"])}</h2><div class="hubtop"><table><thead><tr>' + "".join(f"<th>{e(c)}</th>" for c in top["cols"])
                     + f'</tr></thead><tbody>{rows}</tbody></table></div><p class="hubnote">{e(top["note"])}</p>')
            if top.get("figs"):
                body += '<h2 id="captures">Vu dans notre partie</h2><div class="feed">' + "".join(
                    f'<figure class="capt">{img_html("assets/captures/" + f, "", "hero", alt)}<figcaption>{e(alt)} · capture de notre partie</figcaption></figure>' for f, alt in top["figs"]) + '</div>'
        if h["slug"] == "gta-6-carte":
            body += carte_html(secrets)
        if h.get("eggs"):
            body += CHASSE_CSS + '<h2 id="chasse">La carte et la liste des secrets</h2>' + CHASSE_SCORE.replace("__N__", str(len(secrets))) + legend_html() + hunt_html(secrets, check=True) + CHASSE_BAS
        vids = hub_videos(h, arts)
        if vids:
            body += (f'{VGRID_CSS}<h2 id="videos">Les tutos en vidéo {e(h["sujet"])}</h2>{vgrid_html(vids)}'
                     '<p style="margin:14px 0 26px"><a href="https://www.youtube.com/@gtastucevice/shorts" target="_blank" rel="noopener">Toutes nos vidéos sur YouTube</a></p>')
        if main_:
            body += f"<h2 id=\"guides\">Nos guides complets {e(h['sujet'])}</h2><div class=\"feed\">" + "".join(post_card(a) for a in main_) + "</div>"
        if side:
            body += f"<h2 id=\"articles\">{'Autres articles utiles ' if main_ else 'Nos articles et guides '}{e(h['sujet'])}</h2><div class=\"feed\">" + "".join(post_card(a) for a in side) + "</div>"
        if not lst:
            body += "<p>Les premiers articles arrivent très vite.</p>"
        ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": h["title"], "description": h["desc"], "url": f"{BASE}/{h['slug']}.html", "inLanguage": "fr-FR", **({"dateModified": hub_dates[h["slug"]]} if hub_dates[h["slug"]] else {}),
              "hasPart": [{"@type": "Article", "headline": a["title"][:110], "url": f"{BASE}/actus/{a['slug']}.html"} for a in lst[:20]]}
        open(os.path.join(ROOT, h["slug"] + ".html"), "w", encoding="utf-8").write(
            simple_page(h["slug"] + ".html", h["title"], h["desc"], h["h1"], "Le sujet", body, ld))
    return hub_dates


# ---------- Codes de triche (piloté par codes.json) ----------
CHEAT_SLUG = "gta-6-codes-triche"
CHEAT_TITLE = "Tous les codes de triche GTA 6 : les 61 combinaisons PS5 et Xbox"
CHEAT_DESC = "Tous les codes de triche de GTA 6 sur PS5 et Xbox Series : les 61 combinaisons de flèches (argent, tank, munitions, météo, filtres), comment les taper et comment débloquer chacun."
CHEAT_ICO = {'argent': '💵', 'ivre': '🍺', 'chaleur': '🌡️', 'recherche': '⭐', 'concentration': '🎯', 'chute': '🦘', 'parachute': '🪂', 'armure': '🛡️', 'reparer': '🔧', 'nitro': '⚡', 'munitions-max': '📦', 'munitions-infinies': '♾️', 'sans-recharge': '🔁', 'explosifs': '💥', 'incendiaire': '🔥', 'bouteilles': '🍾', 'fusil-explosif': '💣', 'lance-roquettes': '🚀', 'force-attaque': '💪', 'ballons': '🎈', 'force-vehicule': '💨', 'ambulance': '🚑', 'hydroglisseur': '🚤', 'banshee': '🏎️', 'bmx': '🚲', 'boomazoom': '🚗', 'carbon-rs': '🏍️', 'dominator': '🏎️', 'emerus': '🏎️', 'flamant': '🦩', 'pompiers': '🚒', 'taxi': '🚕', 'lazer': '✈️', 'bulldozer': '🚜', 'mallard': '🛩️', 'golfette': '⛳', 'tank': '🪖', 'sanchez': '🏍️', 'sea-sparrow': '🚁', 'speeder': '🚤', 'thrax': '🏎️', 'zombie-bobber': '🧟', 'avancer-heure': '⏩', 'figer-heure': '⏸️', 'meteo': '🌦️', 'golden-hour': '🌅', 'powdered-sugar': '❄️', 'pinhole': '📷', 'neon-jungle': '🌴', 'yesteryear': '🎞️', 'cataclysm': '🌋', 'videotape': '📼', 'dark-mirror': '🪞', 'migraine': '🌀', 'dollhouse': '🏠', 'bubblegum': '🍬', 'fast-forward': '⏭️', 'fisheye': '🐟', 'faded-glory': '🖼️', 'pixel-art': '👾', 'hellscape': '😈'}
CHEAT_CAT_ICO = {"joueur": ("🧍", "#FF3D7F"), "combat": ("💥", "#FF9A3D"), "vehicule": ("🚗", "#2EE6D6"), "monde": ("🌦️", "#FFE45C"), "filtre": ("🎨", "#B98CFF")}
CHEAT_CATS = {"joueur": "Joueur", "combat": "Armes et combat", "vehicule": "Véhicules", "monde": "Heure et météo", "filtre": "Filtres d'écran"}
ARROW = {"haut": "↑", "bas": "↓", "gauche": "←", "droite": "→"}
CHEAT_CSS = """.cstat{display:grid;gap:6px;margin:0 0 18px;font-size:15px;color:var(--soft)}.cstat p{margin:0}.cs{display:inline-block;font:800 12px Inter,sans-serif;letter-spacing:.03em;padding:3px 9px;border-radius:99px;margin:6px 6px 6px 0;vertical-align:1px}.cs-r{background:#3A2A10;color:#FFE45C;border:1px solid #FFE45C}.cs-v{background:#0F3A35;color:#2EE6D6;border:1px solid #2EE6D6}

.quickans{background:linear-gradient(135deg,#2A0F4A,#6B1E6E);border:1px solid var(--pink2);border-radius:20px;padding:22px 24px;margin:18px 0}
.quickans p{margin:0 0 10px;font-size:17px}.quickans p:last-child{margin:0}
.steps{counter-reset:s;list-style:none;padding:0;margin:0;display:grid;gap:10px}
.steps li{counter-increment:s;position:relative;padding:14px 16px 14px 58px;background:var(--night2);border:1px solid var(--line);border-radius:14px}
.steps li::before{content:counter(s);position:absolute;left:14px;top:12px;width:32px;height:32px;border-radius:50%;background:var(--pink);color:var(--night);font:400 16px 'Archivo Black',sans-serif;display:flex;align-items:center;justify-content:center}
.pads{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:14px 0}.pads div{background:var(--night2);border:1px solid var(--line);border-radius:14px;padding:12px 14px}
.pads strong{display:block;color:var(--teal);font-size:13px;text-transform:uppercase;letter-spacing:1px}
.ctools{position:sticky;top:72px;z-index:5;background:rgba(23,10,51,.96);padding:12px 0;margin:0 0 6px}
.ctools input{width:100%;min-height:48px;padding:0 16px;border-radius:12px;border:1px solid var(--line);background:var(--night2);color:var(--white);font:500 16px Inter,sans-serif}
.ctools .chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:10px}
.ctools .chip{min-height:40px;padding:0 14px;border-radius:999px;border:1px solid var(--line);background:var(--night2);color:var(--white);font:700 14px Inter,sans-serif;cursor:pointer}
.ctools .chip[aria-pressed="true"]{background:var(--white);color:var(--night);border-color:var(--white)}
.ccount{color:var(--soft);font-size:14px;margin:8px 0 0}
.cgroup h2{scroll-margin-top:170px}
.codes{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:12px}
.code{background:var(--night2);border:1px solid var(--line);border-radius:16px;padding:16px;display:flex;flex-direction:column;gap:8px}
.code.known{border-color:var(--teal)}
.code{border-left:5px solid var(--cc,#FF3D7F)}.code.known{border-left-color:var(--cc,#2EE6D6)}
.chead{display:flex;gap:12px;align-items:center}.cico{flex:0 0 52px;height:52px;border-radius:14px;display:flex;align-items:center;justify-content:center;font-size:30px;background:color-mix(in srgb,var(--cc) 22%,#1A0B3A);border:1px solid color-mix(in srgb,var(--cc) 60%,transparent)}
.chead div{min-width:0}.cgroup h2 .gico{display:inline-flex;width:46px;height:46px;border-radius:12px;align-items:center;justify-content:center;font-size:26px;margin-right:10px;vertical-align:-8px;background:var(--cc)}
.cats{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin:14px 0 22px}.cats a{display:flex;flex-direction:column;gap:6px;padding:14px;border-radius:16px;text-decoration:none;color:#fff;background:color-mix(in srgb,var(--cc) 18%,#1A0B3A);border:1px solid color-mix(in srgb,var(--cc) 55%,transparent);font-weight:800}
.cats a span{font-size:32px;line-height:1}.cats a small{color:var(--soft);font-weight:600}.cats a:hover{transform:translateY(-2px)}
.code h3{margin:0;font-size:18px;line-height:1.25}.code .en{color:var(--mute);font-size:12px}
.code p{margin:0;font-size:14px;color:var(--soft)}.code .unl strong{color:var(--white)}
.seq{display:flex;flex-wrap:wrap;gap:5px;margin:2px 0}
.seq kbd{display:inline-flex;align-items:center;justify-content:center;width:36px;height:36px;border-radius:9px;background:var(--white);color:var(--night);font:700 20px Inter,sans-serif;box-shadow:0 3px 0 #9C8FD0}
.nocode{font-size:13px;font-weight:700;color:var(--orange)}
.copy{align-self:flex-start;min-height:36px;padding:0 12px;border-radius:999px;border:1px solid var(--line);background:transparent;color:var(--teal);font:700 13px Inter,sans-serif;cursor:pointer}
.faq details{background:var(--night2);border:1px solid var(--line);border-radius:14px;padding:14px 16px;margin:0 0 10px}
.faq summary{cursor:pointer;font-weight:700;font-size:16px}.faq details p{margin:10px 0 0;color:#F2ECFF}
.srcs a{margin-right:12px}
@media (max-width:640px){.pads{grid-template-columns:1fr}.ctools{position:static}.seq kbd{width:32px;height:32px;font-size:18px}}
"""
CHEAT_JS = r"""<script>
(()=>{const q=document.getElementById('cq'),chips=[...document.querySelectorAll('.ctools .chip')],cards=[...document.querySelectorAll('.code')],groups=[...document.querySelectorAll('.cgroup')],cnt=document.getElementById('ccount');
let cat='all';const norm=s=>s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'');
function run(){const w=norm(q.value).split(/\s+/).filter(Boolean);let n=0;
cards.forEach(c=>{const ok=(cat==='all'||(cat==='known'?c.classList.contains('known'):c.dataset.cat===cat))&&w.every(x=>c.dataset.t.includes(x));c.hidden=!ok;if(ok)n++});
groups.forEach(g=>g.hidden=!g.querySelector('.code:not([hidden])'));cnt.textContent=n+(n>1?' codes affichés':' code affiché')}
chips.forEach(b=>b.addEventListener('click',()=>{cat=b.dataset.c;chips.forEach(x=>x.setAttribute('aria-pressed',x===b));run()}));
q.addEventListener('input',run);
document.querySelectorAll('.copy').forEach(b=>b.addEventListener('click',()=>{const t=b.dataset.seq;(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(()=>{b.textContent='Copié !';setTimeout(()=>b.textContent='Copier le code',1500)}).catch(()=>{})}));
try{const h=new URLSearchParams(location.search).get('q');if(h){q.value=h}}catch(e){}run()})();
</script>"""

CHEAT_FAQ = [
    ("Y a-t-il des codes de triche dans GTA 6 ?", "Oui. GTA 6 compte 61 codes de triche en mode histoire, sur PS5 et Xbox Series X|S. Mais ils ne sont pas tous disponibles tout de suite : il faut finir l'histoire principale, puis relever des défis pour débloquer chaque code."),
    ("Comment activer un code de triche dans GTA 6 ?", "Appuie sur la flèche du haut pour sortir le téléphone. Maintiens L1 + R1 sur PS5 (LB + RB sur Xbox), puis tape la suite de flèches de la croix directionnelle. Les codes sont les mêmes sur PS5 et Xbox."),
    ("Est-ce qu'il y a des numéros de téléphone à composer comme dans GTA 5 ?", "Non. D'après Red Bull et Beebom, les numéros de triche façon GTA 5 ne marchent pas dans GTA 6 : tout passe par les combinaisons de flèches."),
    ("Est-ce que les codes désactivent les trophées et la sauvegarde ?", "Oui, pour la session en cours : dès le premier code tapé, tu ne peux plus sauvegarder ni débloquer de trophées ou de succès, même si tu désactives le code. Fais une sauvegarde manuelle avant. Pour revenir à la normale, quitte le jeu, relance-le et charge cette sauvegarde : ce que tu as fait pendant la triche est perdu."),
    ("Y a-t-il un code d'argent infini dans GTA 6 ?", "Il existe un code qui donne 250 000 $, à taper après la fin de l'histoire, autant de fois que tu veux : haut, droite, bas, gauche, haut, gauche, bas, droite. Mais cet argent n'est pas conservé dans ta sauvegarde. Méfie-toi des vidéos qui promettent de l'argent infini avec un glitch : ça ne marche pas ou ça peut abîmer ta partie."),
    ("Pourquoi mon code de triche ne marche pas ?", "Regarde d'abord dans Progression, page Triches, si le code est débloqué : sans son défi, il ne fait rien. Vérifie ensuite que tu as sorti le téléphone, que tu gardes L1 + R1 (ou LB + RB) appuyés du début à la fin, et que tu utilises la croix directionnelle et pas le joystick."),
    ("Comment désactiver un code de triche ?", "Retape la même combinaison pour les codes qui restent actifs, comme la force d'attaque ou les filtres. Les trophées et la sauvegarde restent bloqués jusqu'à ce que tu relances le jeu et charges une sauvegarde faite avant la triche."),
    ("Les codes de triche marchent-ils sur PC ou dans GTA Online ?", "GTA 6 n'est sorti que sur PS5 et Xbox Series X|S, et il n'a pas encore de mode en ligne. Les codes sont réservés au mode histoire."),
]


def cheat_page():
    data = json.load(open(os.path.join(ROOT, "codes.json"), encoding="utf-8"))
    codes = data["codes"]
    ids = [c["id"] for c in codes]
    assert len(ids) == len(set(ids)), "id de code en double"
    for c in codes:
        assert c["cat"] in CHEAT_CATS, c["id"]
        assert c["code"] is None or all(x in ARROW for x in c["code"]), c["id"]
    known = [c for c in codes if c["code"]]
    verified = [c for c in known if c.get("teste")]
    known_by_cat = ", ".join(f'{c["name"]}' for c in known[:3])
    body = ['<div class="cheat-alert" role="note"><p class="ca-t">⚠️ Avant de chercher un code : les 3 choses à savoir</p><ol>'
            '<li><strong>Il faut finir les 91 missions de l\'histoire.</strong> Avant le générique de fin, aucun code ne marche : le menu « Triches » n\'apparaît même pas dans Progression (<a href="https://pcgamer.com/games/grand-theft-auto/gta-6-cheats-list" target="_blank" rel="noopener">PC Gamer</a> et <a href="https://www.tweaktown.com/news/114769/gta-6-has-61-cheats-but-youll-have-to-beat-the-story-before-using-any-of-them/index.html" target="_blank" rel="noopener">TweakTown</a> le confirment : les 61 codes se débloquent après l\'histoire).</li>'
            '<li><strong>Chaque code se gagne ensuite avec un défi</strong> (stand de tir, survies, cascades…) : finir l\'histoire ne débloque pas tout d\'un coup.</li>'
            '<li><strong>Méfie-toi des « numéros de téléphone de triche »</strong> qui circulent : ce sont les codes de GTA 5 recyclés, ils ne font rien dans GTA 6. Et un seul code tapé bloque la sauvegarde et les trophées jusqu\'à ce que tu relances le jeu.</li>'
            '</ol></div>',
            f'<p class="updated">Mis à jour le {fr_date(data["updated"] + "T12:00:00")}</p>',
            '<nav class="toc" aria-label="Sommaire"><h2>Sommaire</h2><ol>'
            '<li><a href="#reponse">Les codes de triche en 5 réponses</a></li><li><a href="#activer">Comment taper un code</a></li><li><a href="#liste">La liste des 61 codes</a></li>'
            '<li><a href="#guides">Les guides pour aller plus loin</a></li><li><a href="#faq">Questions fréquentes</a></li></ol></nav>',
            '<h2 id="reponse">Les codes de triche de GTA 6 en 5 réponses</h2>'
            '<div class="hubtop"><table><thead><tr><th>Ta question</th><th>La réponse</th></tr></thead><tbody>'
            '<tr><td>Quand peut-on tricher ?</td><td>Après les 91 missions de l\'histoire ; chaque code se gagne ensuite avec un défi.</td></tr>'
            '<tr><td>Comment taper un code ?</td><td>Téléphone (flèche haut), puis L1 + R1 (PS5) ou LB + RB (Xbox) et la suite de flèches.</td></tr>'
            '<tr><td>Que perd-on en trichant ?</td><td>Sauvegarde et trophées sont bloqués pour toute la session, même code désactivé : sauvegarde avant.</td></tr>'
            '<tr><td>Y a-t-il un code d\'argent ?</td><td>Oui, 250 000 $, autant de fois que tu veux, mais cet argent ne reste pas dans ta sauvegarde.</td></tr>'
            '<tr><td>Les numéros de téléphone de GTA 5 ?</td><td>Non, ils ne font rien : tout passe par les flèches.</td></tr>'
            '</tbody></table></div>',
            f'<p class="lead">Les codes de triche sont bien dans GTA 6 : <strong>{len(codes)} cheats</strong> en mode histoire, sur PS5 et Xbox Series. '
            f'Voici <strong>les {len(known)} combinaisons</strong>, ce que fait chaque code et le défi qui le débloque.</p>'
            f'<div class="cstat"><p><span class="cs cs-r">{len(known) - len(verified)} rapportés</span> combinaisons identiques sur plusieurs sites spécialisés, pas encore refaites par nous.</p>'
            f'<p><span class="cs cs-v">{len(verified)} vérifiés</span> codes testés par la rédaction en jeu sur PS5.</p></div>',
            '<div class="quickans"><p><strong>En bref :</strong> finis l\'histoire principale, sors le téléphone (flèche haut), maintiens <strong>L1 + R1</strong> (PS5) ou <strong>LB + RB</strong> (Xbox) et tape la suite de flèches.</p>'
            '<p>Chaque code se débloque avec un défi (stand de tir, cascades, courses…). Dès le premier code tapé : plus de sauvegarde ni de trophées jusqu\'au redémarrage du jeu.</p></div>',
            '<h2 id="activer">Comment taper un code de triche</h2><ol class="steps">'
            '<li><strong>Finis l\'histoire principale.</strong> Avant ça, les codes ne marchent pas. Ensuite, une page « Triches » apparaît dans le menu Progression : elle te dit quels codes tu as débloqués.</li>'
            '<li><strong>Fais une sauvegarde manuelle.</strong> Les codes bloquent la sauvegarde et les trophées pour la session : pour retrouver ta partie, il faudra relancer le jeu et charger cette sauvegarde.</li>'
            '<li><strong>Sors le téléphone</strong> avec la flèche du haut de la croix directionnelle.</li>'
            '<li><strong>Maintiens les deux gâchettes hautes</strong> et tape la suite de flèches du code.</li></ol>'
            '<div class="pads"><div><strong>PS5</strong>Flèche haut, puis maintiens L1 + R1 et tape les flèches</div><div><strong>Xbox Series X|S</strong>Flèche haut, puis maintiens LB + RB et tape les flèches</div></div>'
            '<p>Pour arrêter un code qui reste actif (force d\'attaque, filtre…), tape-le une deuxième fois. Pas de numéro de téléphone à composer comme dans GTA 5 : tout se fait avec les flèches.</p>',
            '<div class="cats" aria-label="Aller à une catégorie">' + "".join(f'<a href="#cat-{k}" style="--cc:{CHEAT_CAT_ICO[k][1]}"><span aria-hidden="true">{CHEAT_CAT_ICO[k][0]}</span>{e(v)}<small>{sum(c["cat"] == k for c in codes)} codes</small></a>' for k, v in CHEAT_CATS.items()) + '</div>',
            '<h2 id="liste">La liste des 61 codes</h2>'
            '<p>Chaque combinaison a été comparée entre plusieurs sites spécialisés, et elles concordent. Quand nous l\'avons tapée nous-mêmes en jeu, la fiche le dit. Astuce : les codes de véhicules commencent tous par gauche, haut, droite, bas, gauche : seules les 3 dernières flèches changent. Même principe pour les filtres et pour la météo.</p>'
            '<p>Un 62e code, le <strong>super saut</strong>, circule aussi, mais un seul site le donne et les autres listes s\'arrêtent à 61 : on ne l\'ajoute pas tant qu\'il n\'est pas confirmé.</p>'
            '<div class="ctools"><label class="sr" for="cq">Chercher un code</label><input id="cq" type="search" placeholder="Cherche : argent, tank, munitions, parachute…" autocomplete="off">'
            '<div class="chips" role="group" aria-label="Filtrer les codes">'
            '<button class="chip" type="button" data-c="all" aria-pressed="true">Tout</button>'
            + "".join(f'<button class="chip" type="button" data-c="{k}" aria-pressed="false">{e(v)}</button>' for k, v in CHEAT_CATS.items())
            + '</div><p class="ccount" id="ccount" role="status" aria-live="polite"></p></div>']
    for k, label in CHEAT_CATS.items():
        grp = [c for c in codes if c["cat"] == k]
        body.append(f'<section class="cgroup" style="--cc:{CHEAT_CAT_ICO[k][1]}"><h2 id="cat-{k}"><span class="gico" aria-hidden="true">{CHEAT_CAT_ICO[k][0]}</span>{e(label)} ({len(grp)})</h2><div class="codes">')
        for c in grp:
            words = " ".join(c["code"] or [])
            t = (c["name"] + " " + c["en"] + " " + c["effect"] + " " + c["unlock"] + " " + label).lower()
            import unicodedata
            t = "".join(ch for ch in unicodedata.normalize("NFD", t) if unicodedata.category(ch) != "Mn")
            if c["code"]:
                seq = ('<div class="seq" role="img" aria-label="' + e(", ".join(c["code"])) + '">'
                       + "".join(f"<kbd>{ARROW[x]}</kbd>" for x in c["code"]) + "</div>"
                       + f'<button class="copy" type="button" data-seq="{e(" ".join(ARROW[x] for x in c["code"]))}">Copier le code</button>')
            else:
                seq = '<span class="nocode">Combinaison pas encore trouvée</span>'
            body.append(f'<article class="code{" known" if c["code"] else ""}" id="code-{e(c["id"])}" data-cat="{k}" data-t="{e(t)}">'
                        f'<div class="chead"><span class="cico" aria-hidden="true">{CHEAT_ICO.get(c["id"], CHEAT_CAT_ICO[k][0])}</span><div><h3>{e(c["name"])}</h3><span class="en">En anglais : {e(c["en"])}</span></div></div>'
                        + (f'<span class="cs cs-v">Vérifié par nous le {fr_date(c["teste"])}</span>' if c.get("teste") else ('<span class="cs cs-r">Recoupé sur plusieurs sites</span>' if c["code"] else ""))
                        + f'{seq}'
                        f'<p>{e(c["effect"])}</p><p class="unl"><strong>Déblocage :</strong> {e(c["unlock"])}</p></article>')
        body.append("</div></section>")
    body.append('<h2 id="guides">Les guides pour aller plus loin</h2>'
                '<figure class="capt"><img src="assets/captures/telephone-contacts-jason-gta-6.jpg" alt="Le téléphone de Jason en jeu, avec la liste des contacts" loading="lazy" width="1280" height="720">'
                '<figcaption>Capture de notre partie : le téléphone de Jason, d\'où l\'on tape les codes une fois l\'histoire terminée. Nous n\'avons pas encore refait les combinaisons nous-mêmes.</figcaption></figure>'
                '<ul><li><a href="gta-6-argent.html">Gagner de l\'argent dans GTA 6</a> : les vraies méthodes, sans code ni glitch.</li>'
                '<li><a href="gta-6-codes-coffres.html">Codes des coffres, portes et garages</a> : à ne pas confondre avec les codes de triche.</li>'
                '<li><a href="actus/guide-trophees-succes-gta-6.html">Trophées et succès</a> : ce que la triche bloque.</li>'
                '<li><a href="gta-6-debuter.html">Bien débuter dans GTA 6</a> et <a href="gta-6-police.html">la police</a>.</li></ul>')
    body.append('<h2 id="faq">Questions fréquentes</h2><div class="faq">'
                + "".join(f"<details><summary>{e(q)}</summary><p>{e(a)}</p></details>" for q, a in CHEAT_FAQ) + "</div>")
    body.append('<div class="box"><p><strong>Codes de triche, oui. Glitchs et mods, non.</strong> Les codes de cette page sont prévus par Rockstar dans le mode histoire. '
                'On ne publie pas de glitch d\'argent, de duplication ni de mod : ça peut casser ta sauvegarde ou te faire bannir.</p></div>')
    body.append(f'<p class="srcs">Mise à jour : {fr_date(data["updated"] + "T12:00:00")}. Sources : '
                + "".join(f'<a href="{e(s["u"])}" target="_blank" rel="noopener">{e(s["t"])}</a>' for s in data["sources"]) + "</p>")
    ld = [{"@context": "https://schema.org", "@type": "Article", "headline": CHEAT_TITLE[:110], "description": CHEAT_DESC, "inLanguage": "fr-FR",
           "dateModified": data["updated"], "url": f"{BASE}/{CHEAT_SLUG}.html", "image": SHARE_IMG,
           "author": {"@type": "Organization", "name": "GTASTUCE VICE"}, "publisher": {"@type": "Organization", "name": "GTASTUCE VICE", "logo": {"@type": "ImageObject", "url": f"{BASE}/favicon-512.png"}}},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in CHEAT_FAQ]}]
    html_ = simple_page(CHEAT_SLUG + ".html", CHEAT_TITLE, CHEAT_DESC, "Codes de triche GTA 6", "Le guide", "\n".join(body), None)
    html_ = html_.replace("</head>", f'<style>{CHEAT_CSS}</style>\n<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n</head>', 1)
    html_ = html_.replace("</body>", CHEAT_JS + "\n</body>", 1)
    open(os.path.join(ROOT, CHEAT_SLUG + ".html"), "w", encoding="utf-8").write(html_)
    return data["updated"]


# ---------- Tous les codes à taper (coffres, portes, garages) : codes-lieux.json ----------
LIEUX_SLUG = "gta-6-codes-coffres"
LIEUX_TITLE = "Codes GTA 6 : coffres, portes et garages sur la carte"
LIEUX_CATS = {  # nom long, nom court (filtre), couleur, icône
    "gang": ("Repaires de gangs", "Gangs", "#FF7FA8", "🔒"),
    "garage": ("Garages avec une voiture", "Garages", "#2EE6D6", "🚗"),
    "coffre": ("Coffres cachés", "Coffres cachés", "#FFE45C", "💰"),
    "porte": ("Portes, bunkers et ordinateurs", "Portes et bunkers", "#B9A7FF", "🚪"),
    "mission": ("Codes de missions", "Missions", "#FF9A3D", "🎯"),
    "change": ("Codes qui changent : où lire le bon", "Codes qui changent", "#FFFFFF", "🎲"),
}
LIEUX_VUES = [("Toute la carte", 0, 0, 0), ("Vice City", 945, 965, 400), ("Port Gellhorn", 395, 640, 270), ("Ambrosia et Belville", 830, 640, 340),
              ("Key Lento", 755, 1590, 270), ("Hamlet et Grassrivers", 700, 1370, 420), ("Capri", 330, 1040, 330)]  # nom, centre x, centre y, largeur (repère 1354x1891)
LIEUX_CSS = """
.cl-tools{background:var(--night);padding:4px 0 10px}
.cl-tools input[type=search]{width:100%;min-height:52px;padding:0 16px;border-radius:12px;border:2px solid var(--line);background:var(--night2);color:var(--white);font:500 17px Inter,sans-serif}
.cl-row{display:flex;max-width:100%;gap:8px;margin-top:10px;overflow-x:auto;scrollbar-width:none;padding:3px}.cl-row::-webkit-scrollbar{display:none}
.cl-row button{flex:none;min-height:44px;padding:0 14px;border-radius:999px;border:1px solid var(--line);background:var(--night2);color:var(--white);font:700 14px Inter,sans-serif;cursor:pointer}
.cl-row button i{display:inline-block;width:11px;height:11px;border-radius:50%;background:var(--cc);margin-right:7px}
.cl-row button[aria-pressed=true]{background:var(--white);color:var(--night);border-color:var(--white)}
.cl-etat{display:flex;flex-wrap:wrap;gap:6px 18px;justify-content:space-between;align-items:center;margin-top:8px;color:var(--soft);font-size:14px}.cl-etat p{margin:0}
.cl-etat label{display:inline-flex;align-items:center;gap:8px;min-height:44px;cursor:pointer}.cl-etat input{width:20px;height:20px;accent-color:#2EE6D6}
.cl .map{position:relative;padding:0;overflow:hidden}.cl .map svg{display:block;width:100%;max-width:none;border-radius:0;background:#08AECB}.cl .map:not(.map-full) svg{height:min(74vh,720px);min-height:420px}
@media (max-width:899px){.cl .map:not(.map-full) svg{height:min(56vh,520px);min-height:360px}}.cl-note{margin:0 0 20px;color:var(--soft);font-size:14px}
.cl .bul{cursor:zoom-in}.cl .bul circle{fill:#170A33;stroke:#FFE45C;stroke-width:4}.cl .bul text{font:800 20px Inter,sans-serif;fill:#fff;text-anchor:middle;pointer-events:none}.cl .spot.grp,.cl [hidden]{display:none}
.cl .et{pointer-events:auto}.cl .et rect{fill:#170A33;stroke:#fff;stroke-width:1.5}.cl .et .c{font:800 18px Inter,sans-serif;fill:#FFE45C}.cl .et .n{font:700 15px Inter,sans-serif;fill:#fff}.cl .spot.on .et rect{stroke:#FFE45C;stroke-width:3}
.cl .rep{pointer-events:none}.cl .rep rect{fill:#fff;stroke:#170A33;stroke-width:2.5}.cl .rep text{font:700 16px Inter,sans-serif;fill:#170A33;paint-order:stroke;stroke:#fff;stroke-width:5px;stroke-linejoin:round}
.cl .appr .dot{stroke-dasharray:6 4;stroke:#fff}
.cl-bar{position:absolute;top:max(10px,env(safe-area-inset-top));left:10px;right:66px;z-index:2}.cl-bar .cl-row{margin:0 0 6px}.cl-bar .cl-row button{box-shadow:0 2px 8px rgba(23,10,51,.5)}
.mini{display:block;position:relative;width:100%;aspect-ratio:2/1;border:0;padding:0;border-radius:12px;overflow:hidden;background:#8FAFB6;cursor:zoom-in}.mini svg{display:block;width:100%;height:100%}.mini span{position:absolute;right:8px;bottom:8px;padding:4px 10px;border-radius:999px;background:#170A33;color:#fff;font:700 13px Inter,sans-serif}.spot-info .mini{display:none}
.lieu .pas{margin:0;padding:0;list-style:none;counter-reset:p;display:grid;gap:7px;font-size:15px;line-height:1.45}.lieu .pas li{counter-increment:p;display:grid;grid-template-columns:24px 1fr;gap:9px;color:#F2ECFF}.lieu .pas li::before{content:counter(p);width:24px;height:24px;border-radius:50%;background:var(--line);color:#fff;font:800 13px/24px Inter,sans-serif;text-align:center}
.pres{border-top:1px solid var(--line);margin-top:14px;padding-top:12px}.pres p{margin:0 0 8px;font-weight:700;color:var(--soft);font-size:14px}.pres button{display:flex;justify-content:space-between;gap:10px;width:100%;min-height:44px;align-items:center;padding:6px 12px;margin:0 0 6px;border-radius:10px;border:1px solid var(--line);background:var(--night);color:var(--white);font:600 14px Inter,sans-serif;text-align:left;cursor:pointer}.pres b{color:var(--yel)}
@media (min-width:900px){html.map-open .cl .spot-info{top:auto;right:auto;width:380px;left:14px;bottom:14px;max-height:calc(100vh - 150px)}}
.cl .map figcaption{padding:0 12px 12px}.cl .spot.fait .dot{fill:#5A4A85}.cl .spot[hidden]{display:none}.cl .spot .dot{stroke:#170A33;stroke-width:3}.cl .spot.on .dot{stroke:#fff;stroke-width:6}
.cl-vues{margin:0 0 10px}.cl .spot-info{scroll-margin:100px 0 90px}
.cl-liste{list-style:none;margin:0;padding:0;display:grid;gap:12px}
.cl-g h2{display:flex;align-items:center;gap:10px;font-size:24px;scroll-margin-top:90px}.cl-g h2 i{flex:none;width:16px;height:16px;border-radius:50%;background:var(--cc)}
.cl-g>p{color:var(--soft);margin:-6px 0 14px;max-width:760px}
.lieu{background:var(--night2);border:1px solid var(--line);border-radius:16px;padding:16px;scroll-margin-top:90px;display:flex;flex-direction:column;gap:10px}
.lieu h3{margin:0;font-size:18px;line-height:1.25}.lieu .z{margin:2px 0 0;color:var(--mute);font-size:14px}
.lieu .cd{display:flex;flex-wrap:wrap;gap:12px 20px}.lieu .cd p{margin:0}.lieu .cd small{display:block;font-size:13px;font-weight:700;color:var(--soft);margin-bottom:4px}
.lieu .nb{display:inline-flex;gap:4px}.lieu .nb b{min-width:32px;height:44px;padding:0 6px;border-radius:8px;background:var(--yel);color:var(--night);font:400 27px/44px 'Archivo Black',sans-serif;text-align:center}
.lieu .nb.long b{min-width:0;font-size:18px;padding:0 12px}.lieu .varie{font-weight:800;color:var(--yel);margin:0}
.lieu dl{display:grid;grid-template-columns:auto 1fr;gap:5px 12px;margin:0;font-size:15px;line-height:1.45}.lieu dt{color:var(--mute);font-weight:700}.lieu,.lieu dd{min-width:0;overflow-wrap:anywhere}.lieu dd{margin:0;color:#F2ECFF}
.lieu .nt{margin:0;font-size:15px;color:#FFE9A6}.lieu .vu{margin:0;font-size:15px;font-weight:700;color:var(--teal)}
.lieu .caps{display:grid;grid-template-columns:1fr 1fr;gap:10px}.lieu .caps figure{margin:0}.lieu .caps img{width:100%;height:auto;display:block;border-radius:10px}.lieu .caps figcaption{margin-top:5px;font-size:13px;line-height:1.35;color:var(--mute)}
.lieu .ac{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:auto}.lieu .ac>*{min-height:44px;display:inline-flex;align-items:center;padding:0 14px;border-radius:999px;border:1px solid var(--line);background:transparent;color:var(--teal);font:700 14px Inter,sans-serif;text-decoration:none;cursor:pointer}
.lieu .ac .fini[aria-pressed=true]{background:#2EE6D6;color:#170A33;border-color:#2EE6D6}.lieu.fait{opacity:.62}.spot-info .lieu{background:none;border:0;padding:0;opacity:1}
.lieu[hidden],.cl-g[hidden]{display:none}.cl-vide{padding:18px;border:1px dashed var(--line);border-radius:14px;color:var(--soft)}
@media (min-width:760px){.cl-liste{grid-template-columns:1fr 1fr}}@media (min-width:1040px){.cl-liste{grid-template-columns:repeat(3,1fr)}.cl .carte-grid{grid-template-columns:minmax(0,1fr) 360px}.cl-row{flex-wrap:wrap}}
"""
LIEUX_JS = r"""<script>
addEventListener('DOMContentLoaded',function(){
var R=document.querySelector('.cl'),q=document.getElementById('clq'),fig=R.querySelector('[data-map]'),box=document.getElementById('spot-info'),cache=document.getElementById('clh'),cnt=document.getElementById('cln'),cat='all',faits={};
var all=function(s){return [].slice.call(R.querySelectorAll(s))},cards=all('.cl-liste .lieu'),spots=all('a.spot'),norm=function(s){return s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[’']/g,' ')};
try{faits=JSON.parse(localStorage.getItem('gtv_codes')||'{}')||{}}catch(e){}
function marque(){cards.concat(all('.spot-info .lieu')).forEach(function(c){var f=!!faits[c.dataset.id],b=c.querySelector('.fini');c.classList.toggle('fait',f);b.setAttribute('aria-pressed',f);b.textContent=f?'✓ Fait':'Marquer fait'});spots.forEach(function(s){s.classList.toggle('fait',!!faits[s.dataset.id])})}
function filtre(){var w=norm(q.value).split(/\s+/).filter(Boolean),ok={},n=0,f=0;
cards.forEach(function(c){var o=(cat==='all'||c.dataset.cat===cat)&&w.every(function(x){return c.dataset.t.indexOf(x)>=0})&&!(cache.checked&&faits[c.dataset.id]);c.hidden=!o;if(o){ok[c.dataset.id]=1;n++}if(faits[c.dataset.id])f++});
spots.forEach(function(s){s.toggleAttribute('hidden',!ok[s.dataset.id])});all('.cl-g').forEach(function(g){g.hidden=!g.querySelector('.lieu:not([hidden])')});
cnt.textContent=n+(n>1?' lieux affichés':' lieu affiché')+(f?', '+f+(f>1?' faits':' fait'):'');R.querySelector('.cl-vide').hidden=n>0;if(PPU)pose({detail:{ppu:PPU}})}
var MB={},svgns='http://www.w3.org/2000/svg',msvg=fig.querySelector('svg'),PPU=0;
function el(n,a,p){var x=document.createElementNS(svgns,n);for(var k in a)x.setAttribute(k,a[k]);if(p)p.appendChild(x);return x}
var gb=el('g',{'class':'buls'}),gr=msvg.querySelector('.reps'),reps=[].slice.call(gr.children);msvg.appendChild(gb);
var mes=document.createElement('canvas').getContext('2d');function larg(t,f){mes.font=f;return mes.measureText(t).width}
var P=spots.map(function(s){var g=s.querySelector('.pg'),e=el('g',{'class':'et'},g),w=Math.max(larg(s.dataset.c,'800 18px Inter'),larg(s.dataset.n,'700 15px Inter'))+20;
el('rect',{y:-23,height:46,width:w,rx:9},e);var c=el('text',{'class':'c',x:10,y:-3},e);c.textContent=s.dataset.c;var n=el('text',{'class':'n',x:10,y:15},e);n.textContent=s.dataset.n;return{s:s,x:+s.dataset.x,y:+s.dataset.y,e:e,w:w}});
var RP=reps.map(function(g){return{g:g,x:+g.dataset.x,y:+g.dataset.y,w:larg(g.textContent,'700 16px Inter')+16}});
function choc(a,l){return l.some(function(b){return a[0]<b[2]&&a[2]>b[0]&&a[1]<b[3]&&a[3]>b[1]})}
// Au dézoom, les repères qui se touchent deviennent un rond avec leur nombre. En zoomant, chaque repère affiche son code et son nom là où il y a la place, puis les magasins voisins.
function pose(ev){var p=PPU=ev.detail.ppu,u=17/((fig.classList.contains('map-full')?13:11)*1),k=1/(u*p),V=P.filter(function(o){return !o.s.hasAttribute('hidden')}),G=[],D=30/p;
V.forEach(function(o){var g=G.filter(function(g){return Math.hypot(g.x-o.x,g.y-o.y)<D})[0];if(g){g.l.push(o);g.x=g.l.reduce(function(a,b){return a+b.x},0)/g.l.length;g.y=g.l.reduce(function(a,b){return a+b.y},0)/g.l.length}else G.push({x:o.x,y:o.y,l:[o]})});
var sig=G.map(function(g){return g.l.length>1?g.x.toFixed(1)+','+g.y.toFixed(1)+','+g.l.length:''}).join('|');
if(sig!==MB.s){MB.s=sig;gb.textContent='';G.forEach(function(g){var m=g.l.length>1;g.l.forEach(function(o){o.s.classList.toggle('grp',m)});if(!m)return;
var a=el('g',{'class':'bul',role:'button',tabindex:0,transform:'translate('+g.x+' '+g.y+')','aria-label':g.l.length+' codes, zoomer'},gb),i=el('g',{'class':'bi'},a);el('circle',{r:23},i);el('text',{y:7},i).textContent=g.l.length;
var go=function(){var xs=g.l.map(function(o){return o.x}),ys=g.l.map(function(o){return o.y}),x0=Math.min.apply(0,xs),x1=Math.max.apply(0,xs),y0=Math.min.apply(0,ys),y1=Math.max.apply(0,ys),r=msvg.getBoundingClientRect();fig.gtvVue((x0+x1)/2,(y0+y1)/2,Math.min(r.width/p/1.8,Math.max(x1-x0,(y1-y0)*r.width/r.height)*1.5+20))};
a.addEventListener('click',go);a.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();go()}})})}
[].forEach.call(gb.querySelectorAll('.bi'),function(i){i.setAttribute('transform','scale('+k+')')});
var occ=[],seuls=G.filter(function(g){return g.l.length<2}).map(function(g){return g.l[0]});G.forEach(function(g){var m=g.l.length>1?23:19;occ.push([g.x-m*k,g.y-m*k,g.x+m*k,g.y+m*k])});
seuls.sort(function(a,b){return b.s.classList.contains('on')-a.s.classList.contains('on')});
P.forEach(function(o){o.e.style.display='none'});
if(p>1.1)seuls.forEach(function(o){var d=[22,-22-o.w].filter(function(d){return !choc([o.x+d*k,o.y-24*k,o.x+(d+o.w)*k,o.y+24*k],occ)});if(!d.length)return;occ.push([o.x+d[0]*k,o.y-24*k,o.x+(d[0]+o.w)*k,o.y+24*k]);o.e.style.display='';o.e.setAttribute('transform','translate('+d[0]+' 0)')});
RP.forEach(function(o){var b=[o.x-8*k,o.y-10*k,o.x+(o.w+4)*k,o.y+10*k],v=p>4&&!choc(b,occ);o.g.toggleAttribute('hidden',!v);if(v){occ.push(b);o.g.firstChild.setAttribute('transform','scale('+k+')')}})}
fig.addEventListener('gtvmap',pose);
function mini(b){var x=+b.dataset.x,y=+b.dataset.y,w=64,h=32,x0=Math.min(1354-w,Math.max(0,x-w/2)),y0=Math.min(1891-h,Math.max(0,y-h/2)),s=el('svg',{viewBox:[x0,y0,w,h].join(' '),'aria-hidden':'true'});
for(var j=Math.floor(y0/64);j<=Math.floor((y0+h)/64);j++)for(var i=Math.floor(x0/64);i<=Math.floor((x0+w)/64);i++)el('image',{x:i*64,y:j*64,width:Math.min(64,1354-i*64)+.1,height:Math.min(64,1891-j*64)+.1,preserveAspectRatio:'none',href:fig.dataset.deep+i+'-'+j+'.webp'},s);
el('circle',{cx:x,cy:y,r:2.4,fill:b.dataset.f,stroke:'#170A33','stroke-width':.8},s);el('circle',{cx:x,cy:y,r:4.4,fill:'none',stroke:'#fff','stroke-width':.7},s);b.insertBefore(s,b.firstChild)}
var minis=all('.mini');if('IntersectionObserver' in window){var io=new IntersectionObserver(function(l){l.forEach(function(e){if(e.isIntersecting){io.unobserve(e.target);mini(e.target)}})},{rootMargin:'300px'});minis.forEach(function(m){io.observe(m)})}else minis.forEach(mini);
var bar=document.createElement('div');bar.className='cl-bar';var rows=all('.cl-row'),pl=rows.map(function(r){var c=document.createComment('');r.before(c);return c}),plein=false;
new MutationObserver(function(){var f=fig.classList.contains('map-full');if(f===plein)return;plein=f;if(f){fig.appendChild(bar);rows.forEach(function(r){bar.appendChild(r)});var c=box.querySelector('.lieu');if(c)setTimeout(function(){va(c.dataset.id)},60)}else{rows.forEach(function(r,i){pl[i].after(r)});bar.remove()}}).observe(fig,{attributes:true,attributeFilter:['class']});
function va(id){var s=spots.filter(function(x){return x.dataset.id===id})[0];if(s.hasAttribute('hidden')){q.value='';cache.checked=false;all('[data-c=all]')[0].click()}var r=msvg.getBoundingClientRect(),f=fig.classList.contains('map-full'),L=innerWidth>=900;fig.gtvVue(+s.dataset.x-(f&&L?200/7:0),+s.dataset.y+(f&&!L?r.height*.14/7:0),r.width/7);montre(id)}
function montre(id){var c=document.getElementById(id),k=c.cloneNode(true);k.removeAttribute('id');k.hidden=false;[].forEach.call(k.querySelectorAll('.voir'),function(v){v.remove()});box.innerHTML='';box.appendChild(k);
var o=P.filter(function(a){return a.s.dataset.id===id})[0],l=P.filter(function(a){return a!==o}).map(function(a){return[Math.hypot(a.x-o.x,a.y-o.y),a]}).sort(function(a,b){return a[0]-b[0]}).slice(0,3).filter(function(a){return a[0]<130});
if(l.length){var z=document.createElement('div');z.className='pres';z.innerHTML='<p>Autres codes tout près</p>';l.forEach(function(a){var b=document.createElement('button'),c=document.createElement('b');b.type='button';b.dataset.va=a[1].s.dataset.id;b.textContent=a[1].s.getAttribute('aria-label');c.textContent=a[1].s.dataset.c;b.appendChild(c);z.appendChild(b)});box.appendChild(z)}
spots.forEach(function(s){s.classList.toggle('on',s.dataset.id===id);if(s.dataset.id===id)s.parentNode.appendChild(s)});marque();if(!document.documentElement.classList.contains('map-open')&&innerWidth<900)fig.scrollIntoView({block:'start',behavior:'smooth'})}
spots.forEach(function(s){s.addEventListener('click',function(ev){ev.preventDefault();
var r=s.getBoundingClientRect(),pr=spots.filter(function(o){if(o.hasAttribute('hidden'))return false;var b=o.getBoundingClientRect();return Math.hypot(b.left+b.width/2-r.left-r.width/2,b.top+b.height/2-r.top-r.height/2)<18});
if(pr.length<2)return montre(s.dataset.id);
box.innerHTML='<p class="si-cat">'+pr.length+' codes à cet endroit</p><h3>Lequel tu cherches ?</h3><div class="si-pick"></div>';pr.forEach(function(o){var b=document.createElement('button');b.type='button';b.textContent=o.getAttribute('aria-label');b.addEventListener('click',function(){montre(o.dataset.id)});box.lastChild.appendChild(b)});
if(!document.documentElement.classList.contains('map-open')&&innerWidth<900)fig.scrollIntoView({block:'start',behavior:'smooth'})})});
R.addEventListener('click',function(ev){var b=ev.target.closest('button,.voir');if(!b)return;
if(b.classList.contains('fini')){var id=b.closest('.lieu').dataset.id;if(faits[id])delete faits[id];else faits[id]=1;try{localStorage.setItem('gtv_codes',JSON.stringify(faits))}catch(e){}marque();filtre()}
else if(b.dataset.c){cat=b.dataset.c;all('[data-c]').forEach(function(x){x.setAttribute('aria-pressed',x===b)});filtre()}
else if(b.dataset.va)va(b.dataset.va);
else if(b.dataset.vue){var v=b.dataset.vue.split(',').map(Number),t=msvg.getBoundingClientRect();v[2]?fig.gtvVue(v[0],v[1],Math.max(v[2],v[2]*1.25*t.width/t.height)):fig.gtvReset()}
else if(b.classList.contains('voir')){va(b.dataset.id);fig.scrollIntoView({block:'start',behavior:'smooth'})}});
q.addEventListener('input',filtre);cache.addEventListener('change',filtre);
try{var h=new URLSearchParams(location.search).get('q');if(h)q.value=h}catch(e){}
marque();filtre();fig.gtvReset()});
</script>"""


def lieux_codes():
    d = json.load(open(os.path.join(ROOT, "codes-lieux.json"), encoding="utf-8"))
    ids = [x["id"] for x in d["lieux"]]
    assert len(ids) == len(set(ids)), "codes-lieux.json : id en double"
    for x in d["lieux"]:
        assert x["cat"] in LIEUX_CATS and bool(x["codes"]) == (x["cat"] != "change"), x["id"]
        assert not x.get("lien") or os.path.exists(os.path.join(ROOT, x["lien"])), (x["id"], x["lien"])
    return d


def codes_gangs_table():
    """Tableau des coffres de gangs pour l'article des opérations illégales : mêmes données que la page des codes."""
    return table_html({"cols": ["Repaire", "Code", "Où est l'indice"],
                       "rows": [[x["nom"], x["codes"][0][1], x["indice"]] for x in lieux_codes()["lieux"] if x["cat"] == "gang" and x["codes"][0][0] == "Coffre"],
                       "note": "Codes donnés par au moins deux guides. Tapés par nous en jeu : " + ", ".join(f'{x["codes"][0][1]} ({x["nom"]})' for x in lieux_codes()["lieux"] if x["cat"] == "gang" and x.get("vu")) + "."})


def lieux_page():
    import unicodedata
    d = lieux_codes()
    L = d["lieux"]
    fixes = [x for x in L if x["cat"] != "change"]
    nb = sum(len(x["codes"]) for x in fixes)
    plat = lambda s: "".join(c for c in unicodedata.normalize("NFD", s.lower().replace("’", " ").replace("'", " ")) if unicodedata.category(c) != "Mn")

    def fiche(x):
        cd = "".join(f'<p><small>{e(n)}</small><span class="nb{" long" if not c.isdigit() else ""}" role="img" aria-label="{e(c)}">'
                     + ("".join(f"<b>{k}</b>" for k in c) if c.isdigit() else "".join(f"<b>{e(k)}</b>" for k in c.split(", "))) + "</span></p>" for n, c in x["codes"])
        cd = f'<div class="cd">{cd}</div>' if cd else '<p class="varie">Le code change : lis-le sur place.</p>'
        dl = "".join(f"<dt>{n}</dt><dd>{e(x[k])}</dd>" for n, k in (("Où", "ou"), ("Indice", "indice"), ("Dedans", "gain")) if x.get(k) and not (k == "ou" and x.get("acces")))
        if x.get("repere"):
            dl += f'<dt>À côté</dt><dd>{e(x["repere"]["nom"])}</dd>'
        pas = '<ol class="pas">' + "".join(f"<li><span>{e(p)}</span></li>" for p in x["acces"]) + "</ol>" if x.get("acces") else ""
        mini = (f'<button type="button" class="mini voir" data-id="{x["id"]}" data-x="{x["x"]}" data-y="{x["y"]}" data-f="{LIEUX_CATS[x["cat"]][2]}" aria-label="Voir {e(x["nom"])} sur la carte">'
                f'<span>{"Agrandir" if x.get("exact") else "Position approximative"}</span></button>') if "x" in x else ""
        voir = f'<a class="voir" href="#carte" data-id="{x["id"]}">Voir sur la carte</a>' if "x" in x else ""
        lien = f'<a href="{e(x["lien"])}">Le guide</a>' if x.get("lien") else ""
        if any(v["id"] == x.get("video") for v in VIDEOS):  # seulement une fois la vidéo sortie
            lien += f'<a href="https://www.youtube.com/shorts/{e(x["video"])}" target="_blank" rel="noopener">▶ La vidéo</a>'
        t = plat(" ".join([x["nom"], x["zone"], x.get("ou", ""), " ".join(x.get("acces", [])), x.get("repere", {}).get("nom", ""), x.get("gain", ""), x.get("note", ""), LIEUX_CATS[x["cat"]][0]] + [f"{a} {b}" for a, b in x["codes"]]))
        return (f'<li class="lieu" id="{x["id"]}" data-id="{x["id"]}" data-cat="{x["cat"]}" data-t="{e(t)}"><div><h3>{e(x["nom"])}</h3><p class="z">{e(x["zone"])}</p></div>{cd}{mini}{pas}<dl>{dl}</dl>'
                + (f'<p class="vu">✓ {e(x["vu"])}</p>' if x.get("vu") else "")
                + (f'<div class="caps">' + "".join(f'<figure><img src="{e(s)}" alt="{e(x["nom"])}, GTA 6. {e(l)}" width="1240" height="930" loading="lazy" decoding="async"><figcaption>{e(l)}</figcaption></figure>' for s, l in x["captures"]) + "</div>" if x.get("captures") else "")
                + (f'<p class="nt">{e(x["note"])}</p>' if x.get("note") else "") + f'<div class="ac"><button type="button" class="fini" aria-pressed="false">Marquer fait</button>{voir}{lien}</div></li>')

    def sur_carte(x):  # code écrit à côté du repère
        c = [k for _, k in x["codes"]]
        t = " / ".join(c)
        return "Code sur place" if not c else t if len(t) <= 15 else c[0] if len(c[0]) <= 15 else "Mot de passe"

    spots = "".join(f'<a class="spot{"" if x.get("exact") else " appr"}" data-c="{e(sur_carte(x))}" data-n="{e(x["nom"])}" href="#{x["id"]}" data-id="{x["id"]}" data-x="{x["x"]}" data-y="{x["y"]}" transform="translate({x["x"]} {x["y"]})" aria-label="{e(x["nom"])}">'
                    f'<g class="pg"><circle class="dot" r="17" fill="{LIEUX_CATS[x["cat"]][2]}"/><text class="ico" y="6.5" text-anchor="middle">{LIEUX_CATS[x["cat"]][3]}</text></g></a>' for x in L if "x" in x)
    reps = "".join(f'<g class="rep" data-x="{r["x"]}" data-y="{r["y"]}" transform="translate({r["x"]} {r["y"]})" hidden><g><rect x="-6" y="-6" width="12" height="12" rx="3"/><text x="11" y="6">{e(r["nom"])}</text></g></g>'
                   for r in {x["repere"]["nom"] + str(x["repere"]["x"]): x["repere"] for x in L if x.get("repere")}.values())
    hors = [x["nom"] for x in L if "x" not in x and x["zone"] != "Partout"]
    appr = [x["nom"] for x in L if "x" in x and not x.get("exact")]
    ctrl = ('<div class="map-ctrl" role="group" aria-label="Zoom de la carte"><button type="button" data-zoom="in" aria-label="Zoomer">+</button>'
            '<button type="button" data-zoom="out" aria-label="Dézoomer">−</button><button type="button" data-zoom="reset" aria-label="Voir toute la carte">⟲</button>'
            '<button type="button" data-zoom="full" aria-label="Plein écran" title="Plein écran">⛶</button></div>')
    intro = {"gang": "Le code est toujours le même : tape-le directement, sans chercher l'indice. Les 39 repaires et leur butin sont dans <a href=\"actus/guide-operations-illegales-gangs-gta-6.html\">le guide des opérations illégales</a>.",
             "garage": "Des voitures uniques à prendre. Garde de la place dans un garage avant d'y aller.",
             "coffre": "Des coffres hors mission, à ouvrir quand tu veux.",
             "porte": "Certaines énigmes demandent une étape avant d'accepter le code : c'est noté dans la fiche.",
             "mission": "Pas de spoiler ici, juste le code. Ceux des bijouteries ne marchent que pendant le contrat.",
             "change": "Inutile de chercher un numéro sur Internet pour ceux-là. Voici où regarder."}
    groupes = "".join(f'<section class="cl-g" style="--cc:{c}"><h2 id="cat-{k}"><i></i>{e(n)}</h2><p>{intro[k]}</p><ul class="cl-liste">' + "".join(fiche(x) for x in L if x["cat"] == k) + "</ul></section>"
                      for k, (n, _, c, _i) in LIEUX_CATS.items())
    faq = [("Les codes des coffres sont-ils les mêmes pour tout le monde ?", "Oui dans les repaires de gangs, les garages et les coffres cachés. Non dans les magasins et les banques : le code change à chaque braquage."),
           ("Peut-on taper un code sans avoir trouvé l'indice ?", "Oui pour presque tous. Quelques énigmes font exception : le chalet Evergreen, par exemple, refuse le code tant que tu n'as pas photographié les deux e-mails."),
           ("Comment ouvrir un coffre de magasin ou de banque ?", "Vise un employé et demande-lui le code, ou cherche un post-it, un tableau ou un ordinateur près du coffre. Une bombe collante marche aussi, mais elle attire la police."),
           ("Quel code faire en premier ?", "Va à Brooks Boatworks, à Port Gellhorn. Avec 6823, 0300 et 6969, tu ouvres trois coffres du même gang dans la même ville."),
           ("Est-ce que ce sont des codes de triche ?", "Non. Ces codes s'entrent sur les claviers du jeu et ne bloquent ni la sauvegarde ni les trophées. Les codes de triche ont leur propre page.")]
    body = (f'<p class="lead">Les {nb} codes connus à taper dans le jeu, au même endroit : le numéro, où il se tape et ce qu\'il y a derrière. Cherche un lieu ou touche la carte.</p>'
            '<div class="cl"><div class="cl-tools"><label class="sr" for="clq">Chercher un lieu ou un code</label><input id="clq" type="search" placeholder="Un lieu, une ville, une voiture, un code…" autocomplete="off">'
            '<div class="cl-row" role="group" aria-label="Filtrer par type"><button type="button" data-c="all" aria-pressed="true">Tout</button>'
            + "".join(f'<button type="button" data-c="{k}" aria-pressed="false" style="--cc:{c}"><i></i>{e(s)}</button>' for k, (_, s, c, _i) in LIEUX_CATS.items())
            + '</div><div class="cl-etat"><p id="cln" role="status" aria-live="polite"></p><label><input type="checkbox" id="clh">Cacher ceux que j\'ai faits</label></div></div>'
            '<div class="cl-row cl-vues" id="carte" role="group" aria-label="Aller à une région">' + "".join(f'<button type="button" data-vue="{x},{y},{w}">{e(n)}</button>' for n, x, y, w in LIEUX_VUES) + '</div>'
            f'<div class="carte-grid"><figure class="map" data-map data-deep="/assets/carte-tuiles/">{ctrl}<svg viewBox="0 0 1354 1891" role="group" aria-label="Carte de Leonida avec les codes">'
            f'<image data-hd="/assets/carte-leonida-hd.webp" href="/assets/carte-leonida-officielle.jpg" width="1354" height="1891" preserveAspectRatio="none"/><g class="tuiles"></g><g class="reps">{reps}</g>{spots}</svg>'
            f'<figcaption>Carte officielle : Rockstar Games. Repères : GTASTUCE VICE.</figcaption></figure>'
            '<aside class="spot-info" id="spot-info" aria-live="polite"><p class="si-hint">Touche un repère pour voir son code.</p></aside></div>'
            f'<p class="cl-note">Un rond avec un nombre regroupe plusieurs codes : touche-le pour zoomer. Sur ordinateur, clique sur la carte puis sers-toi de la molette. Position approximative : {e(", ".join(appr))}. Pas encore placé : {e(", ".join(hors))}.</p>'
            f'<p class="cl-vide" hidden>Aucun code ne correspond. Essaie un nom de ville, comme Hamlet ou La Perle.</p>{groupes}</div>'
            '<h2 id="faq">Questions fréquentes</h2><div class="faq">' + "".join(f"<details><summary>{e(a)}</summary><p>{e(b)}</p></details>" for a, b in faq) + '</div>'
            '<h2>À lire aussi</h2><ul><li><a href="actus/guide-coffres-codes-braquage-gta-6.html">Ouvrir un coffre sans code : crochetage, explosifs</a></li>'
            '<li><a href="actus/guide-operations-illegales-gangs-gta-6.html">Les 39 repaires de gangs et ce qu\'il faut y prendre</a></li><li><a href="gta-6-codes-triche.html">Les 61 codes de triche</a></li></ul>'
            '<div class="box"><p>Chaque code vient d\'au moins deux guides ou relevés de joueurs, comparés entre eux. On ne les a pas encore tous tapés nous-mêmes. Un code ne marche pas chez toi ? <a href="contact.html">Dis-le-nous</a>, on corrige.</p></div>'
            f'<p class="srcs">Mis à jour le {fr_date(d["updated"] + "T12:00:00")}. Sources : ' + " ".join(f'<a href="{e(s["u"])}" target="_blank" rel="noopener">{e(s["t"])}</a>' for s in d["sources"]) + "</p>")
    desc = f"Les {nb} codes de GTA 6 à taper en jeu : coffres de gangs, garages, bunkers et portes, avec la position sur la carte, l'indice et le butin."
    url = f"{BASE}/{LIEUX_SLUG}.html"
    ld = [{"@context": "https://schema.org", "@type": "Article", "headline": LIEUX_TITLE, "description": desc, "inLanguage": "fr-FR", "dateModified": d["updated"], "url": url, "image": SHARE_IMG,
           "author": {"@type": "Organization", "name": "GTASTUCE VICE"}, "publisher": {"@type": "Organization", "name": "GTASTUCE VICE", "logo": {"@type": "ImageObject", "url": f"{BASE}/favicon-512.png"}}},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in faq]}]
    h = simple_page(LIEUX_SLUG + ".html", LIEUX_TITLE, desc, "Tous les codes de coffres de GTA 6", "Avec les portes et les garages", body, ld)
    h = h.replace("</head>", f"<style>{LIEUX_CSS}.faq details{{background:var(--night2);border:1px solid var(--line);border-radius:14px;padding:14px 16px;margin:0 0 10px}}.faq summary{{cursor:pointer;font-weight:700}}.srcs a{{margin-right:10px}}</style>\n</head>", 1).replace("</body>", LIEUX_JS + "\n</body>", 1)
    open(os.path.join(ROOT, LIEUX_SLUG + ".html"), "w", encoding="utf-8").write(h)
    return d["updated"]


# ---------- Ressources communes injectées dans toutes les pages ----------
HEAD_ASSETS = ('<link rel="manifest" href="/manifest.webmanifest">\n<meta name="apple-mobile-web-app-capable" content="yes">\n<meta name="mobile-web-app-capable" content="yes">\n<meta name="apple-mobile-web-app-title" content="GTASTUCE">\n<meta name="apple-mobile-web-app-status-bar-style" content="black">\n'
               '<link rel="stylesheet" href="/assets/motion.css">\n<link rel="stylesheet" href="/assets/base.css">\n'
               "<script>try{if(localStorage.getItem('gtv_motion')==='off')document.documentElement.classList.add('no-motion')}catch(e){}</script>\n"
               '<script src="/assets/motion.js" defer></script>\n<script src="/assets/site.js" defer></script>')

ICO = {
    "home": '<path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
    "actus": '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 9h10M7 13h10M7 17h6"/>',
    "carte": '<path d="M9 4l6 2 6-2v16l-6 2-6-2-6 2V6z"/><path d="M9 4v16M15 6v16"/>',
    "secrets": '<circle cx="12" cy="10" r="3"/><path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/>',
    "search": '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5L21 21"/>'}
TABS = [("home", "Accueil", "/index.html"), ("actus", "Actus", "/actus.html"), ("carte", "Carte", "/gta-6-carte.html"),
        ("secrets", "Secrets", "/gta-6-easter-eggs.html"), ("search", "Chercher", "/recherche.html")]


def tabbar_html(page):
    cur = {"index.html": "home", "actus.html": "actus", "gta-6-carte.html": "carte", "gta-6-easter-eggs.html": "secrets", "recherche.html": "search"}.get(page, "actus" if "/actus/" in page else "")
    return ('<nav class="tabbar" aria-label="Navigation rapide">' + "".join(
        f'<a href="{h}"{" aria-current=\"page\"" if k == cur else ""}><svg viewBox="0 0 24 24" aria-hidden="true">{ICO[k]}</svg><span>{n}</span></a>'
        for k, n, h in TABS) + '</nav>')


def build_faq():
    faq = json.load(open(os.path.join(ROOT, "faq.json"), encoding="utf-8"))
    groups = []
    for x in faq:
        if x["g"] not in groups:
            groups.append(x["g"])
    body = ('<p class="lead">Les questions qu\'on se pose le plus sur GTA 6, avec une réponse courte et le guide complet pour aller plus loin. '
            'Une question qui manque ? <a href="contact.html">Pose-la-moi</a>, je l\'ajoute.</p>')
    for g in groups:
        body += f'<h2>{e(g)}</h2><div class="faq">' + "".join(
            f'<details class="fq"><summary>{e(x["q"])}</summary><p>{e(x["a"])}</p><p><a href="{e(x["l"])}">Lire le guide complet →</a></p></details>'
            for x in faq if x["g"] == g) + "</div>"
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "url": f"{BASE}/gta-6-faq.html", "inLanguage": "fr-FR",
          "mainEntity": [{"@type": "Question", "name": x["q"], "acceptedAnswer": {"@type": "Answer", "text": x["a"]}} for x in faq]}
    open(os.path.join(ROOT, "gta-6-faq.html"), "w", encoding="utf-8").write(
        simple_page("gta-6-faq.html", "FAQ GTA 6 : toutes les réponses à tes questions (consoles, online, codes, argent…)",
                    "Consoles, mode online, taille, codes de triche, argent, sauvegarde, trophées : les réponses rapides aux questions les plus posées sur GTA 6.",
                    "FAQ GTA 6 : tes questions, nos réponses", "La FAQ", body, ld))


def all_pages():
    files = [os.path.join(ROOT, f) for f in os.listdir(ROOT) if f.endswith(".html")]
    return files + [os.path.join(ROOT, "actus", f) for f in os.listdir(os.path.join(ROOT, "actus")) if f.endswith(".html")]


def inject_assets():
    """Motion design + base.css + site.js + lien d'évitement, sur toutes les pages (idempotent)."""
    for f in all_pages():
        if os.path.relpath(f, ROOT) == "index.html":  # l'accueil a son propre style et sa propre barre (assets/accueil/)
            t = open(f, encoding="utf-8").read()
            if 'rel="manifest"' not in t:
                open(f, "w", encoding="utf-8").write(t.replace("</head>", HEAD_ASSETS.split('<link rel="stylesheet"')[0] + "</head>", 1))
            continue
        t = open(f, encoding="utf-8").read()
        o = t
        t = re.sub(r'<link rel="manifest" href="/manifest\.webmanifest">\n(?:<meta name="[^"]*" content="[^"]*">\n)*', "", t)
        t = re.sub(r'<link rel="stylesheet" href="/assets/motion\.css">\n(?:<link rel="stylesheet" href="/assets/base\.css">\n<script>try\{.*?</script>\n)?<script src="/assets/motion\.js" defer></script>\n(?:<script src="/assets/site\.js" defer></script>\n)?', "", t, flags=re.S)
        t = t.replace("</head>", HEAD_ASSETS + "\n</head>", 1)
        if 'class="skip"' not in t:
            t = re.sub(r"<body>\n?", '<body>\n<a class="skip" href="#contenu">Aller au contenu</a>\n', t, count=1)
        t = re.sub(r'<nav class="tabbar".*?</nav>\n?', "", t, flags=re.S)
        rel = os.path.relpath(f, ROOT).replace(os.sep, "/")
        t = t.replace("</body>", tabbar_html(rel if not rel.startswith("actus/") else "/actus/" + rel) + "\n</body>", 1)
        if t != o:
            open(f, "w", encoding="utf-8").write(t)


def lastmods(paths, fixed):
    """Date de dernière modification réelle (empreinte du contenu), au lieu de « aujourd'hui » à chaque build."""
    store_p = os.path.join(ROOT, "lastmod.json")
    store = json.load(open(store_p)) if os.path.exists(store_p) else {}
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    out = {}
    for path in paths:
        if fixed.get(path):
            out[path] = fixed[path]
            continue
        txt = open(os.path.join(ROOT, path), encoding="utf-8").read()
        h = hashlib.sha1(txt.encode()).hexdigest()
        if store.get(path, [None])[0] != h:
            store[path] = [h, today]
        out[path] = store[path][1]
    json.dump(store, open(store_p, "w"), indent=0, sort_keys=True)
    return out


def main():
    arts = json.load(open(os.path.join(ROOT, "articles.json"), encoding="utf-8"))
    arts.sort(key=lambda a: a["date"], reverse=True)
    # Pages fusionnées (champ "merged_into") : elles deviennent une redirection vers la page qui les remplace,
    # sortent du sitemap, des listes et des pages sujets (consolidation pour Google).
    merged = [a for a in arts if a.get("merged_into")]
    arts = [a for a in arts if not a.get("merged_into")]
    live = {a["slug"] for a in arts}
    for a in merged:
        assert a["merged_into"] in live, (a["slug"], a["merged_into"])
    secrets = json.load(open(os.path.join(ROOT, "secrets.json"), encoding="utf-8"))
    sec_ids = {s["id"] for s in secrets}
    hub_slugs = {h["slug"] for h in HUBS}
    for a in arts:  # garde-fous de rédaction
        assert re.fullmatch(r"[a-z0-9-]+", a["slug"]), a["slug"]
        assert os.path.exists(os.path.join(ROOT, a["img"])), a["img"]
        assert set(a.get("topics", [])) <= hub_slugs, (a["slug"], a.get("topics"))
        assert set(a.get("secrets", [])) <= sec_ids, (a["slug"], a.get("secrets"))
        if "topics" not in a:
            print(f"⚠ {a['slug']} : pas de champ topics (classement par mots-clés du titre)")
    for a in arts:
        for b in a["body"]:
            if isinstance(b, dict) and "capture" in b:
                assert os.path.exists(os.path.join(ROOT, b["capture"])), (a["slug"], b["capture"])
    for s in secrets:
        assert s["status"] in STATUS, (s["id"], s["status"])
        if s.get("capture"):
            assert os.path.exists(os.path.join(ROOT, s["capture"])), (s["id"], s["capture"])
    hub_dates = build_static_pages(arts, secrets)
    cheat_date = cheat_page()
    lieux_date = lieux_page()
    css = styles()
    out = os.path.join(ROOT, "actus")
    os.makedirs(out, exist_ok=True)
    keep = set()
    by_id = {s["id"]: s for s in secrets}
    for a in arts:
        name = a["slug"] + ".html"
        keep.add(name)
        open(os.path.join(out, name), "w", encoding="utf-8").write(page(a, arts, css, by_id))
    for a in merged:
        name = a["slug"] + ".html"
        keep.add(name)
        to = a["merged_into"] + ".html"
        open(os.path.join(out, name), "w", encoding="utf-8").write(
            f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>Page déplacée – GTASTUCE VICE</title>'
            f'<link rel="canonical" href="{BASE}/actus/{to}"><meta name="robots" content="noindex,follow">'
            f'<meta http-equiv="refresh" content="0; url={to}"></head><body><p>Cette page a été regroupée : '
            f'<a href="{to}">lire la version complète</a>.</p></body></html>')
    for f in os.listdir(out):
        if f.endswith(".html") and f not in keep:
            os.remove(os.path.join(out, f))
    build_faq()
    inject_assets()
    newest = max(a.get("updated", a["date"]) for a in arts)[:10]
    static = ["index.html", LIEUX_SLUG + ".html", "gta-6-codes-triche.html", "gta-6-faq.html", "actus.html", "matos.html", CADEAUX_SLUG] + [h["slug"] + ".html" for h in HUBS] + ["a-propos.html", "contact.html", "mentions-legales.html"]
    lm = lastmods(static, {"index.html": newest, "actus.html": newest, LIEUX_SLUG + ".html": lieux_date, "gta-6-codes-triche.html": cheat_date, **{h["slug"] + ".html": hub_dates.get(h["slug"]) for h in HUBS}})
    urls = [(f"{BASE}/" if p == "index.html" else f"{BASE}/{p}", lm[p]) for p in static]
    urls += [(f"{BASE}/actus/{a['slug']}.html", a.get("updated", a["date"])[:10]) for a in arts]
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    sm += "".join(f"<url><loc>{u}</loc><lastmod>{d}</lastmod></url>\n" for u, d in urls) + "</urlset>\n"
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write(sm)
    open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8").write(f"User-agent: *\nAllow: /\nSitemap: {BASE}/sitemap.xml\n")
    print(f"{len(arts)} pages générées dans actus/, sitemap.xml à jour")


if __name__ == "__main__":
    main()
