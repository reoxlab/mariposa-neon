# SPEC — mariposa-neon v1.1.1 (RE-RENDER, esqueleto maestro)

## Contexto

Re-render de `mariposa-neon` v1.0.1 a v1.1.1. La v1.0.1 NO cumple el
esqueleto maestro (guía de marca §2.3), verificado por mí en los
fotogramas de `mariposa-neon-v101-9x16.mp4` (md5
3af1cbf2eecb1898b5e3bb479d52d46d, 1080×1920, 30 fps, 45,0 s, h264 +
AAC):
- Abre con 12 s de panel de código pasivo (`butterfly.py`
  desplazándose, 0–12 s): el esqueleto exige cero código al inicio
  y el fenómeno ya en movimiento desde el fotograma 0.
- «Simulado con Python» va en el pie (y≈1870, bajo la UI de las
  apps) en vez de en la pastilla bajo la cabecera.
- No hay veredicto 36–42 s: el parche v1.0.1 quitó la tarjeta de
  veredicto y a t=39 solo queda la mariposa completa con aire
  vacío debajo.
- La tarjeta final es una caja carbón sobre fondo negro, sin fondo
  vino a pantalla completa, con «Suscríbete» sin ¡! y @reoxlab en
  blanco (no dorado).
- Conforme: logo v2 circuito dorado SÍ visible en cabecera junto a
  «REOX LAB» desde t=0; fórmula visible; contador i/1400 en vivo;
  sin leyenda de crédito al autor original (la v1.0.1 ya quitó
  «Muhammad Anees» y «30 líneas»); música sintetizada propia CC0.
Los números medidos y la matemática de Temple Fay NO cambian. El
texto de publicación se conserva tal cual (sin #cfd: no es vídeo
de fluidos; sin leyenda de crédito al autor original).
**Agendada mié 27 ene 2027 19:00 CST en las 5 redes.**

Repo: `/home/rixuko/mariposa-neon` (rama `dev`, remoto `origin` Gitea
`fpena/mariposa-neon`). Entorno Skynet: venv
`/home/rixuko/venvs/reoxlab-render` (Python + PIL). Música CC0:
sintetizada propia, ya en el repo — conservarla y verificar que
sigue siendo CC0 (documentada en el README). Logo v2:
`/home/rixuko/logo-v2.png` (verificado en Skynet; si no existe,
buscar el gráfico del logo v2 circuito dorado en el repo o en
`/home/rixuko/` y reportar la ruta usada).

## Matemática (curva de Temple Fay) — NO cambia

- r(θ) = e^cos θ − 2·cos(4θ) − sen^5(θ/12), con θ de 0 a 12π en
  N = 1400 pasos; x = S·r·sen(θ), y = S·r·cos(θ), S = 60.
- Cada paso lleva su color del arcoíris (tono HSV i/N) y un radio
  al centro cada 7 pasos; un punto cada 7 pasos.
- La curva se cierra sobre sí misma: distancia entre extremos de
  1,06 × 10⁻¹⁵ S, con r(0) = r(12π) = 0,718282.
- Simétrica respecto al eje y (residuo máximo de 5,78 × 10⁻¹⁴ S).
- Envergadura máxima |x| = 2,904 S y máxima |y| = 3,130 S.
- Dos alas superiores grandes, dos inferiores pequeñas y un lóbulo
  central.
- Herramienta: Python. Una sola fórmula en pantalla.

## Implementación en Python — NO cambia

- Python + PIL con tortuga virtual (sin ventana Tkinter; el render
  es sin pantalla), como en curva-dragon.
- Estructura: `butterfly.py` (curva + tortuga virtual), `render.py`
  (vídeo), `tests/` (pytest), `docs/`, `README.md`.
- TODA función nueva o tocada lleva comentario/docstring en
  español (qué hace, parámetros, qué devuelve, lo no obvio).
  Sin excepciones.
- La onda v6 del símbolo Reox Lab se DIBUJA por código (función
  senoide dorada con PIL), NO se pega como PNG. Solo en la tarjeta
  de suscripción del final.

## Entrega

- Vídeo: `video/mariposa-neon-9x16-v111.mp4`, **45,0 s exactos**,
  1080×1920, 30 fps, h264, **con pista de audio real** (música
  CC0 propia, sin voz genérica, sin narración).
- Español en pantalla, coma decimal, **una cifra por plano**.
- Sin leyenda de crédito al autor original en el vídeo ni en el
  texto (tampoco «Muhammad Anees», «30 líneas», «31 líneas» ni
  «55 líneas»).
- Tests en verde (pytest del proyecto).
- Commit en `dev` + push a `origin/dev`. Informe con HEAD, tests,
  md5 del vídeo y números medidos.

## Esqueleto maestro (45 s, guía §2.3)

Capas fijas: logo v2 (gráfico circuito dorado, no solo texto) en
cabecera desde el fotograma 0 junto a `REOX LAB`; pastilla
«Simulado con Python» bajo la cabecera (y ≈ 130–200, NUNCA en el
pie); simulación a cuadro completo 9:16, la mariposa GRANDE en
pantalla; música CC0; zonas seguras libres; marca Reox Lab:
Vino #80001E, Dorado #CCA757, Carbón #131315, Montserrat
(DejaVu Sans solo para glifos que Montserrat no trae).

1. **0–3 s — Gancho:** la mariposa YA dibujándose en movimiento
   desde el fotograma 0 (los primeros pasos arcoíris con sus
   radios al centro y el contador i/1400 en vivo), con la
   pregunta en grande encima (1 línea): «¿Una mariposa con una
   sola fórmula?». Cero código. Nada de panel de código pasivo
   al inicio ni de portada estática.
2. **3–10 s — Referencia:** se señala la fórmula en pantalla
   (r = e^cos θ − 2·cos(4θ) − sen^5(θ/12)) y el arcoíris por
   pasos; una cifra por plano (p. ej. θ de 0 a 12π, 1400 pasos).
3. **10–20 s — Cambio:** la mariposa sigue dibujándose paso a
   paso, alas superiores grandes primero y luego las inferiores
   pequeñas y el lóbulo central; el contador i/1400 y su barra
   de avance en vivo. La mariposa llena el cuadro 9:16.
4. **20–24 s — Núcleo técnico:** sobre la simulación, fragmento
   FIJO de 1–6 líneas clave del código real, letra grande, sin
   recortar. Usar líneas reales de `butterfly.py` (la línea
   `return exp(cos(theta)) - 2 * cos(4 * theta) - sin(theta / 12)**5`
   y/o `r = S * radio(theta)`). El archivo completo queda en el
   repo y enlazado en la descripción.
5. **24–36 s — Contraste:** la mariposa casi completa frente a
   sus primeros pasos: se señala que la curva se cierra sobre sí
   misma y que es simétrica respecto al eje y (eje y punteado
   visible, como en la v1.0.1).
6. **36–42 s — Veredicto:** se responde la pregunta inicial con
   los números medidos: «Una sola fórmula. Curva cerrada.» +
   distancia entre extremos 1,06 × 10⁻¹⁵ S + r(0) = r(12π) =
   0,718282 + envergadura |x| = 2,904 S, |y| = 3,130 S. Una
   cifra principal por plano.
7. **42–45 s — Tarjeta final (3 s, diseño único):** fondo vino
   `#80001E` A PANTALLA COMPLETA, «¡Suscríbete!» en dorado, lema
   «Ciencia y tecnología sin humo» en blanco, `@reoxlab` en
   dorado, con la onda v6 DIBUJADA POR CÓDIGO (función senoide
   dorada con PIL), nunca como PNG pegado. Solo al final.

## Qué quitar respecto a v1.0.1

- El panel de código pasivo 0–12 s al inicio (el archivo fuente
  completo ya no se desplaza en pantalla; queda en el repo).
- «Simulado con Python» en el pie (ahora en la pastilla bajo la
  cabecera).
- La tarjeta final en caja sobre fondo carbón (ahora el diseño
  vino único a pantalla completa, 3 s, con «¡Suscríbete!»).
- Nada de leyendas inferiores: solo queda «Simulado con Python»
  en su nueva pastilla bajo la cabecera (el parche v1.0.1 ya
  quitó las demás; no reintroducirlas).

## Tests (pytest, todos en verde)

1. La curva es cerrada: primer punto == último punto (tolerancia
   1e-9); distancia entre extremos 1,06 × 10⁻¹⁵ S.
2. Simetría respecto al eje y: x(12π − θ) = −x(θ), y(12π − θ) =
   y(θ) para una muestra de θ; residuo máximo 5,78 × 10⁻¹⁴ S.
3. r(0) = e − 2 con tolerancia 1e-12; r(0) = r(12π) = 0,718282.
4. N = 1400 pasos; todos los puntos dentro de la envergadura
   medida (|x| ≤ 2,904 S, |y| ≤ 3,130 S).
5. El tono HSV es monótono creciente con i/N (0 → 1).
6. Los radios al origen son exactamente los pasos con i % 7 == 0.
7. Los textos eliminados no aparecen en el vídeo — ni «Anees»,
   ni «30 líneas», ni «31 líneas», ni «55 líneas», ni «Ala
   superior/inferior», ni «Curva cerrada» como tarjeta (el
   veredicto nuevo dice «Curva cerrada» solo como frase breve
   de veredicto, no como tarjeta; documentar el método) — y el
   texto «Simulado con Python» SÍ aparece en los fotogramas de
   0 a 44 s.
8. Vídeo: 45,0 s, 1080×1920, 30 fps, con pista de audio.
9. Estructura (nuevo): el fotograma t=0 muestra la simulación
   en movimiento (no un panel de código); el fragmento de código
   aparece solo en 20–24 s y tiene 1–6 líneas; la tarjeta final
   ocupa solo los últimos 3 s.

## Render

Reutilizar `butterfly.py` y `render.py` adaptando duraciones y
escenas al esqueleto de arriba (la curva no cambia). La música
sintetizada CC0 del repo se conserva. Añadir/actualizar los tests
7–9 de estructura.

## Verificación antes de entregar

- `ffprobe`: 1080×1920, 30 fps, 45,0 s, pista de audio presente.
- Fotogramas leídos: t≈0 (gancho en movimiento), t≈22 (núcleo
  técnico), t≈39 (veredicto), t≈43,5 (tarjeta).
- `md5sum` del vídeo anotado en el informe.
- `git log --oneline -3` y `git status` limpio tras el push;
  HEAD = origin/dev.
- Crons (SOLO tras verificar): actualizar el cron de IG/Threads
  `publish-mariposa-neon-ig-threads` a la v1.1.1. FB/YT y X ya
  programados en plataforma conservan la v1.0.1: NO tocarlos
  (los crons `schedule-mariposa-neon-fb-yt-dec30` y
  `schedule-mariposa-neon-x-dec30` disparan mié 30 dic 19:00 y
  programarán la v1.0.1 si no se actualizan antes: avisar al
  coordinador, no tocarlos sin indicación expresa).
