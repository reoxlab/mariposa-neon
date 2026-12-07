"""Renderiza el vídeo vertical y sintetiza su música sin abrir ventanas."""

import io
import random
import subprocess
import tempfile
import tokenize
import wave
from functools import lru_cache
from keyword import iskeyword
from math import dist, pi, sin
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from butterfly import N, S, Tortuga, VUELTA, muestras, radio

RAIZ = Path(__file__).resolve().parent
VIDEO = RAIZ / "video/mariposa-neon-9x16.mp4"
ANCHO, ALTO, FPS, DURACION = 1080, 1920, 30, 45
ORO = "#f7ca77"
BLANCO = "#f1ede8"
GRIS = "#b8b8c6"
CENTRO = (540, 1030)


def medidas(puntos):
    """Devuelve extensión, residuos y radios para las muestras en orden.

    La extensión y los residuos se expresan en unidades de S. Se comparan
    los N + 1 pares de muestras reflejadas, incluidos los extremos.
    """
    inversos = puntos[::-1]
    return {
        "x": max(abs(x) for x, _ in puntos) / S,
        "y": max(abs(y) for _, y in puntos) / S,
        "cierre": dist(puntos[0], puntos[-1]) / S,
        "simetria": max(dist((-x, y), p) for (x, y), p in zip(puntos, inversos)) / S,
        "r0": radio(0),
        "rf": radio(VUELTA),
    }


@lru_cache
def fuente(tamano, familia="Sans"):
    """Carga la fuente DejaVu de familia indicada y tamaño en píxeles."""
    ruta = Path("/usr/share/fonts/truetype/dejavu")
    return ImageFont.truetype(str(ruta / f"DejaVu{familia}.ttf"), tamano)


def base():
    """Devuelve el fondo RGBA con estrellas reproducibles y el logo v2."""
    imagen = Image.new("RGBA", (ANCHO, ALTO), "#030306")
    lienzo = ImageDraw.Draw(imagen)
    azar = random.Random(42)
    for _ in range(275):
        x, y = azar.randrange(ANCHO), azar.randrange(ALTO)
        luz = azar.randrange(44, 120)
        d = azar.choice((0, 1, 1, 2))
        lienzo.ellipse((x, y, x+d, y+d), fill=(luz, luz, luz+14))
    lienzo.rounded_rectangle((319, 103, 761, 207), 52, "#19141d", "#80623c", 2)
    with Image.open(RAIZ / "assets/logo-v2.png") as archivo:
        margen = archivo.width // 7
        area = archivo.crop((margen, margen, archivo.width-margen, archivo.height-margen))
        logo = area.resize((82, 82), Image.Resampling.LANCZOS).convert("RGBA")
    mascara = Image.new("L", logo.size)
    ImageDraw.Draw(mascara).ellipse((0, 0, 81, 81), fill=255)
    imagen.paste(logo, (332, 114), mascara)
    lienzo.text((439, 155), "REOX LAB", font=fuente(38, "Sans-Bold"), fill=ORO, anchor="lm")
    lienzo.text((540, 1785), "Simulado con Python", font=fuente(31), fill=GRIS, anchor="mm")
    return imagen


def formato(valor, decimales=3):
    """Devuelve valor con decimales fijos y coma como separador decimal."""
    return f"{valor:.{decimales}f}".replace(".", ",")


def residuo(valor):
    """Expresa un residuo en notación científica con exponente en superíndice."""
    mantisa, exponente = f"{valor:.2e}".split("e")
    elevado = str(int(exponente)).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"))
    return f"{mantisa.replace('.', ',')} × 10{elevado}"


def encabezado(imagen, titulo, subtitulo):
    """Escribe título y subtítulo centrados sobre imagen. Devuelve None."""
    lienzo = ImageDraw.Draw(imagen)
    lienzo.text((540, 306), titulo, font=fuente(67, "Sans-Bold"), fill=BLANCO, anchor="mm")
    lienzo.text((540, 390), subtitulo, font=fuente(34), fill=ORO, anchor="mm")


def panel_codigo(fondo, codigo):
    """Devuelve el fondo del panel y la tira RGBA con todas las líneas.

    codigo contiene el texto fuente completo. La cinta incluye las líneas
    en blanco y se recorta al desplazarla durante los primeros 12 segundos.
    """
    imagen = fondo.copy()
    encabezado(imagen, "Mariposa de neón", "Curva de Temple Fay")
    lienzo = ImageDraw.Draw(imagen)
    lienzo.rounded_rectangle((43, 480, 1037, 1583), 24, "#0e1019", "#3b3748", 2)
    lienzo.line((44, 552, 1036, 552), fill="#3b3748", width=2)
    lienzo.text((72, 517), "butterfly.py", font=fuente(29, "SansMono-Bold"), fill=BLANCO, anchor="lm")
    lienzo.text((72, 1643), "Muhammad Anees · el pie dice «30 líneas»", font=fuente(28), fill=GRIS, anchor="lm")
    lienzo.text((72, 1693), "El editor muestra 31, incluidas 6 en blanco", font=fuente(28), fill=GRIS, anchor="lm")
    lineas = codigo.splitlines()
    tipo = fuente(23, "SansMono")
    while any(tipo.getlength(linea) > 899 for linea in lineas):
        tipo = fuente(tipo.size - 1, "SansMono")
    cinta = Image.new("RGBA", (959, 37 * len(lineas)), "#0e1019")
    trazo = ImageDraw.Draw(cinta)
    paleta = {tokenize.COMMENT: "#a1a9bb", tokenize.STRING: "#a4e2bc",
              tokenize.NUMBER: "#f7ca77", tokenize.OP: "#bbb9eb"}
    for i, linea in enumerate(lineas):
        trazo.text((35, 37*i+18), str(i+1), font=tipo, fill="#a1a9bb", anchor="rm")
        trazo.text((58, 37*i+18), linea, font=tipo, fill=BLANCO, anchor="lm")
    for token in tokenize.generate_tokens(io.StringIO(codigo).readline):
        color = "#fbadcb" if iskeyword(token.string) else paleta.get(token.type)
        if color:
            for fila, fragmento in enumerate(token.string.splitlines(), token.start[0]-1):
                columna = token.start[1] if fila == token.start[0]-1 else 0
                trazo.text((58 + tipo.getlength("M"*columna), 37*fila+18),
                           fragmento, font=tipo, fill=color, anchor="lm")
    return imagen, cinta


def panel_trazo(fondo):
    """Devuelve el fondo del trazado con la fórmula y el eje y."""
    imagen = fondo.copy()
    encabezado(imagen, "Mariposa de neón", "Curva de Temple Fay")
    lienzo = ImageDraw.Draw(imagen)
    partes = ("r = e", "cos θ", " − 2·cos(4θ) − sen⁵(θ/12)")
    letras = (fuente(38), fuente(25), fuente(38))
    anchos = [letra.getlength(parte) for letra, parte in zip(letras, partes)]
    x = (ANCHO - sum(anchos)) / 2
    for parte, letra, ancho, y in zip(partes, letras, anchos, (508, 490, 508)):
        lienzo.text((x, y), parte, font=letra, fill=BLANCO, anchor="ls")
        x += ancho
    for y in range(567, 1415, 19):
        lienzo.line((540, y, 540, y+7), fill="#444151", width=2)
    lienzo.text((554, 568), "y", font=fuente(27), fill=GRIS, anchor="lm")
    return imagen


def anotar(imagen, pixeles, segundo):
    """Marca el intervalo seleccionado por segundo y los cinco hitos.

    pixeles es la malla proyectada. Los límites de cada intervalo se
    indican como múltiplos de π y corresponden a las muestras resaltadas.
    Devuelve None.
    """
    regiones = (
        ("Ala superior derecha", ((0, 50),), 28),
        ("Ala superior izquierda", ((1350, 1400),), 1372),
        ("Ala inferior derecha", ((70, 103),), 87),
        ("Ala inferior izquierda", ((1297, 1330),), 1313),
        ("Lóbulo central", ((567, 600), (800, 833)), 583),
    )
    activo = min(int((segundo-29) / 1.4), 4)
    nombre, intervalos, _ = regiones[activo]
    lienzo = ImageDraw.Draw(imagen)
    for a, b in intervalos:
        lienzo.line(pixeles[a:b+1], fill=BLANCO, width=5)
    for i, (_, _, j) in enumerate(regiones):
        x, y = pixeles[j]
        color = ORO if i == activo else BLANCO
        lienzo.ellipse((x-17, y-17, x+17, y+17), fill="#0d0c13", outline=color, width=2)
        lienzo.text((x, y), str(i+1), font=fuente(19, "Sans-Bold"), fill=color, anchor="mm")
    limites = " ∪ ".join(f"[{formato(12*a/N)}π, {formato(12*b/N)}π]" for a, b in intervalos)
    lienzo.text((540, 1480), f"{activo+1}  {nombre}", font=fuente(46, "Sans-Bold"), fill=ORO, anchor="mm")
    lienzo.text((540, 1550), f"θ ∈ {limites}", font=fuente(31), fill=BLANCO, anchor="mm")


def veredicto(imagen, datos, lineas):
    """Escribe el resultado de datos y el conteo de líneas. Devuelve None."""
    lienzo = ImageDraw.Draw(imagen)
    lienzo.rounded_rectangle((55, 1180, 1025, 1725), 25, "#11101a", "#504055", 2)
    filas = (
        ("Curva cerrada", f"Distancia entre extremos de {residuo(datos['cierre'])} S"),
        ("Simetría respecto al eje y", f"Residuo máximo de {residuo(datos['simetria'])} S"),
        ("Envergadura desde el eje", f"máx |x| = {formato(datos['x'])} S    máx |y| = {formato(datos['y'])} S"),
    )
    for i, (titulo, detalle) in enumerate(filas):
        y = 1210 + 136*i
        lienzo.text((86, y), titulo, font=fuente(35, "Sans-Bold"), fill=ORO)
        lienzo.text((86, y+49), detalle, font=fuente(30), fill=BLANCO)
    radios = f"r(0) = {formato(datos['r0'], 6)}    r(12π) = {formato(datos['rf'], 6)}"
    lienzo.text((86, 1315), radios, font=fuente(24), fill=GRIS)
    lienzo.line((86, 1615, 994, 1615), fill="#504055", width=2)
    lienzo.text((86, 1650), f"butterfly.py · {lineas} líneas", font=fuente(33), fill=BLANCO)


def onda(lienzo):
    """Dibuja la senoide dorada v6 sobre lienzo PIL. Devuelve None."""
    puntos = [(x, 772 - 70 * sin(2*pi*(x-325)/215)) for x in range(325, 756)]
    lienzo.line(puntos, fill="#422b17", width=17)
    lienzo.line(puntos, fill=ORO, width=7)


def tarjeta(fondo):
    """Devuelve la tarjeta de suscripción con la onda dibujada por código."""
    imagen = fondo.copy()
    lienzo = ImageDraw.Draw(imagen)
    lienzo.rounded_rectangle((73, 606, 1007, 1357), 43, "#10101a", "#80623c", 2)
    onda(lienzo)
    for y, mensaje, letra, color in (
        (948, "Ciencia y tecnología", fuente(57, "Sans-Bold"), BLANCO),
        (1022, "sin humo", fuente(57, "Sans-Bold"), BLANCO),
        (1150, "Suscríbete", fuente(38, "Sans-Bold"), ORO),
        (1224, "@reoxlab", fuente(39), GRIS),
    ):
        lienzo.text((540, y), mensaje, font=letra, fill=color, anchor="mm")
    return imagen


def musica(ruta):
    """Genera en ruta un WAV estéreo de 45 s a 48 kHz. Devuelve None.

    Se suman osciladores sinusoidales afinados en temperamento igual. Las
    envolventes de notas y los fundidos limitan discontinuidades audibles.
    """
    tasa = 48000
    mezcla = np.zeros((DURACION*tasa, 2))
    acordes = ((45, 52, 55, 60), (41, 48, 55, 57), (48, 55, 59, 64), (43, 50, 57, 62))
    for i in range(100):
        acorde = acordes[(i//8) % len(acordes)]
        inicio = int(i * .45 * tasa)
        nota = acorde[(0, 2, 1, 3, 0, 1, 2, 3)[i % 8]] + 12
        t = np.arange(min(int(1.6*tasa), len(mezcla)-inicio)) / tasa
        fase = 2*pi*440*2**((nota-69)/12)*t
        pulso = (1-np.exp(-50*t)) * np.exp(-3*t) * np.minimum(1, (1.6-t)*10)
        senal = (.14*np.sin(fase) + .032*np.sin(2*fase) + .012*np.sin(3*fase)) * pulso
        panorama = (.75, .51) if i % 2 == 0 else (.51, .75)
        mezcla[inicio:inicio+len(t)] += senal[:, None] * panorama
        if i % 8 == 0:
            t = np.arange(min(int(4.1*tasa), len(mezcla)-inicio)) / tasa
            fundido = np.minimum(1, t/.6) * np.minimum(1, (4.1-t)/.7)
            pad = sum(np.sin(2*pi*440*2**((n-69)/12)*t) for n in acorde)
            mezcla[inicio:inicio+len(t)] += (.026*fundido*pad)[:, None]
    mezcla[:tasa] *= np.linspace(0, 1, tasa)[:, None]
    mezcla[-tasa:] *= np.linspace(1, 0, tasa)[:, None]
    with wave.open(str(ruta), "wb") as archivo:
        archivo.setparams((2, 2, tasa, 0, "NONE", "not compressed"))
        archivo.writeframes(np.rint(32767 * mezcla).astype("<i2").tobytes())


def cuadros():
    """Genera 1350 imágenes RGB, ordenadas a 30 cuadros por segundo."""
    fondo = base()
    codigo = (RAIZ / "butterfly.py").read_text(encoding="utf-8")
    panel, cinta = panel_codigo(fondo, codigo)
    trazo = panel_trazo(fondo)
    final = tarjeta(fondo).convert("RGB")
    puntos = muestras()
    datos = medidas(puntos)
    escala = 462 / (datos["x"] * S)
    pixeles = [(CENTRO[0]+x*escala, CENTRO[1]-y*escala) for x, y in puntos]
    capa = Image.new("RGBA", fondo.size)
    tortuga = Tortuga(ImageDraw.Draw(capa), CENTRO, pixeles[0])
    previo = -1
    ultimo = None
    resultado = None
    for f in range(DURACION * FPS):
        segundo = f / FPS
        if f < 12*FPS:
            imagen = panel.copy()
            avance = min(1, max(0, (f-15)/(12*FPS-36)))
            desplazamiento = round(avance * (cinta.height - 999))
            imagen.paste(cinta.crop((0, desplazamiento, cinta.width, desplazamiento+999)), (60, 565))
        elif f >= 42*FPS:
            yield final
            continue
        else:
            i = min(N, (f-12*FPS)*N // (17*FPS-19))
            for paso in range(previo+1, i+1):
                tortuga.avanzar(paso, pixeles[paso])
            if i != previo:
                brillo = capa.resize((270, 480), Image.Resampling.BILINEAR).filter(
                    ImageFilter.GaussianBlur(1.4)).resize(fondo.size, Image.Resampling.BILINEAR)
                ultimo = Image.alpha_composite(Image.alpha_composite(trazo, brillo), capa)
            previo = i
            imagen = ultimo.copy()
            if segundo < 29:
                lienzo = ImageDraw.Draw(imagen)
                lienzo.text((540, 1498), f"{i}/{N}", font=fuente(69, "SansMono-Bold"), fill=ORO, anchor="mm")
                lienzo.rounded_rectangle((170, 1595, 910, 1603), 4, "#383042")
                if i:
                    lienzo.rounded_rectangle((170, 1595, 170+740*i/N, 1603), 4, ORO)
            elif segundo < 36:
                anotar(imagen, pixeles, segundo)
            else:
                if resultado is None:
                    resultado = trazo.copy()
                    recorte = ultimo.crop((63, 526, 1017, 1340))
                    reducido = recorte.resize((756, 645), Image.Resampling.LANCZOS)
                    ImageDraw.Draw(resultado).rectangle((0, 550, ANCHO, 1420), fill="#030306")
                    resultado.paste(reducido, (162, 527))
                    veredicto(resultado, datos, len(codigo.splitlines()))
                    resultado = resultado.convert("RGB")
                yield resultado
                continue
        yield imagen.convert("RGB")


def renderizar():
    """Codifica cuadros y música con FFmpeg. Devuelve la ruta del MP4.

    El archivo provisional se crea junto al destino y se reemplaza el
    destino tras una codificación completa.
    """
    VIDEO.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=VIDEO.parent) as temporal:
        audio = Path(temporal) / "musica.wav"
        salida = Path(temporal) / VIDEO.name
        musica(audio)
        comando = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{ANCHO}x{ALTO}",
            "-framerate", str(FPS), "-i", "pipe:0", "-i", str(audio),
            "-c:v", "libx264", "-threads", "6", "-preset", "veryfast", "-crf", "19",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
            str(salida),
        ]
        with subprocess.Popen(comando, stdin=subprocess.PIPE) as ffmpeg:
            for imagen in cuadros():
                ffmpeg.stdin.write(imagen.tobytes())
            ffmpeg.stdin.close()
            if ffmpeg.wait():
                raise RuntimeError("FFmpeg no terminó la codificación")
        salida.replace(VIDEO)
    return VIDEO


if __name__ == "__main__":
    print(renderizar())
