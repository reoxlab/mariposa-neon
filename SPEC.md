# SPEC — mariposa-neon v1.0.0

Tu trabajo — CONSTRUIR, no verificar. Eres el equipo que construye la
simulación y el vídeo. La PUBLICACIÓN la hace el agente principal, no
este equipo. Cuando termines, deja el vídeo renderizado, los tests en
verde y el commit con push en la rama dev.

## Origen

Reel de Muhammad Anees (Facebook, reel 2011462836181588, 25 oct 2026,
~13–14 s en bucle, 8,3 mil reacciones, 42 comentarios):
«Made this neon butterfly with just 30 lines of Python» — mariposa de
neón con gráficos turtle y la curva de la mariposa de Temple Fay.
Datos crudos en `~/workspace/reel-2011462836181588-raw.json` (VM).

## Física y matemáticas

Curva de la mariposa de Temple Fay, paramétrica en θ ∈ [0, 12π]:

    r(θ) = e^(cos θ) − 2·cos(4θ) − sen^5(θ/12)
    x = S·r·sen(θ),  y = S·r·cos(θ)

El original usa N = 1400 pasos, S = 60, color arcoíris HSV con el
tono i/N, radios desde el centro cada 7 pasos, un punto cada 7 pasos y
actualización de pantalla cada 20 pasos, con contador i/1400 en vivo.
El código se ve completo y estático en un panel; no se teclea.

Propiedades que el vídeo debe medir y mostrar (calculadas, no
declaradas):
- La curva es cerrada: r(0) = r(12π) = e − 2 ≈ 0,718; el primer punto
  coincide con el último.
- Es simétrica respecto al eje y: x(12π − θ) = −x(θ), y(12π − θ) = y(θ).
- Envergadura: máx |x| y máx |y| en unidades de S, medidos sobre los
  N pasos.
- Dos alas superiores grandes, dos inferiores pequeñas y un lóbulo
  central: el vídeo marca en pantalla dónde está cada una (por el
  intervalo de θ que la dibuja).
- Honestidad sobre el original: el pie dice «30 lines» pero el editor
  numera 31 (6 líneas en blanco); nuestro archivo es `butterfly.py`
  y el vídeo dice su número real de líneas.

## Implementación

- Python + PIL con tortuga virtual (sin ventana Tkinter; Magi
  renderiza sin pantalla), como en curva-dragon (`dragon.py`).
- N = 1400 pasos como el original (el contador i/1400 es parte del
  reel); si el render lo pide, subir la resolución de dibujo por
  segmentos sin cambiar N.
- Colores HSV con tono i/N, saturación 1, valor 1; radios al origen
  cada 7 pasos; punto de tamaño 5 cada 7 pasos.
- Fondo negro con estrellas pequeñas, como el original.
- El logo v2 de Reox Lab (circuito dorado, archivo
  `assets/logo-v2.png` que se copia al repo antes de lanzar) va
  VISIBLE en la pastilla superior durante TODO el vídeo, junto al
  texto «REOX LAB». No basta la pastilla de texto sola ni la onda v6
  de la tarjeta final: el gráfico del logo debe verse en pantalla.
  (Regla de Francisco 2026-12-06 19:40.)
- La onda v6 del símbolo Reox Lab se DIBUJA por código (función
  `onda()`: senoide dorada con PIL), NO se pega como PNG. Solo en la
  tarjeta de suscripción del final.
- Música de fondo sintetizada por osciladores, dedicada al dominio
  público (CC0 1.0), documentada en el README.
- Toda función comentada en español: docstring con qué hace,
  parámetros, qué devuelve y lo no obvio. Sin excepciones.
- Graphify local en `graphify-out/` (ignorado por git) y nota
  Obsidian en `docs/`.

## Vídeo (45 s, 1080×1920, 30 fps, h264 + AAC, con audio real)

- 0–12 s: panel de código con desplazamiento por TODO `butterfly.py`
  (el archivo real, completo, línea por línea).
- Después: la mariposa se dibuja paso a paso llenando el cuadro 9:16,
  con el contador i/N en vivo, la fórmula en pantalla
  (r = e^cos θ − 2·cos 4θ − sen^5(θ/12)) y los colores arcoíris.
- Veredicto con las medidas: curva cerrada, simétrica respecto al eje
  y, envergadura en x e y, y el número real de líneas de `butterfly.py`.
- Crédito «Simulado con Python» visible. Tarjeta de suscripción SOLO
  al final, con la onda v6 y el lema «Ciencia y tecnología sin humo»
  + @reoxlab.
- Todo en español y en sistema métrico.

## Tests (pytest, todos en verde antes de entregar)

- La curva es cerrada: primer punto == último punto (tolerancia 1e-9).
- Simetría respecto al eje y: x(12π − θ) = −x(θ), y(12π − θ) = y(θ)
  para una muestra de θ.
- r(0) = e − 2 con tolerancia 1e-12.
- N = 1400 pasos; todos los puntos dentro de la envergadura medida.
- El tono HSV es monótono creciente con i/N (0 → 1).
- Los radios al origen son exactamente los pasos con i % 7 == 0.
- El vídeo existe, dura 45,0 s y es 1080×1920.

## Entrega

- Commit en dev con mensaje claro + push a origin/dev.
- Vídeo en `video/mariposa-neon-9x16.mp4`.
- No commitear el MP4 si pesa más de ~30 MB: dejarlo fuera del repo
  y avisar su ruta y su md5 en el informe final.
- Informe final: HEAD, tests, md5 del vídeo, medidas (envergadura,
  simetría, líneas de código) y cualquier desviación del SPEC.
