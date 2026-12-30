"""Fabrique assets/carte-tuiles/ et assets/carte-leonida-hd.webp depuis la carte à imprimer de Rockstar.
Usage : python3 outils/carte_tuiles.py Leonida_Map_Poster_Printable.jpg <dossier models de Real-ESRGAN ncnn>
Carte : media-rockstargames-com.akamaized.net/VI/downloads/artwork_wallpapers/Leonida_Map_Poster_Printable.zip
Modèle : github.com/xinntao/Real-ESRGAN, version v0.2.5.0 (realesrgan-ncnn-vulkan ubuntu). pip install ncnn opencv-python pillow. Environ 3 min.
Le JPG est en CMYK : sans conversion par son profil, les couleurs sortent criardes."""
import io, os, sys
import cv2, ncnn, numpy as np
from PIL import Image, ImageCms
Image.MAX_IMAGE_PIXELS = None
CARTE, MODELES = sys.argv[1:3]
A = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
# poster (px) -> repère du site 1354x1891, calé par SIFT sur assets/carte-leonida-officielle.jpg (écart moyen 0,3 px)
H = np.array([[0.2520612069446543, 1.93359689142032e-05, -50.72534132905221], [-2.5822073998167675e-05, 0.2520794517255049, -49.09109877945925]])
im = Image.open(CARTE)
P = cv2.cvtColor(np.array(ImageCms.profileToProfile(im, ImageCms.ImageCmsProfile(io.BytesIO(im.info["icc_profile"])), ImageCms.createProfile("sRGB"),
                 renderingIntent=1, outputMode="RGB", flags=ImageCms.Flags.BLACKPOINTCOMPENSATION)), cv2.COLOR_RGB2BGR)
cv2.imwrite(f"{A}/carte-leonida-hd.webp", cv2.warpAffine(P, H * 3, (4062, 5673), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE), [cv2.IMWRITE_WEBP_QUALITY, 60])
net = ncnn.Net(); net.opt.num_threads = os.cpu_count()
net.load_param(f"{MODELES}/realesr-animevideov3-x2.param"); net.load_model(f"{MODELES}/realesr-animevideov3-x2.bin")


def x2(c, pad=10):
    h, w = c.shape[:2]
    a = np.ascontiguousarray(cv2.cvtColor(cv2.copyMakeBorder(c, pad, pad, pad, pad, cv2.BORDER_REFLECT_101), 4).astype(np.float32).transpose(2, 0, 1) / 255)
    m = ncnn.Mat(a).clone(); ex = net.create_extractor(); ex.input("data", m); _, o = ex.extract("output")
    o = cv2.cvtColor((np.array(o, copy=True).transpose(1, 2, 0).clip(0, 1) * 255).round().astype(np.uint8), 4)
    return o[pad * 2:pad * 2 + h * 2, pad * 2:pad * 2 + w * 2]


h, w = P.shape[:2]; S, p = 480, 8; O = np.zeros((h * 2, w * 2, 3), np.uint8)
for y in range(0, h, S):
    for x in range(0, w, S):
        y0, x0 = max(0, y - p), max(0, x - p); r = x2(P[y0:y + S + p, x0:x + S + p]); a, b = min(S, h - y) * 2, min(S, w - x) * 2
        O[y * 2:y * 2 + a, x * 2:x * 2 + b] = r[(y - y0) * 2:(y - y0) * 2 + a, (x - x0) * 2:(x - x0) * 2 + b]
K, T = 8, 512; os.makedirs(f"{A}/carte-tuiles", exist_ok=True); M8 = H * [[K / 2, K / 2, K]]
for i in range(22):
    for j in range(30):
        M = M8.copy(); M[:, 2] -= [i * T, j * T]; I = cv2.invertAffineTransform(M); q = I @ np.array([[0, T, 0, T], [0, 0, T, T], [1, 1, 1, 1]])
        u0, v0 = np.maximum(0, np.floor(q.min(1)).astype(int) - 4); u1, v1 = np.ceil(q.max(1)).astype(int) + 4; I[:, 2] -= [u0, v0]
        cv2.imwrite(f"{A}/carte-tuiles/{i}-{j}.webp", cv2.warpAffine(O[v0:v1, u0:u1], I, (min(T, 1354 * K - i * T), min(T, 1891 * K - j * T)),
                    flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE), [cv2.IMWRITE_WEBP_QUALITY, 70])
