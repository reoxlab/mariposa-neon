# Mariposa de neón

Se dibuja la curva paramétrica de Temple Fay con una tortuga virtual de Pillow en formato vertical 9:16 (v1.1.1, esqueleto maestro Reox Lab §2.3). Se toman 1400 pasos entre 0 y 12π radianes, incluidos los dos extremos como puntos de la malla. Se emplea `S = 60` en la simulación y se ajusta la proyección en píxeles al cuadro vertical. Las medidas se expresan como múltiplos de `S`.

## Render y pruebas

Se requiere Python 3, FFmpeg con H.264 y AAC, FFprobe, la tipografía variable Montserrat (`~/.fonts/Montserrat-Variable.ttf`) y las fuentes DejaVu Sans / DejaVu Sans Mono (`fonts-dejavu-core`) como respaldo para glifos específicos y fragmentos de código. En SAL-9000 se ejecuta con el entorno `/home/rixuko/venvs/reoxlab-render`.

```bash
/home/rixuko/venvs/reoxlab-render/bin/python render.py
/home/rixuko/venvs/reoxlab-render/bin/python -m pytest -q
```

El archivo se genera en `video/mariposa-neon-9x16-v111.mp4` (45,0 s, 1080×1920, 30 fps) junto con su suma MD5 en `video/mariposa-neon-9x16-v111.mp4.md5`. El núcleo técnico (20–24 s) extrae un fragmento fijo de 5 líneas reales de `butterfly.py`. El logo v2 circuito dorado se carga desde `/home/rixuko/logo-v2.png` (con respaldo en `assets/logo-v2.png`). La tarjeta final (42–45 s) dibuja la onda v6 dorada directamente por código con PIL sobre fondo vino `#80001E`.

Se comprueba que la curva cierra con una distancia entre extremos de `1,06 × 10⁻¹⁵ S` (`≤ 10⁻⁹`), que `r(0) = r(12π) = 0,718282` (`e − 2`), que es simétrica respecto al eje y con residuo máximo de `5,78 × 10⁻¹⁴ S` y que la envergadura medida es `|x| = 2,904 S`, `|y| = 3,130 S`.

## Música

La música se sintetiza en `render.py` con osciladores sinusoidales, envolventes de amplitud y acordes en temperamento igual. Se dedica al dominio público mediante [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

## Referencia matemática

Curva paramétrica polar de Temple Fay: `r(θ) = e^(cos θ) − 2·cos(4θ) − sen⁵(θ/12)`, `x = S·r·sen(θ)`, `y = S·r·cos(θ)` con `θ ∈ [0, 12π]` en `N = 1400` pasos.
