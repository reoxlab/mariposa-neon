---
tags:
  - reox-lab
  - simulacion
---

# Mariposa de neón (v1.1.1)

Se calcula el cierre como la distancia entre los puntos inicial y final (`1,06 × 10⁻¹⁵ S`). Para medir la simetría se refleja cada punto en el eje y y se compara con el punto de índice complementario (`5,78 × 10⁻¹⁴ S`). La envergadura se mide mediante el máximo del valor absoluto de cada coordenada dividido por `S` (`|x| = 2,904 S`, `|y| = 3,130 S`), con `r(0) = r(12π) = 0,718282`.

Estructura del vídeo de 45,0 s (esqueleto maestro §2.3):

- **0–3 s (Gancho):** la mariposa trazándose en movimiento desde el fotograma 0 con radios al centro y contador `i/1400` bajo la pregunta «¿Una mariposa con una sola fórmula?».
- **3–10 s (Referencia):** fórmula polar `r = e^(cos θ) − 2·cos(4θ) − sen⁵(θ/12)` (`θ` de 0 a `12π`) y colorido HSV en `1400` pasos.
- **10–20 s (Cambio):** trazado continuo a cuadro completo 9:16 con contador `i/1400` y barra de avance.
- **20–24 s (Núcleo técnico):** fragmento fijo de 5 líneas reales de `butterfly.py` sobre la simulación en marcha.
- **24–36 s (Contraste):** cierre de los últimos pasos frente a los primeros 50 pasos y simetría espejo respecto al eje y punteado.
- **36–42 s (Veredicto):** «Una sola fórmula. Curva cerrada.» con cierre `1,06 × 10⁻¹⁵ S`, `0,718282` y envergadura `|x| = 2,904 S`, `|y| = 3,130 S`.
- **42–45 s (Tarjeta final):** fondo vino `#80001E` a pantalla completa con la onda v6 dibujada por código, «¡Suscríbete!», «Ciencia y tecnología sin humo» y `@reoxlab`.

La reproducción local y la licencia CC0 1.0 de la música se documentan en el [[../README|README]].
