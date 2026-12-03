# Mapas — Guerrero Ochoa

Mapas de la clase 3 del curso de IA (QLAB, PUCP), hechos con Python y Claude.

## Estructura

- `datos/`: archivos descargados (no se guardan en Git). Se bajan con `scripts/descargar_datos.py`.
- `scripts/`: código que descarga los datos y genera cada mapa.
- `mapas/`: mapas generados (HTML).

## Cómo reproducirlo

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe scripts\descargar_datos.py
.venv\Scripts\python.exe scripts\mapa1_puntos.py
```

## Datos

| Archivo | Fuente |
|---|---|
| Compromisos Abiertos en Espacios de Diálogo (jun. 2026) | Plataforma Nacional de Datos Abiertos (datosabiertos.gob.pe) |
| Límites de departamentos y distritos (`gadm41_PER_1`, `gadm41_PER_3`) | GADM 4.1 |
| Población 2000 y 2020, 1 km (`per_ppp_*_1km_Aggregated.tif`) | WorldPop |

El CSV de compromisos está en codificación latin-1 y separado por punto y coma (`;`).

## Decisiones sobre los datos

### Coordenadas del CSV de compromisos (mapa 1)

Revisión hecha antes de corregir, con las coordenadas tal como vienen en el archivo:

| Problema | Región | Coordenadas tal como están escritas | Filas | IDs |
|---|---|---|---|---|
| La latitud no se lee como número: tiene un `?` delante | PUNO | lon `-70.59`, lat `?-14.8818` | 29 | 374 al 431 |
| El punto cae fuera del Perú (Colombia, a ~393 km del borde) | LORETO | lon `-74.7817`, lat `3.48972` | 13 | 13, 20, 24–33, 47 |

En total, 42 de 506 filas tenían problemas. Las otras 464 se leían bien y caían dentro del Perú.

**Decisión: corregir ambas.**

- **Puno (29 filas):** se quita el `?`. La coordenada queda en lat `-14.8818` y cae en el distrito de Ayaviri (provincia de Melgar), que es uno de los distritos que indica el CSV (`UMACHIRI/AYAVIRI/CUPI/LLALLI`).
- **Loreto (13 filas):** se cambia el signo de la latitud a `-3.48972`. Todo el Perú está al sur del ecuador, así que una latitud positiva es un signo perdido. Con la corrección, el punto cae en el distrito de Tigre (provincia de Loreto), que es justo el distrito que indica el CSV.

Las correcciones se aplican en `scripts/mapa1_puntos.py`; el CSV original en `datos/` no se modifica.

**Verificación después de corregir** (la imprime el script cada vez que se ejecuta):

- Filas del CSV = puntos en el mapa + filas excluidas → 506 = 506 + 0
- Puntos fuera del Perú (contra el contorno de GADM) → 0
