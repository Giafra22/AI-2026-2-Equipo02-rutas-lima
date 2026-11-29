# LimaRoute: Sistema inteligente de rutas de reparto en Lima

**Equipo 02:** Lucio Facundo Sánchez Bodero y Gianfranco Fernandez Arias.

**Problema.** Un repartidor puede recorrer kilómetros innecesarios con un itinerario fijo y elegir la ruta más corta en distancia aunque demore más por congestión. Simulamos una entrega entre dos de diez puntos de Lima; las 17 conexiones, distancias y tiempos son **ficticios** y no describen calles ni tráfico reales.

**Comparación.** Modo base: itinerario fijo. Bloque 1: BFS (menos conexiones), DFS (profundidad) y A* (distancia mínima). En el escenario **El Agustino → San Isidro**, BFS usa **2 conexiones y 14 km**; A* usa **3 conexiones y 13 km**. El botón de ejemplo lo muestra en pantalla. También se enumeran rutas simples, sin repetir nodos.

**Bloque 2.** Regresión lineal, KNN y árbol de decisión predicen **minutos por tramo** según tramo, distancia, hora y día. Se generan 5712 observaciones reproducibles (56 días × 6 horas × 17 tramos). Se entrena con 35 días, se elige el modelo por MAE en los 7 días siguientes y se evalúa en los últimos 14, sin utilizar sus tiempos como entradas. En la prueba simulada:

| Estrategia | MAE validación (min/tramo) | MAE prueba (min/tramo) | Tiempo promedio (min/ruta) | Casos |
|---|---:|---:|---:|---:|
| A* costo fijo | — | — | 38.51 | 336 |
| A* con regresión lineal | 1.506 | 1.499 | 37.78 | 336 |
| A* con KNN | 0.255 | 0.266 | 37.69 | 336 |
| A* con árbol de decisión | **0.251** | **0.264** | **37.69** | 336 |

A* con costo fijo (2 min/km) se compara con A* que utiliza los minutos predichos por el modelo elegido. En **Santa Anita → Miraflores**, día simulado 16/02/2026 a las 18:00, la ruta fija de 20 km tarda **61.45 min simulados**, mientras que la aprendida recorre 21 km y tarda **53.25 min**. En los **336 casos de prueba** (14 días × 6 horas × 4 pares), sus tiempos reales promedio simulados fueron **38.51 min** (fijo) y **37.69 min** (aprendido). La referencia que conoce los tiempos reales marca 37.67 min; sirve solo para evaluar. Los valores precisos se recalculan en la app.

**Ejecución y entrega.** App: **https://ai-2026-2-equipo02-rutas-lima-fttynkngsarzkr7jl7toze.streamlit.app/** · Repositorio: **https://github.com/Giafra22/AI-2026-2-Equipo02-rutas-lima**. Python 3.12:

```bash
python -m pip install -r requirements.txt
python verificar_proyecto.py
python -m streamlit run app.py
```

**Uso de IA y roles.** Se usó IA generativa como apoyo para preparar código del modelo de tráfico y ajustes de la aplicación. Gianfranco subió la primera versión y agregó las rutas posibles ([commits](https://github.com/Giafra22/AI-2026-2-Equipo02-rutas-lima/commit/75d7d7b206cdd7b1782fd98c8c1cd6ab2f99a02e), [2](https://github.com/Giafra22/AI-2026-2-Equipo02-rutas-lima/commit/01d728ebe466c2388561a64b6c07ab5353d64143)). Lucio integró la continuación y verificó los resultados en Streamlit ([commit](https://github.com/Giafra22/AI-2026-2-Equipo02-rutas-lima/commit/a0709561af337fdb7aec8a9090072dff854c5de3)).
