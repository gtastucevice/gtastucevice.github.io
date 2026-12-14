#!/usr/bin/env python3
"""Vidéo YouTube LONGUE (16:9, 1920x1080) de GTASTUCE VICE : un guide de 4 à 8 min en chapitres,
voix off « Marc », extraits de gameplay de Roméo et captures, sous-titres incrustés, musique douce.
Créé le 14/12 (décision de Roméo : une vidéo longue par semaine sur YouTube, en plus des Shorts).

Usage : python3 outils/video_longue.py spec.json
spec : {
  "slug": "AAAA-MM-JJ-guide-sujet-gta6",
  "title": ["LIGNE 1", "LIGNE 2"],            # gros titre sur les 4 premières secondes
  "music": "/chemin/musique.mp3",              # facultatif (Pixabay, jamais dans le dépôt)
  "sections": [                                # dans l'ordre ; la 1re = l'accroche
    {"chapter": "Titre du chapitre",          # affiché 3,5 s en bas à gauche (pas pour l'accroche si "")
     "voice": "/tmp/vo/01.wav", "text": "texte lu (sert aux sous-titres)",
     "visuals": [                             # enchaînés en boucle jusqu'à la fin de la voix
        {"clip": {"src": "assets/rushs/x.mp4", "start": 12, "len": 5, "zoom": [x, y, l, h]}},  # zoom facultatif
        {"image": "assets/captures/x.jpg"},   # 4 s avec un zoom lent
        {"image": "banque/x.jpg", "credit": "Image : Rockstar Games"}]}],
  "outro": "Abonne-toi pour la suite"          # facultatif, texte de la dernière carte
}
Le son du jeu est toujours coupé. Crédit « Capture en jeu : GTASTUCE VICE » sur le gameplay et les captures."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
W, H, FPS = 1920, 1080, 30
FB = os.path.join(HERE, "fonts", "ArchivoBlack.ttf"); FI = os.path.join(HERE, "fonts", "Inter.ttf")
TMP = "/tmp/gtv_long"; os.makedirs(TMP, exist_ok=True)
CREDIT = "Capture en jeu : GTASTUCE VICE"

def run(cmd): subprocess.run(cmd, check=True)
def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                                capture_output=True, text=True).stdout or 0)
def P(p): return p if os.path.isabs(p) else os.path.join(ROOT, p)
def esc(t): return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace("%", "\\%")

def piece(v, i, out):
    """Un plan de 1920x1080 sans son, avec son crédit incrusté."""
    cred = esc(v.get("credit", CREDIT))
    dt = f"drawtext=fontfile={FI}:text='{cred}':x=40:y=h-56:fontsize=26:fontcolor=white@0.85:shadowx=2:shadowy=2"
    if "clip" in v:
        c = v["clip"]; vf = f"fps={FPS},"
        if c.get("zoom"):
            x, y, w, h = c["zoom"]; vf += f"crop=iw*{w}:ih*{h}:iw*{x}:ih*{y},"
            vf += f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1,{dt}"
        else:  # agrandi de 14 % et bas coupé : plus de sous-titres du jeu sous nos sous-titres
            vf += f"scale={int(W*1.14)//2*2}:{int(H*1.14)//2*2}:flags=lanczos,crop={W}:{H}:(iw-{W})/2:0,setsar=1,{dt}"
        run(["ffmpeg", "-v", "error", "-y", "-ss", str(c["start"]), "-i", P(c["src"]), "-t", str(c.get("len", 5)), "-an",
             "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out])
    else:
        n = 4 * FPS
        vf = (f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2},"
              f"zoompan=z='1+0.06*on/{n}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={FPS},setsar=1,{dt}")
        run(["ffmpeg", "-v", "error", "-y", "-i", P(v["image"]), "-vf", vf, "-frames:v", str(n),
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", out])
    return dur(out)

def ass_time(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def word_chunks(text, start, d, maxw=5):
    words = text.split(); w = [len(x) + 2 + (5 if x[-1] in ".,:;!?…" else 0) for x in words]
    tot = sum(w) or 1; t = start; out = []; cur = []; cs = start
    for wd, ww in zip(words, w):
        if not cur: cs = t
        cur.append(wd); t += d * ww / tot
        if len(cur) >= maxw or wd[-1] in ".,:;!?…": out.append((cs, t, " ".join(cur))); cur = []
    if cur: out.append((cs, t, " ".join(cur)))
    return out

def main():
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    secs = spec["sections"]; pieces = []; t0 = 0.0; subs = []; chapters = []; voices = []
    for si, s in enumerate(secs):
        vd = dur(s["voice"]); sd = vd + 0.7
        voices.append((s["voice"], t0 + 0.25))
        subs += word_chunks(s.get("text", ""), t0 + 0.25, vd)
        if s.get("chapter"): chapters.append((t0, s["chapter"]))
        # plans enchaînés jusqu'à couvrir la section, le dernier est coupé à la bonne durée
        made = []
        for vi, v in enumerate(s["visuals"]):
            p = f"{TMP}/s{si:02d}_v{vi:02d}.mp4"; made.append((p, piece(v, vi, p)))
        acc = 0.0; k = 0
        while acc < sd - 0.01:
            p, pd = made[k % len(made)]; take = min(pd, sd - acc)
            pieces.append((p, take)); acc += take; k += 1
        t0 += sd
    total = t0 + 3.5  # carte de fin
    # liste de concaténation
    lst = f"{TMP}/list.txt"
    with open(lst, "w") as f:
        for p, take in pieces: f.write(f"file '{p}'\noutpoint {take:.3f}\n")
    # carte de fin
    endp = f"{TMP}/end.mp4"; ot = esc(spec.get("outro", "Abonne-toi pour la suite"))
    run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x170a33:s={W}x{H}:r={FPS}:d=3.5", "-vf",
         f"drawtext=fontfile={FB}:text='GTASTUCE VICE':fontsize=110:fontcolor=white:x=(w-tw)/2:y=330,"
         f"drawtext=fontfile={FB}:text='gtastucevice.fr':fontsize=90:fontcolor=0xFFD23F:x=(w-tw)/2:y=480,"
         f"drawtext=fontfile={FI}:text='{ot}':fontsize=54:fontcolor=white:x=(w-tw)/2:y=640",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", endp])
    with open(lst, "a") as f: f.write(f"file '{endp}'\n")
    # sous-titres + chapitres + gros titre (ASS)
    ass = f"{TMP}/subs.ass"
    with open(ass, "w", encoding="utf-8") as f:
        f.write(f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\n\n[V4+ Styles]\n"
                "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
                "Style: Sub,Archivo Black,62,&H00FFFFFF,&H00FFFFFF,&H00160416,&H80000000,0,0,0,0,100,100,0,0,1,6,2,2,80,80,70,1\n"
                "Style: Chap,Archivo Black,54,&H003FD2FF,&H00FFFFFF,&H00160416,&HB0160A17,0,0,0,0,100,100,0,0,3,14,0,7,60,60,60,1\n"
                "Style: Title,Archivo Black,120,&H00FFFFFF,&H00FFFFFF,&H00160416,&H80000000,0,0,0,0,100,100,0,0,1,9,3,5,80,80,0,1\n\n"
                "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
        if spec.get("title"):
            tl = "\\N".join(spec["title"]).upper()
            f.write(f"Dialogue: 1,{ass_time(0.1)},{ass_time(4.0)},Title,,0,0,0,,{{\\fad(250,300)}}{tl}\n")
        for a, b, txt in subs:
            if spec.get("title") and b < 4.0: continue  # un seul texte à la fois pendant le titre
            f.write(f"Dialogue: 0,{ass_time(a)},{ass_time(b + 0.05)},Sub,,0,0,0,,{txt.upper()}\n")
        for a, ch in chapters:
            f.write(f"Dialogue: 1,{ass_time(a + 0.2)},{ass_time(a + 3.7)},Chap,,0,0,0,,{{\\fad(200,300)}}{ch.upper()}\n")
    # son : voix posées à leur place + musique douce en boucle
    ins = []; flt = []
    for i, (vp, at) in enumerate(voices):
        ins += ["-i", vp]; flt.append(f"[{i}:a]aresample=48000,adelay={int(at*1000)}|{int(at*1000)}[v{i}]")
    mix = "".join(f"[v{i}]" for i in range(len(voices))) + f"amix=inputs={len(voices)}:normalize=0[vo]"
    if spec.get("music") and os.path.exists(spec["music"]):
        ins += ["-stream_loop", "-1", "-i", spec["music"]]; mi = len(voices)
        flt.append(mix); flt.append(f"[{mi}:a]aresample=48000,volume=0.10,atrim=0:{total:.2f},afade=t=out:st={total-2.5:.2f}:d=2.5[mu]")
        flt.append("[vo][mu]amix=inputs=2:normalize=0,alimiter=limit=0.95[a]")
    else:
        flt.append(mix.replace("[vo]", "[a]"))
    wav = f"{TMP}/audio.wav"
    run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(flt), "-map", "[a]", "-t", f"{total:.2f}", wav])
    os.makedirs(os.path.join(ROOT, "assets", "videos"), exist_ok=True)
    out = os.path.join(ROOT, "assets", "videos", spec["slug"] + ".mp4")
    fontsdir = os.path.join(HERE, "fonts")
    vb = int(min(3500, (85e6 * 8 / total - 170e3) / 1000))
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", wav,
         "-vf", f"subtitles={ass}:fontsdir={fontsdir},scale=1280:720:flags=lanczos", "-map", "0:v", "-map", "1:a", "-t", f"{total:.2f}",
         # fichier final en 720p et plafonné à ~85 Mo (limite de 100 Mo par fichier sur GitHub)
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-maxrate", f"{vb}k", "-bufsize", f"{2*vb}k",
         "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", out])
    run(["ffmpeg", "-v", "error", "-y", "-ss", "1.5", "-i", out, "-frames:v", "1", "-q:v", "3", out[:-4] + ".jpg"])
    print(f"OK {out} ({total:.1f} s, {os.path.getsize(out)/1e6:.1f} Mo)")
    # chapitres YouTube à copier dans la description (00:00 obligatoire en premier)
    print("CHAPITRES"); print("00:00 Intro")
    for a_, ch in chapters:
        if a_ >= 1: print(f"{int(a_ // 60):02d}:{int(a_ % 60):02d} {ch}")

if __name__ == "__main__": main()
