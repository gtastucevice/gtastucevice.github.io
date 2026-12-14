#!/usr/bin/env python3
"""Vidéo « TOP N » verticale (format validé par Roméo) : une image officielle plein écran par élément,
gros numéro, titre et une ligne d'explication, compte à rebours, musique libre de droits + effets.
Usage : python3 outils/video_top.py spec.json
spec : {"slug", "hook": {"lines": [[txt, "w|y"]...], "image": "banque/x.jpg"},
        "items": [{"title", "text", "image", "tag"(facultatif: "À TESTER"/"RUMEUR")}...]  (dans l'ordre d'affichage),
        "voice": [wav accroche, wav élément 1, ..., wav fin] (facultatif : voix off générée avec Speko),
        "outro": {"line"}, "music": "/chemin.mp3" (facultatif), "bars_per_item": 2.5,
        "order": "up" (facultatif : numérote les étapes 1, 2, 3… au lieu du compte à rebours),
        "mood": "alerte" | "calme" (facultatif, sur le hook ou un élément : teinte orange = problème, nuit = solution)}
Gameplay : à la place de "image", un élément (ou l'accroche) peut avoir
  "clip": {"src": "video.mp4", "start": s, "len": 14, "speed": 1, "crop": [x, y, l, h]}
  -> plein écran vertical (recadré au centre ; "fx": 0 à 1 pour déplacer le cadrage à gauche/droite), son du jeu coupé,
  crédit « Capture en jeu : GTASTUCE VICE ». "band": true pour l'ancien format (bande 16:9 au centre, fond flouté).
Améliorations du 14/12 (validées par Roméo) :
  - plein écran agrandi de 18 % ("hud": 1.18) et bas coupé : plus de sous-titres du jeu ni de mini-carte ;
  - "zoom": [x, y, l, h] (fractions de l'image source) dans un "clip" = gros plan plein écran sur une PREUVE
    (message à l'écran, menu, chiffre) : à utiliser dès qu'un texte du jeu doit être lu ; jamais de "band" pour ça ;
  - "clips": [clip, clip…] sur un élément = plusieurs plans qui s'enchaînent toutes les "shot" s (2,5 par défaut) ;
  - accroche : seulement le titre choc (pas de sous-titres par-dessus) ;
  - fin : la question s'affiche en gros sur le dernier plan de jeu (plus d'écran fixe), environ 1,5 s + la voix."""
import json, math, os, re, subprocess, sys, importlib.util
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
spec_ = importlib.util.spec_from_file_location("vs", os.path.join(HERE, "video_site.py")); vs = importlib.util.module_from_spec(spec_); spec_.loader.exec_module(vs)
W, H, FPS, BAR, BEAT = vs.W, vs.H, vs.FPS, vs.BAR, vs.BEAT
NIGHT, PINK, PINK2, YEL, WHITE = vs.NIGHT, vs.PINK, vs.PINK2, vs.YEL, vs.WHITE
fnt = vs.fnt; ease = vs.ease

_CACHE = {}
def cover(img, t, zoom=0.08, pan=30):
    """Zoom lent et continu, calculé au sous-pixel (pas de tremblement). t peut dépasser 1 pendant les fondus."""
    key = id(img)
    if key not in _CACHE:  # pré-agrandit l'image une fois pour un rendu net
        w, h = img.size; k = max(W / (h * W / H), H / h) * 1.25
        _CACHE[key] = img.resize((int(w * k), int(h * k)), Image.LANCZOS)
    src = _CACHE[key]; w, h = src.size
    s_ = 1 + zoom * min(1.15, max(0.0, t))
    ch = h / s_; cw = ch * W / H
    if cw > w: cw = w; ch = cw * H / W
    cx = w / 2 + pan * 1.6 * (t - 0.5); cy = h / 2
    x0 = min(max(0, cx - cw / 2), w - cw); y0 = min(max(0, cy - ch / 2), h - ch)
    sc = cw / W
    return src.transform((W, H), Image.AFFINE, (sc, 0, x0, 0, sc, y0), resample=Image.BICUBIC)

def wrap(d, txt, f, maxw):
    words, lines, cur = txt.split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if d.textlength(t, font=f) > maxw and cur: lines.append(cur); cur = wd
        else: cur = t
    if cur: lines.append(cur)
    return lines

def ease_out(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3

# ---------- extraits de gameplay (captures en jeu) ----------
CAPTURE_CREDIT = "Capture en jeu : GTASTUCE VICE"
BAND_Y, BAND_H = 520, 810   # bande au milieu de l'écran vertical (16:9 rogné sur les côtés, plus lisible sur téléphone)
_CLIPS = {}
def clip_frames(c):
    """Extrait une fois les images d'un passage de vidéo (son coupé : jamais le son du jeu, pour les droits)."""
    full = not c.get("band")
    key = (c["src"], c["start"], full, c.get("fx", 0.5), tuple(c.get("zoom") or ()), c.get("hud", 1.18))
    if key not in _CLIPS:
        d = f"{vs.TMP}/clip_{'full' if full else BAND_H}_{abs(hash(key))}"
        if full and c.get("zoom"):  # gros plan sur une preuve (message, menu) : [x, y, l, h] en fractions de l'image
            zx, zy, zw, zh = c["zoom"]
            vf = (f"fps={FPS},crop=iw*{zw}:ih*{zh}:iw*{zx}:ih*{zy},"
                  f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}")
        elif full:  # 13/12 : on agrandit un peu et on coupe le bas -> plus de sous-titres du jeu ni de mini-carte
            hz = int(H * c.get("hud", 1.18)) // 2 * 2
            vf = f"fps={FPS},scale=-2:{hz}:flags=lanczos,crop={W}:{H}:(iw-{W})*{c.get('fx', 0.5)}:0"
        else: vf = f"fps={FPS},scale=-2:{BAND_H}:flags=lanczos,crop={W}:{BAND_H}"
        if not os.path.isdir(d) or not os.listdir(d):
            os.makedirs(d, exist_ok=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(c["start"]), "-i", c["src"], "-t", str(c.get("len", 14)),
                            "-an", "-vf", vf, "-q:v", "2", f"{d}/%05d.jpg"], check=True)
        _CLIPS[key] = sorted(os.path.join(d, f) for f in os.listdir(d))
    return _CLIPS[key]

def clip_frame(c, sec):
    fr = clip_frames(c); i = max(0, min(len(fr) - 1, int(sec * FPS * c.get("speed", 1.0))))
    return Image.open(fr[i]).convert("RGB")

def pick_clip(it, sec):
    """Rythme (14/12) : un élément peut enchaîner plusieurs extraits ("clips"), un nouveau plan toutes les ~2,5 s."""
    cl = it.get("clips")
    if not cl: return it.get("clip"), sec
    shot = it.get("shot", 2.5); k = int(sec // shot)
    return cl[k % len(cl)], sec - k * shot

def clip_layout(c, sec, dim=1.0):
    """Fond = même image floutée et assombrie, bande nette au centre, fin liseré rose."""
    if not c.get("band"):  # plein écran (par défaut depuis le 23/11) : l'action remplit tout l'écran vertical
        fr = clip_frame(c, sec)
        return ImageEnhance.Brightness(fr).enhance(0.8 * dim if dim < 1 else 1.0)
    band = clip_frame(c, sec)
    if c.get("crop"):  # zoom sur une partie (x, y, l, h en fractions)
        x, y, w, h = c["crop"]; bw, bh = band.size
        band = band.crop((int(x * bw), int(y * bh), int((x + w) * bw), int((y + h) * bh))).resize((W, BAND_H), Image.LANCZOS)
    small = band.resize((W // 8, BAND_H // 8)).filter(ImageFilter.GaussianBlur(3))
    k = H / small.size[1]; bg = small.resize((int(small.size[0] * k), H), Image.BILINEAR)
    x0 = (bg.size[0] - W) // 2; bg = bg.crop((x0, 0, x0 + W, H))
    bg = ImageEnhance.Brightness(bg).enhance(0.35 * dim)
    if dim < 1: band = ImageEnhance.Brightness(band).enhance(0.75)
    bg.paste(band, (0, BAND_Y))
    d = ImageDraw.Draw(bg); d.rectangle([0, BAND_Y - 6, W, BAND_Y - 1], fill=PINK); d.rectangle([0, BAND_Y + BAND_H, W, BAND_Y + BAND_H + 5], fill=PINK)
    return bg

GRAD = Image.new("RGBA", (W, H), (0, 0, 0, 0)); _g = ImageDraw.Draw(GRAD)
for y in range(H):
    a = 0
    if y < 380: a = int(140 * (1 - y / 380) ** 1.5)
    if y > 900: a = max(a, int(230 * min(1, (y - 900) / 620) ** 1.2))
    _g.line([(0, y), (W, y)], fill=(12, 6, 26, a))

GRAD_CLIP = Image.new("RGBA", (W, H), (0, 0, 0, 0)); _g2 = ImageDraw.Draw(GRAD_CLIP)
for y in range(H):  # 14/12 : voile léger sur le gameplay (texte lisible sans assombrir l'image)
    a = 0
    if y < 420: a = int(110 * (1 - y / 420) ** 1.6)
    if y > 1250: a = max(a, int(120 * min(1, (y - 1250) / 670) ** 1.3))
    _g2.line([(0, y), (W, y)], fill=(8, 4, 18, a))

def text_layer(draw_fn, alpha, dy):
    """Dessine sur un calque transparent puis l'applique avec une opacité et un décalage vertical.
    Style « motion-gtastuce » (24/11) : pendant l'apparition, le texte arrive flou puis devient net (blur-in)."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(lay))
    if 0 < alpha < 0.98:
        bb = lay.getbbox()
        if bb:
            x0, y0, x1, y1 = max(0, bb[0] - 30), max(0, bb[1] - 30), min(W, bb[2] + 30), min(H, bb[3] + 30)
            lay.paste(lay.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(10 * (1 - alpha))), (x0, y0))
    if dy: lay = lay.transform(lay.size, Image.AFFINE, (1, 0, 0, 0, 1, -dy))
    if alpha < 1: lay.putalpha(lay.getchannel("A").point(lambda v: int(v * alpha)))
    return lay

def shadow_text(d, xy, txt, f, fill):
    x, y = xy
    d.text((x + 3, y + 4), txt, font=f, fill=(0, 0, 0, 150)); d.text((x, y), txt, font=f, fill=fill)

def word_times(text, start, dur):
    """Répartit les mots sur la durée de la voix (poids = longueur, pauses sur la ponctuation)."""
    words = text.replace("...", "…").split(); w = []
    for wd in words: w.append(len(wd) + 2 + (5 if wd[-1] in ".,:;!?…" else 0))
    tot = sum(w) or 1; t, out = start, []
    for wd, ww in zip(words, w):
        d = dur * ww / tot; out.append((wd, t, t + d)); t += d
    return out

def chunks_of(wt, maxw=3):
    ch, cur = [], []
    for x in wt:
        cur.append(x)
        if len(cur) >= maxw or x[0][-1] in ".,:;!?…": ch.append(cur); cur = []
    if cur: ch.append(cur)
    return ch

CAP = fnt("ArchivoBlack.ttf", 92)
def draw_caption(im, chunks, sec, y=1180):
    """Sous-titres façon TikTok : le groupe de mots en cours, le mot prononcé en jaune, petite apparition."""
    cur = None
    for c in chunks:
        if c[0][1] - 0.05 <= sec <= c[-1][2] + 0.08: cur = c
    if not cur: return
    d = ImageDraw.Draw(im); words = [x[0].upper() for x in cur]
    sp = d.textlength(" ", font=CAP); widths = [d.textlength(wd, font=CAP) for wd in words]
    lines, line, lw = [], [], 0
    for i, wdt in enumerate(widths):
        if line and lw + sp + wdt > 960: lines.append(line); line, lw = [], 0
        line.append(i); lw += (sp if len(line) > 1 else 0) + wdt
    if line: lines.append(line)
    pop = ease_out((sec - cur[0][1]) / 0.14); scale = 0.88 + 0.12 * pop
    lay = Image.new("RGBA", (W, 420), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay); yy = 10
    for ln in lines:
        tw = sum(widths[i] for i in ln) + sp * (len(ln) - 1); x = (W - tw) / 2
        for i in ln:
            active = cur[i][1] <= sec < cur[i][2] + 0.02
            ld.text((x, yy), words[i], font=CAP, fill=YEL if active else WHITE, stroke_width=9, stroke_fill=(10, 4, 22))
            x += widths[i] + sp
        yy += 110
    if scale < 0.999:
        lay = lay.resize((int(W * scale), int(420 * scale)), Image.BICUBIC); ox = (W - lay.size[0]) // 2
    else: ox = 0
    im.alpha_composite(lay, (ox, int(y + (1 - scale) * 120)))

def progress(im, idx, N, sec, dur):
    """Barre de compte à rebours en haut de l'écran."""
    d = ImageDraw.Draw(im); gap = 10; bw = (W - 140 - gap * (N - 1)) / N
    for k in range(N):
        x = 70 + k * (bw + gap); d.rounded_rectangle([x, 60, x + bw, 70], radius=5, fill=(255, 255, 255, 70))
        f = 1 if k < idx else (min(1, sec / dur) if k == idx else 0)
        if f > 0: d.rounded_rectangle([x, 60, x + bw * f, 70], radius=5, fill=YEL + (255,))

# ---------- Ambiance « motion-gtastuce » : réseau de points qui dérive + humeur de couleur ----------
import random as _r
_r.seed(7)
_PTS = [(_r.uniform(60, W - 60), _r.uniform(150, H - 300), _r.uniform(0, 6.28), _r.uniform(0.15, 0.4)) for _ in range(18)]
MOODS = {"alerte": (122, 46, 14), "calme": (23, 10, 51)}
def ambiance(im, t, mood=None):
    """Fond qui vit : points reliés qui dérivent lentement (très discret) ; teinte orange (« alerte ») ou nuit (« calme »)."""
    if mood in MOODS:
        im.alpha_composite(Image.new("RGBA", (W, H), MOODS[mood] + (95,)))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    pos = [(x + 26 * math.sin(t * s + ph), y + 20 * math.cos(t * s * 1.3 + ph)) for x, y, ph, s in _PTS]
    for i, a in enumerate(pos):
        for b in pos[i + 1:]:
            dd = math.dist(a, b)
            if dd < 260: d.line([a, b], fill=(170, 210, 255, int(46 * (1 - dd / 260))), width=2)
    for x, y in pos: d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(190, 220, 255, 95))
    im.alpha_composite(lay)


def frame_item(img, n, it, t, sec, dur, chunks=None, idx=0, N=10):
    """sec = secondes écoulées dans le plan (pour des animations à vitesse fixe)."""
    if it.get("clip") or it.get("clips"):
        c_, s_ = pick_clip(it, sec); im = clip_layout(c_, s_).convert("RGBA"); im.alpha_composite(GRAD_CLIP)
    else: im = cover(img, t).convert("RGBA"); im.alpha_composite(GRAD); ambiance(im, t, it.get("mood"))
    # numéro : glisse depuis la gauche
    a1 = ease_out(sec / 0.45)
    nf = fnt("ArchivoBlack.ttf", 190)
    def dnum(d):
        shadow_text(d, (70, 110), f"#{n}", nf, YEL + (255,))
        if it.get("tag"):
            tf = fnt("ArchivoBlack.ttf", 40); tw = d.textlength(it["tag"], font=tf)
            d.rounded_rectangle([W - tw - 120, 160, W - 70, 228], radius=34, fill=PINK + (235,)); d.text((W - tw - 95, 171), it["tag"], font=tf, fill=NIGHT)
    lay = text_layer(dnum, a1, 0); lay = lay.transform(lay.size, Image.AFFINE, (1, 0, int(-60 * (1 - a1)), 0, 1, 0)); im.alpha_composite(lay)
    # titre puis texte : montent en fondu, l'un après l'autre
    d0 = ImageDraw.Draw(im)
    tf = fnt("ArchivoBlack.ttf", 86); lines = wrap(d0, it["title"].upper(), tf, 940)
    while len(lines) > 3: tf = fnt("ArchivoBlack.ttf", tf.size - 6); lines = wrap(d0, it["title"].upper(), tf, 940)
    bf = fnt("Inter.ttf", 48); blines = [] if chunks else wrap(d0, it["text"], bf, 940)[:3]
    ytop = H - 150 - len(blines) * 62 - 28 - len(lines) * int(tf.size * 1.1)
    if chunks:
        tf = fnt("ArchivoBlack.ttf", 64); lines = wrap(d0, it["title"].upper(), tf, 940)[:2]; ytop = 340
    a2 = ease_out((sec - 0.15) / 0.5); a3 = ease_out((sec - 0.45) / 0.5)
    def dtitle(d):
        y = ytop
        for ln in lines: shadow_text(d, (70, y), ln, tf, WHITE + (255,)); y += int(tf.size * 1.1)
    def dbody(d):
        y = ytop + len(lines) * int(tf.size * 1.1) + 28
        if blines: d.rectangle([70, y - 14, 150, y - 8], fill=PINK + (255,))
        for ln in blines: d.text((70, y + 6), ln, font=bf, fill=(236, 230, 250, 255)); y += 62
    im.alpha_composite(text_layer(dtitle, a2, int(36 * (1 - a2))))
    im.alpha_composite(text_layer(dbody, a3, int(28 * (1 - a3))))
    # fondu de sortie des textes juste avant la coupe
    out = ease_out((sec - (dur - 0.3)) / 0.3)
    isclip = it.get("clip") or it.get("clips")
    if chunks: draw_caption(im, chunks, sec, y=1390 if isclip else 1180); progress(im, idx, N, sec, dur)
    ImageDraw.Draw(im).text((70, H - 70), CAPTURE_CREDIT if isclip else "Image : Rockstar Games", font=fnt("Inter.ttf", 28), fill=(210, 200, 230, 255))
    return im.convert("RGB"), out

def main():
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    P = lambda p: p if os.path.isabs(p) else os.path.join(ROOT, p)
    BG = vs.synth_bg(); segs = []
    hk = spec["hook"]; himg = None if hk.get("clip") else Image.open(P(hk["image"])).convert("RGB")
    def f_hook(t, ta, sec, dur):
        if hk.get("clip"): im = clip_layout(hk["clip"], sec).convert("RGBA"); im.alpha_composite(GRAD_CLIP)
        else: im = ImageEnhance.Brightness(cover(himg, t, 0.10, 40)).enhance(0.55).convert("RGBA"); ambiance(im, t, hk.get("mood"))
        d0 = ImageDraw.Draw(im); y = 110 if hk.get("clip") else 640
        for k, (txt, c) in enumerate(hk["lines"]):
            size = 104 if hk.get("clip") else 124
            while size > 50 and d0.textlength(txt, font=fnt("ArchivoBlack.ttf", size)) > 960: size -= 4
            num = re.match(r"(\d+)(.*)", txt)
            if num and int(num.group(1)) >= 10 and sec < 1.1:  # compteur qui monte (accroche chiffrée)
                txt = str(int(round(int(num.group(1)) * ease_out(sec / 1.1)))) + num.group(2)
            fz = fnt("ArchivoBlack.ttf", size); w = d0.textlength(txt, font=fz); a = ease_out((sec - 0.2 * k) / 0.45)
            im.alpha_composite(text_layer(lambda d, txt=txt, fz=fz, w=w, y=y, c=c: shadow_text(d, ((W - w) / 2, y), txt, fz, vs.COL.get(c, WHITE) + (255,)), a, int(30 * (1 - a))))
            y += int(size * 1.12)
        ImageDraw.Draw(im).text((40, H - 70), CAPTURE_CREDIT if hk.get("clip") else "Image : Rockstar Games", font=fnt("Inter.ttf", 28), fill=(210, 200, 230, 255))
        if hk.get("clip") and CH[0] and not hk.get("lines"): draw_caption(im, CH[0], sec, y=1390)  # 14/12 : un seul texte à la fois
        return im.convert("RGB"), 0
    segs.append((hk.get("bars", 1.5) * BAR, f_hook))
    items = spec["items"]; N = len(items); bpi = spec.get("bars_per_item", 2.5)
    vt = spec.get("voice_text") or []; vf = spec.get("voice") or []
    def vdur(path):
        try: return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout)
        except Exception: return 0
    CH = [chunks_of(word_times(vt[i], 0.18, max(0.5, vdur(vf[i]) - 0.15))) if i < len(vt) and i < len(vf) and vt[i] else None for i in range(N + 2)]
    for i, it in enumerate(items):
        img = None if (it.get("clip") or it.get("clips")) else Image.open(P(it["image"])).convert("RGB"); n = i + 1 if spec.get("order") == "up" else N - i  # "up" : étapes 1, 2, 3… au lieu du compte à rebours
        segs.append((bpi * BAR, lambda t, ta, sec, dur, img=img, n=n, it=it, i=i: frame_item(img, n, it, t, sec, dur, CH[i + 1], i, N)))
    ot = spec.get("outro", {})
    last = items[-1] if items else {}
    def f_out_game(t, ta, sec, dur):
        c_, s_ = pick_clip(last, 1e3 + sec) if last.get("clips") else (last.get("clip"), 30 + sec)
        im = clip_layout(c_, s_, dim=0.75).convert("RGBA"); im.alpha_composite(GRAD_CLIP)
        q = ot.get("line", "TA NOTE SUR 10 ?").upper()
        def dq(d):
            f = fnt("ArchivoBlack.ttf", 112); ls = wrap(d, q, f, 940)
            while len(ls) > 3: f = fnt("ArchivoBlack.ttf", f.size - 8); ls = wrap(d, q, f, 940)
            y = 700 - len(ls) * f.size * 0.6
            for ln in ls:
                w = d.textlength(ln, font=f); d.text(((W - w) / 2, y), ln, font=f, fill=YEL + (255,), stroke_width=10, stroke_fill=(10, 4, 22)); y += int(f.size * 1.12)
            f2 = fnt("ArchivoBlack.ttf", 54); s2 = "gtastucevice.fr"; w2 = d.textlength(s2, font=f2)
            d.text(((W - w2) / 2, y + 60), s2, font=f2, fill=WHITE + (255,), stroke_width=6, stroke_fill=(10, 4, 22))
        a = ease_out(sec / 0.35); im.alpha_composite(text_layer(dq, a, int(30 * (1 - a))))
        ImageDraw.Draw(im).text((70, H - 70), CAPTURE_CREDIT, font=fnt("Inter.ttf", 28), fill=(210, 200, 230, 255))
        return im.convert("RGB"), 0
    def f_out(t, ta, sec, dur):
        if last.get("clip") or last.get("clips"): return f_out_game(t, ta, sec, dur)
        im = BG.copy().convert("RGBA")
        def dlogo(d):
            f1 = fnt("ArchivoBlack.ttf", 74); w1 = d.textlength("GTASTUCE VICE", font=f1); shadow_text(d, ((W - w1) / 2, 270), "GTASTUCE VICE", f1, WHITE + (255,))
            f = fnt("ArchivoBlack.ttf", 96); s_ = "gtastucevice.fr"; w = d.textlength(s_, font=f); shadow_text(d, ((W - w) / 2, 420), s_, f, YEL + (255,))
        def dcta(d):
            for k, s_ in enumerate([ot.get("line", "La carte de tous les secrets est sur le site"), ot.get("cta", "Abonne-toi pour la suite")]):
                f3 = fnt("Inter.ttf", 50); w = d.textlength(s_, font=f3); yy = 620 + k * 120
                d.rounded_rectangle([(W - w) / 2 - 34, yy, (W + w) / 2 + 34, yy + 94], radius=47, fill=(PINK if k else NIGHT) + (255,)); d.text(((W - w) / 2, yy + 18), s_, font=f3, fill=(NIGHT if k else WHITE) + (255,))
        a = ease_out(sec / 0.5); b2 = ease_out((sec - 0.35) / 0.5)
        im.alpha_composite(text_layer(dlogo, a, int(30 * (1 - a)))); im.alpha_composite(text_layer(dcta, b2, int(30 * (1 - b2))))
        return im.convert("RGB"), 0
    segs.append((ot.get("bars", 1.0) * BAR, f_out))  # 14/12 : fin courte (juste la question), plus d'écran fixe
    # Chaque plan dure au moins le temps de sa voix off (+0,35 s), pour ne jamais couper une phrase
    segs = [(max(d, vdur(vf[i]) + 0.35) if i < len(vf) and vf[i] and os.path.exists(vf[i]) else d, fn) for i, (d, fn) in enumerate(segs)]
    total = sum(s for s, _ in segs); wav = f"{vs.TMP}/music.wav"
    if spec.get("music") and os.path.exists(spec["music"]): vs.music_file(spec["music"], wav, total)
    else: vs.music(wav, total, 7)
    cuts, t = [], 0.0
    for dur, _ in segs: cuts.append(t); t += dur
    ev = [("riser", cuts[1] - 2.1, 0.5)] + [("swoosh1", c - 0.1, 0.75) for c in cuts[1:-1]] + [("swoosh2", cuts[-1] - 0.25, 0.6)]
    vs.add_sfx(wav, ev)
    voice = spec.get("voice")  # liste de wav : accroche, chaque élément, fin (même ordre que les plans)
    if voice:
        vs.mix_voice(wav, [(p, c + 0.18) for p, c in zip(voice, cuts)])
    os.makedirs(os.path.join(ROOT, "assets", "videos"), exist_ok=True); out = os.path.join(ROOT, "assets", "videos", spec["slug"] + ".mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
        "-map", "0:v", "-map", "1:a", "-t", f"{total:.3f}", "-af", f"afade=t=out:st={total-1.2:.3f}:d=1.2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    XF = 9  # fondu enchaîné de 0,3 s entre deux plans
    t0 = 0.0; prev = None
    for idx, (dur, fn) in enumerate(segs):
        n = round((t0 + dur) * FPS) - round(t0 * FPS)
        for k in range(n):
            fr, _ = fn(k / max(1, n - 1), (round(t0 * FPS) + k) / FPS, k / FPS, dur)
            if prev is not None and k < XF:
                pdur, pfn, pn = prev
                pf, _ = pfn(1 + (k + 1) / max(1, pn - 1), 0, pdur + (k + 1) / FPS, 10**6)
                fr = Image.blend(pf, fr, ease_out((k + 1) / XF))
            ff.stdin.write(fr.tobytes())
        prev = (dur, fn, n); t0 += dur
    ff.stdin.close(); ff.wait()
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "0.9", "-i", out, "-frames:v", "1", "-q:v", "3", out[:-4] + ".jpg"])
    print(f"OK {out} ({total:.1f} s)")

if __name__ == "__main__": main()
