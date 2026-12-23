#!/usr/bin/env python3
"""
foto-laser.py - De una foto a dos archivos para grabar en láser.

  NOMBRE_grabado.png   dibujo a grafito limpio, para "Image Engraving"
  NOMBRE_lineas.svg    capas de Inkscape: corte + contornos 100/80/60/40
                       (cada capa tiene su color; Falcon Design Space
                       separa los vectores por color al importar)

Los dos miden lo mismo en milímetros, así que se alinean centrándolos.

Pasos: ComfyUI (Qwen Image Edit 2511) dibuja -> Upscayl amplía si hace falta
       -> niveles, contraste y nitidez -> PNG y SVG.

Necesita: Python 3 con numpy y pillow, y ssh a la torre con ComfyUI abierto
(comando "3060 comfyui"). Upscayl es opcional.

Ejemplos:
  foto-laser.py foto.jpg
  foto-laser.py foto.jpg --ancho 200 --margen 8
  foto-laser.py foto.jpg --sin-ia                                 # torre apagada
  foto-laser.py --dibujo salida/foto_dibujo.png --contraste 1.5   # sin repetir la IA
"""
import os
import argparse
import json
import random
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
from PIL import Image, ImageOps

PROMPT = (
    "Turn this photo into a highly realistic hand-made graphite pencil drawing on pure white paper. "
    "Keep the exact same subject, face, proportions, pose and framing. "
    "Fine, confident pencil strokes that follow the form, crisp dark outlines, deep black graphite in the "
    "darkest areas, clean white paper in the light areas, few mid greys, strong contrast. "
    "Remove the background completely and leave it as blank white paper. "
    "Black and white only, no colour, no paper texture, no frame, no signature, no text."
)
NEGATIVO = "colour, photo, background, grey wash, blurry, smudged, paper texture, text, signature, border"

# capa: (nombre, color, potencia sugerida)
CORTE = "#ff0000"
CAPAS = [(100, "#000000"), (80, "#0000ff"), (60, "#00a000"), (40, "#ff8000")]


def aviso(texto):
    print(texto, flush=True)


# ---------- ComfyUI ----------

def pedir(url, datos=None, tipo="application/json", espera=60):
    r = urllib.request.Request(url, data=datos, headers={"Content-Type": tipo} if datos else {})
    with urllib.request.urlopen(r, timeout=espera) as f:
        return f.read()


def responde(url):
    try:
        return b'"devices"' in pedir(url + "/api/system_stats", espera=4)
    except (OSError, urllib.error.URLError):
        return False


@contextmanager
def conexion(url, host):
    """Usa la dirección dada, o abre un túnel ssh que se cierra al terminar."""
    if url:
        if not responde(url):
            sys.exit(f"ComfyUI no responde en {url}")
        yield url
        return
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        puerto = s.getsockname()[1]
    tunel = subprocess.Popen(
        ["ssh", "-N", "-o", "ExitOnForwardFailure=yes", "-o", "ConnectTimeout=10",
         "-o", "ServerAliveInterval=20", "-L", f"127.0.0.1:{puerto}:127.0.0.1:8188", host])
    try:
        url = f"http://127.0.0.1:{puerto}"
        for _ in range(20):
            if responde(url):
                break
            if tunel.poll() is not None:
                sys.exit(f"No pude entrar por ssh a {host}. ¿Está encendida?")
            time.sleep(1)
        else:
            sys.exit(f"ComfyUI no responde en {host}. Ábrelo con: 3060 comfyui")
        yield url
    finally:
        tunel.terminate()


def subir(url, im, nombre):
    b = BytesIO()
    im.save(b, "PNG")
    f = uuid.uuid4().hex
    partes = []
    for k, v in (("subfolder", "laser"), ("overwrite", "true")):
        partes.append(f'--{f}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    partes.append(f'--{f}\r\nContent-Disposition: form-data; name="image"; filename="{nombre}"\r\n'
                  "Content-Type: image/png\r\n\r\n".encode() + b.getvalue() + b"\r\n")
    partes.append(f"--{f}--\r\n".encode())
    r = json.loads(pedir(url + "/api/upload/image", b"".join(partes), f"multipart/form-data; boundary={f}"))
    return f"{r['subfolder']}/{r['name']}" if r.get("subfolder") else r["name"]


def flujo(imagen, ancho, alto, prompt, pasos, cfg, semilla):
    def n(clase, **entradas):
        return {"class_type": clase, "inputs": entradas}
    metodo = "index_timestep_zero"
    return {
        "1": n("UnetLoaderGGUF", unet_name="qwen-image-edit-2511-Q8_0.gguf"),
        "2": n("CLIPLoaderGGUF", clip_name="Qwen2.5-VL-7B-Instruct-UD-Q5_K_XL.gguf", type="qwen_image"),
        "3": n("VAELoader", vae_name="qwen_image_vae.safetensors"),
        "4": n("LoadImage", image=imagen),
        "5": n("VAEEncode", pixels=["4", 0], vae=["3", 0]),
        # La foto entra como latente de referencia: no hace falta el archivo mmproj.
        "6": n("TextEncodeQwenImageEditPlus", clip=["2", 0], prompt=prompt),
        "7": n("TextEncodeQwenImageEditPlus", clip=["2", 0], prompt=NEGATIVO),
        "8": n("ReferenceLatent", conditioning=["6", 0], latent=["5", 0]),
        "9": n("ReferenceLatent", conditioning=["7", 0], latent=["5", 0]),
        "10": n("FluxKontextMultiReferenceLatentMethod", conditioning=["8", 0], reference_latents_method=metodo),
        "11": n("FluxKontextMultiReferenceLatentMethod", conditioning=["9", 0], reference_latents_method=metodo),
        "12": n("ModelSamplingAuraFlow", model=["1", 0], shift=3.1),
        "13": n("CFGNorm", model=["12", 0], strength=1.0),
        "14": n("EmptySD3LatentImage", width=ancho, height=alto, batch_size=1),
        "15": n("KSampler", model=["13", 0], positive=["10", 0], negative=["11", 0], latent_image=["14", 0],
                seed=semilla, steps=pasos, cfg=cfg, sampler_name="euler", scheduler="simple", denoise=1.0),
        "16": n("VAEDecode", samples=["15", 0], vae=["3", 0]),
        "17": n("SaveImage", images=["16", 0], filename_prefix="laser/dibujo"),
    }


def fondo_borroso(im):
    """Máscara 0-1 del fondo desenfocado: zonas sin detalle conectadas a la orilla."""
    ch = ImageOps.contain(im, (500, 500), Image.LANCZOS)
    c = np.asarray(ch, np.float32) / 255
    borde = sum(np.hypot(*np.gradient(c[..., i])) for i in range(3))
    nitido = np.pad(suavizar(borde, 1.2) > 0.05, 1)
    libre = ~nitido
    fondo = np.zeros_like(libre)
    fondo[0], fondo[:, 0], fondo[:, -1] = libre[0], libre[:, 0], libre[:, -1]   # no desde abajo: ahí suele estar el cuerpo
    while True:                              # se extiende desde la orilla
        n = fondo.copy()
        n[1:] |= fondo[:-1]
        n[:-1] |= fondo[1:]
        n[:, 1:] |= fondo[:, :-1]
        n[:, :-1] |= fondo[:, 1:]
        n &= libre
        if (n == fondo).all():
            break
        fondo = n
    m = suavizar(fondo[1:-1, 1:-1].astype(np.float32), 1.5)
    m = np.clip(m * 4, 0, 1)                 # se acerca un poco al borde del sujeto
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize(im.size, Image.BICUBIC), np.float32) / 255


def dibujar_sin_ia(im, quitar_fondo):
    """Lápiz aproximado con filtros. Sirve de respaldo; el bueno sale de ComfyUI."""
    im = ImageOps.contain(im, (1600, 1600), Image.LANCZOS)
    f = np.asarray(ImageOps.autocontrast(im.convert("L"), cutoff=1), np.float32) / 255
    s = max(f.shape) / 1000
    # Trazo: qué tan oscuro es cada punto frente a su alrededor, en dos escalas.
    trazo = np.minimum(f / (suavizar(f, 3 * s) + 0.04), f / (suavizar(f, 12 * s) + 0.04))
    sombra = np.clip(suavizar(f, 1.5 * s) / 0.45, 0, 1) ** 0.5
    d = np.clip(trazo * 1.08 * (0.45 + 0.55 * sombra), 0, 1)
    if quitar_fondo:
        d = d + (1 - d) * fondo_borroso(im)
    return Image.fromarray((d * 255).astype(np.uint8)).convert("RGB")


def dibujar(a, foto):
    """Manda la foto a ComfyUI y devuelve el dibujo."""
    escala = (a.megapixeles * 1e6 / (foto.width * foto.height)) ** 0.5
    w, h = (max(256, round(v * escala / 16) * 16) for v in foto.size)
    foto = ImageOps.fit(foto, (w, h), Image.LANCZOS)
    semilla = a.semilla if a.semilla is not None else random.randrange(2 ** 32)
    prompt = PROMPT + (" " + a.extra if a.extra else "")
    with conexion(a.comfy, a.host) as url:
        nombre = subir(url, foto, f"{uuid.uuid4().hex[:12]}.png")
        cuerpo = json.dumps({"prompt": flujo(nombre, w, h, prompt, a.pasos, a.cfg, semilla)}).encode()
        try:
            pid = json.loads(pedir(url + "/api/prompt", cuerpo))["prompt_id"]
        except urllib.error.HTTPError as e:
            sys.exit("ComfyUI rechazó el flujo: " + e.read().decode()[:1500])
        aviso(f"Dibujando en ComfyUI: {w}x{h}, {a.pasos} pasos, semilla {semilla}")
        t0, fallos = time.time(), 0
        while True:
            time.sleep(3)
            try:
                hist = json.loads(pedir(f"{url}/api/history/{pid}")).get(pid)
                fallos = 0
            except (OSError, urllib.error.URLError):
                fallos += 1
                if fallos > 5:
                    sys.exit("Se perdió la conexión con ComfyUI a medio dibujo. Revisa la torre con: "
                             "3060 ssh nvidia-smi")
                continue
            if hist and hist["status"].get("status_str") == "error":
                error = [m[1].get("exception_message") for m in hist["status"]["messages"] if m[0] == "execution_error"]
                sys.exit(f"Falló en ComfyUI: {error}")
            if hist and hist.get("outputs"):
                break
            if time.time() - t0 > a.espera * 60:
                sys.exit(f"ComfyUI tardó más de {a.espera} min. Sigue trabajando allá; revisa su cola.")
        img = hist["outputs"]["17"]["images"][0]
        q = urllib.parse.urlencode({k: img[k] for k in ("filename", "subfolder", "type")})
        aviso(f"Dibujo listo en {time.time() - t0:.0f} s")
        return Image.open(BytesIO(pedir(f"{url}/api/view?{q}"))).convert("RGB")


# ---------- Imagen ----------

def abrir(ruta):
    im = ImageOps.exif_transpose(Image.open(ruta)).convert("RGBA")
    return Image.alpha_composite(Image.new("RGBA", im.size, "white"), im).convert("RGB")


def ampliar(im, ancho_px, usar):
    """Amplía con Upscayl solo si el dibujo es más chico que el grabado."""
    if im.width >= ancho_px or not usar:
        return im
    base = next((p for p in (Path("/snap/upscayl/current/opt/Upscayl/resources"),
                             Path("/opt/Upscayl/resources"),
                             Path("/Applications/Upscayl.app/Contents/Resources")) if p.is_dir()), None)
    if not base:
        aviso("Upscayl no está instalado; amplío de forma normal.")
        return im
    with tempfile.TemporaryDirectory() as t:
        ent, sal = Path(t, "a.png"), Path(t, "b.png")
        im.save(ent)
        aviso("Ampliando con Upscayl…")
        r = subprocess.run([str(base / "bin/upscayl-bin"), "-i", str(ent), "-o", str(sal), "-s", "4",
                            "-m", str(base / "models"), "-n", "upscayl-standard-4x"],
                           capture_output=True, text=True)
        if r.returncode or not sal.exists():
            aviso("Upscayl falló; amplío de forma normal. " + r.stderr.strip()[-200:])
            return im
        return Image.open(sal).convert("RGB")


def suavizar(f, s):
    r = max(1, int(3 * s + 0.5))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2)
    k /= k.sum()
    for eje in (0, 1):
        orden = [(r, r) if e == eje else (0, 0) for e in (0, 1)]
        p = np.pad(f, orden, mode="edge")
        f = sum(c * np.take(p, np.arange(i, i + f.shape[eje]), axis=eje) for i, c in enumerate(k))
    return f


def niveles(f, negro, blanco, gamma, contraste, nitidez):
    """Lo mismo que Niveles + Curvas + Máscara de enfoque en GIMP."""
    lo, hi = np.percentile(f, negro), min(np.percentile(f, 99), 1.0)
    f = np.clip((f - lo) / max(hi - lo, 0.01), 0, 1)
    f = np.clip(f / (blanco / 100), 0, 1) ** gamma
    if contraste != 1:                       # curva en S
        a, b = f ** contraste, (1 - f) ** contraste
        f = a / (a + b)
    f = np.clip(f + nitidez * (f - suavizar(f, 1.3)), 0, 1)
    f[f > 0.96] = 1.0                        # el papel no se quema
    return f


def tramar(f):
    """Floyd-Steinberg a puro blanco y negro."""
    return np.array(Image.fromarray((f * 255).astype(np.uint8)).convert("1").convert("L"))


# ---------- Líneas ----------

def esqueleto(m):
    """Adelgaza a 1 px (Zhang-Suen)."""
    m = np.pad(m, 1).astype(np.uint8)
    while True:
        cambio = False
        for paso in (0, 1):
            p = [np.roll(m, d, (0, 1)) for d in
                 ((1, 0), (1, -1), (0, -1), (-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1))]
            b = sum(p)
            a = sum((p[i] == 0) & (p[(i + 1) % 8] == 1) for i in range(8))
            n, e, s, o = p[0], p[2], p[4], p[6]
            c = (n * e * s == 0) & (e * s * o == 0) if paso == 0 else (n * e * o == 0) & (n * s * o == 0)
            q = (m == 1) & (b >= 2) & (b <= 6) & (a == 1) & c
            if q.any():
                m[q] = 0
                cambio = True
        if not cambio:
            return m[1:-1, 1:-1].astype(bool)


def trazar(esq):
    """Esqueleto -> polilíneas, siguiendo lo más recto posible."""
    pts = {(int(x), int(y)) for y, x in np.argwhere(esq)}
    vec = [(1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, 1), (-1, -1), (1, -1)]

    def vecinos(p):
        return [(p[0] + a, p[1] + b) for a, b in vec if (p[0] + a, p[1] + b) in pts]

    lineas = []
    orden = sorted(pts, key=lambda p: (p[1], p[0]))
    for inicio in [p for p in orden if len(vecinos(p)) == 1] + orden:
        if inicio not in pts:
            continue
        linea = [inicio]
        pts.discard(inicio)
        while v := vecinos(linea[-1]):
            if len(linea) > 1:
                x, y = linea[-1]
                ref = linea[-min(len(linea), 5)]
                v.sort(key=lambda q: -((q[0] - x) * (x - ref[0]) + (q[1] - y) * (y - ref[1])))
            linea.append(v[0])
            pts.discard(v[0])
        lineas.append(linea)
    return lineas


def simplificar(p, tol):
    """Douglas-Peucker."""
    dejar = np.zeros(len(p), bool)
    dejar[[0, -1]] = True
    pila = [(0, len(p) - 1)]
    while pila:
        i, j = pila.pop()
        if j - i < 2:
            continue
        d, q = p[j] - p[i], p[i + 1:j] - p[i]
        largo = np.hypot(*d)
        dist = np.abs(d[0] * q[:, 1] - d[1] * q[:, 0]) / largo if largo else np.hypot(q[:, 0], q[:, 1])
        k = int(dist.argmax())
        if dist[k] > tol:
            k += i + 1
            dejar[k] = True
            pila += [(i, k), (k, j)]
    return p[dejar]


def contornos(f, detalle, px_mm, min_mm):
    """Líneas del dibujo, repartidas en capas según qué tan oscuro es el trazo."""
    s = max(1.0, 0.16 * px_mm)
    fino = suavizar(f, s)
    dog = suavizar(f, s * 2.5) - fino
    marca = dog > max(np.percentile(dog, 100 - detalle), 0.03)
    grupos = {pot: [] for pot, _ in CAPAS}
    todas = []
    for l in trazar(esqueleto(marca)):
        if len(l) < min_mm * px_mm:
            continue
        p = np.array(l, float)
        xy = p.astype(int)
        oscuro = float((1 - fino[xy[:, 1], xy[:, 0]]).mean())
        q = p.copy()                         # quita el escalonado del pixel
        for _ in range(3):
            q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
        todas.append((oscuro, simplificar(q, 0.35)))
    # Reparto por posición: la cuarta parte más oscura va a 100, y así sucesivamente.
    todas.sort(key=lambda t: -t[0])
    for i, (_, p) in enumerate(todas):
        grupos[CAPAS[i * len(CAPAS) // len(todas)][0]].append(p)
    return grupos


def svg(ruta, grupos, w, h, margen, px_mm, corte, radio, titulo):
    """Un solo trazo de color por capa; medidas reales en mm."""
    s = ['<?xml version="1.0" encoding="UTF-8"?>',
         '<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
         f'width="{w:.3f}mm" height="{h:.3f}mm" viewBox="0 0 {w:.3f} {h:.3f}">', f"<title>{escape(titulo)}</title>"]

    def capa(i, nombre, color, cuerpo):
        s.append(f'<g inkscape:groupmode="layer" id="capa{i}" inkscape:label="{nombre}" '
                 f'fill="none" stroke="{color}" stroke-width="0.1" stroke-linecap="round" stroke-linejoin="round">')
        s.extend(cuerpo)
        s.append("</g>")

    # La capa de abajo en Inkscape es la primera: las tenues primero, el corte al final.
    for i, (pot, color) in enumerate(reversed(CAPAS), 1):
        capa(i, f"contorno {pot}", color, [
            '<path style="fill:none;stroke:%s" d="M %s"/>' % (color, " L ".join(
                f"{(x + .5) / px_mm + margen:.2f},{(y + .5) / px_mm + margen:.2f}" for x, y in p))
            for p in grupos[pot]])
    if corte:
        capa(9, "CORTE", CORTE, [f'<rect style="fill:none;stroke:{CORTE}" x="0" y="0" '
                                 f'width="{w:.3f}" height="{h:.3f}" rx="{radio:g}"/>'])
    s.append("</svg>")
    ruta.write_text("\n".join(s), encoding="utf-8")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("foto", nargs="?", help="foto de entrada")
    p.add_argument("--dibujo", help="usa este dibujo ya hecho y se salta la IA")
    p.add_argument("--salida", help="carpeta de salida (por defecto NOMBRE_laser, junto a la imagen)")
    g = p.add_argument_group("medidas (mm)")
    g.add_argument("--ancho", type=float, default=150, help="ancho del dibujo (150)")
    g.add_argument("--margen", type=float, default=5, help="orilla blanca hasta el corte (5)")
    g.add_argument("--intervalo", type=float, default=0.1, help="intervalo de grabado; 0.1 = 254 DPI")
    g.add_argument("--radio", type=float, default=3, help="esquinas redondeadas del corte (3)")
    g.add_argument("--sin-corte", action="store_true")
    g = p.add_argument_group("tono del PNG")
    g.add_argument("--negro", type=float, default=3, help="%% de la imagen que va a negro puro (3)")
    g.add_argument("--blanco", type=float, default=88, help="desde qué claridad %% es papel (88)")
    g.add_argument("--gamma", type=float, default=0.9, help="menos de 1 aclara, más de 1 oscurece (0.9)")
    g.add_argument("--contraste", type=float, default=1.3, help="1 = igual; más alto, menos grises (1.3)")
    g.add_argument("--nitidez", type=float, default=0.7)
    g.add_argument("--tramado", action="store_true", help="PNG en puro blanco y negro (puntos)")
    g.add_argument("--espejo", action="store_true", help="voltea ambos archivos (acrílico por detrás)")
    g = p.add_argument_group("líneas del SVG")
    g.add_argument("--detalle", type=float, default=9, help="%% de la imagen que se vuelve línea (9)")
    g.add_argument("--linea-min", type=float, default=2.5, help="largo mínimo de línea en mm (2.5)")
    g = p.add_argument_group("ComfyUI")
    g.add_argument("--host", default=os.environ.get("FOTO_LASER_HOST", "usuario@equipo-comfyui"))
    g.add_argument("--comfy", help="dirección directa, p. ej. http://127.0.0.1:18189, en vez de ssh")
    g.add_argument("--sin-ia", action="store_true", help="dibuja con filtros, sin ComfyUI (menos realista)")
    g.add_argument("--quitar-fondo", action="store_true", help="con --sin-ia: borra el fondo desenfocado")
    g.add_argument("--extra", help="indicación adicional para el dibujo (mejor en inglés)")
    g.add_argument("--pasos", type=int, default=24)
    g.add_argument("--cfg", type=float, default=3.5)
    g.add_argument("--semilla", type=int, help="repite el mismo dibujo")
    g.add_argument("--megapixeles", type=float, default=1.3)
    g.add_argument("--espera", type=float, default=30, help="minutos máximos (30)")
    g.add_argument("--sin-upscayl", action="store_true")
    a = p.parse_args()
    if bool(a.foto) == bool(a.dibujo):
        p.error("da una foto, o --dibujo con un dibujo ya hecho")
    if min(a.ancho, a.intervalo, a.contraste, a.gamma, a.blanco) <= 0 or a.margen < 0:
        p.error("las medidas y los tonos deben ser mayores que 0")

    entrada = Path(a.foto or a.dibujo).expanduser()
    if not entrada.is_file():
        p.error(f"no existe {entrada}")
    nombre = entrada.stem.removesuffix("_dibujo") if a.dibujo else entrada.stem
    if a.salida:
        out = Path(a.salida).expanduser()
    else:
        out = entrada.parent if a.dibujo else entrada.parent / f"{nombre}_laser"
    out.mkdir(parents=True, exist_ok=True)

    im = abrir(entrada)
    if a.foto:
        im = dibujar_sin_ia(im, a.quitar_fondo) if a.sin_ia else dibujar(a, im)
        im.save(out / f"{nombre}_dibujo.png")

    px_mm = 1 / a.intervalo
    w = round(a.ancho * px_mm)
    im = ampliar(im, w, not a.sin_upscayl)
    h = round(im.height * w / im.width)
    im = im.convert("L").resize((w, h), Image.LANCZOS)
    if a.espejo:
        im = ImageOps.mirror(im)
    f = niveles(np.asarray(im, np.float32) / 255, a.negro, a.blanco, a.gamma, a.contraste, a.nitidez)

    # El PNG lleva el mismo margen que el corte: ambos archivos miden igual.
    m = round(a.margen * px_mm)
    hoja = np.pad(f, m, constant_values=1.0)
    px = tramar(hoja) if a.tramado else (hoja * 255).round().astype(np.uint8)
    png, vec = out / f"{nombre}_grabado.png", out / f"{nombre}_lineas.svg"
    Image.fromarray(px).save(png, dpi=(25.4 / a.intervalo,) * 2)

    grupos = contornos(f, a.detalle, px_mm, a.linea_min)
    mw, mh = hoja.shape[1] / px_mm, hoja.shape[0] / px_mm
    svg(vec, grupos, mw, mh, m / px_mm, px_mm, not a.sin_corte, a.radio, nombre)

    aviso(f"Tamaño: {mw:.1f} x {mh:.1f} mm, {25.4 / a.intervalo:.0f} DPI")
    aviso(f"Papel sin quemar: {100 * (px == 255).mean():.0f} %, negro pleno: {100 * (px < 26).mean():.0f} %")
    aviso("Líneas por capa: " + ", ".join(f"{k}: {len(v)}" for k, v in grupos.items()))
    aviso(f"PNG  {png}\nSVG  {vec}")


if __name__ == "__main__":
    main()
