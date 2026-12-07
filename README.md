# Mariposa de neón

Se dibuja la curva paramétrica de Temple Fay con una tortuga virtual de Pillow. Se toman 1400 pasos entre 0 y 12π radianes, incluidos los dos extremos como puntos de la malla. Se emplea S = 60 en la simulación y se ajusta la proyección en píxeles al cuadro vertical. Las medidas se expresan como múltiplos de S.

## Render y pruebas

Se requiere Python 3, FFmpeg con H.264 y AAC, FFprobe y las fuentes DejaVu Sans y DejaVu Sans Mono. En Debian y Ubuntu las fuentes se instalan con `fonts-dejavu-core`.

```bash
python3 -m pip install -r requirements.txt
python3 render.py
python3 -m pytest -q
graphify extract . --code-only
graphify cluster-only . --no-label
```

El archivo se genera en `video/mariposa-neon-9x16-v101.mp4`. El render lee el archivo `butterfly.py` para dibujar el panel de código completo. El logo v2 se carga de `assets/logo-v2.png`.

Se comprueba que la curva cierra con una distancia entre extremos menor o igual que 10⁻⁹ unidades de dibujo y que es simétrica respecto al eje y con la misma tolerancia absoluta. Se comprueban también los máximos de |x| y |y|, expresadas como múltiplos de S, y las 55 líneas de `butterfly.py`.

## Música

La música se sintetiza en `render.py` con osciladores sinusoidales, envolventes de amplitud y acordes en temperamento igual. Se dedica al dominio público mediante [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

## Origen

El reel de Muhammad Anees inspiró el trazado con radios, puntos y color HSV. Los conteos del pie y del editor se tomaron del SPEC. [Reel original](https://www.facebook.com/reel/2011462836181588/)
