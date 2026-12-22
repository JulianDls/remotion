# Ida y vuelta

Video de 90 s (1920×1080, 30 fps) hecho con dos tomas de dron de la misma escollera: una vuela hacia el sol y la otra regresa.

| Tiempo | Bloque |
|---|---|
| 0:00 | Una línea de luz se abre y se vuelve horizonte |
| 0:08 | Título por detrás de las rocas y aceleración hacia el sol |
| 0:16 | Agua, piedra, fuego, aire |
| 0:32 | Mundo espejo, planeta, flor de luz |
| 0:44 | Noche (creada desde la toma de día) y faro encendido |
| 1:00 | La vuelta: las dos tomas fundidas en un cuadro, rebanadas y anillos |
| 1:18 | Cierre: el horizonte vuelve a ser una línea |

- **Textos:** `src/IdaYVuelta.tsx` (frase y fotogramas de entrada y salida) y `src/texts.tsx` (animación). Después, `bash scripts/render.sh`.
- **Imagen:** `scripts/plates.py` (lista `SHOTS`), con el seguimiento de `track.py` y `lamp.py`.
- **Música y efectos:** `scripts/compose_misterio.py` (misteriosa y alarmante, la actual) o `scripts/compose.py` (la primera, luminosa); instrumentos reales de VS Chamber Orchestra 2 CE (CC0), el resto es síntesis.
- **Todo desde cero:** `bash scripts/render.sh toma1.mp4 toma2.mp4` (requisitos en el propio script).

Las tomas originales, los medios generados y el MP4 no se guardan en git.
