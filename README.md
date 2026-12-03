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
.venv\Scripts\python.exe scripts\mapa2_coropleta.py
.venv\Scripts\python.exe scripts\mapa3_raster.py
.venv\Scripts\python.exe scripts\tablero.py
```

El tablero queda en `index.html` (raíz del repositorio): cuatro cifras clave y los cuatro mapas interactivos en un
solo archivo. Necesita internet para cargar el fondo de OpenStreetMap y las librerías de los mapas.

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

### Unión de compromisos con departamentos (mapa 2)

Los compromisos se cuentan por la columna `REGIÓN` del CSV y se unen a GADM nivel 1 por nombre.

- **Nombres normalizados:** los nombres no coinciden tal cual (`SAN MARTIN` vs `SanMartín`, `LA LIBERTAD` vs `LaLibertad`,
  `ÁNCASH` vs `Ancash`). Se comparan en mayúsculas, sin tildes y sin espacios. Sin esto, la unión directa no encuentra
  ninguna pareja, y pasando solo a mayúscula inicial se pierden 3 regiones y 42 compromisos sin aviso.
- **Lima fusionada:** GADM trae 26 polígonos porque separa Lima en "Lima" (región) y "LimaProvince". Ambos tienen el
  mismo código de departamento (`CC_1 = 15`), así que **se fusionan en uno solo** y el mapa queda con los 25
  departamentos del Perú (24 + Callao). Ninguno de los dos tenía compromisos.

**Verificación** (la imprime el script):

- Compromisos en el CSV = compromisos en el mapa → 506 = 506
- Regiones del CSV sin pareja en GADM → 0 de 16
- Polígonos de GADM → 26; departamentos en el mapa → 25 (16 con compromisos, 9 en gris)

### Población por distrito en Loreto (mapa 3)

- **Recorte:** los dos rasters de WorldPop se recortan al contorno de Loreto (GADM nivel 1). Los recortes quedan en
  `datos/loreto_ppp_2000.tif` y `datos/loreto_ppp_2020.tif` (no se versionan).
- **Población por distrito:** suma de las celdas de 1 km de cada distrito (`rasterstats`). Cada celda cuenta para el
  distrito donde cae su centro, así que ninguna se cuenta dos veces.
- **Área y densidad:** el área se mide en una proyección de áreas iguales (Albers para Sudamérica, `ESRI:102033`), no
  en grados. Densidad = habitantes / km².
- **Distritos de GADM:** GADM 4.1 trae **47 distritos en 6 provincias** para Loreto. La división oficial actual tiene
  53 distritos en 8 provincias: faltan Datem del Marañón (2005) y Putumayo (2014), cuyos distritos aparecen dentro de
  Alto Amazonas y Maynas. Se trabaja con los 47 de GADM.
- **Morona (Alto Amazonas):** pasa de ~2 600 a ~33 500 habitantes (+1 180 %), sin ninguna celda densa: la población
  aparece repartida por todo el distrito. Parece un efecto del modelo de WorldPop, no un crecimiento real. **Se deja
  tal cual** y se señala aquí; conviene no citarlo como dato.
- **WorldPop sin ajuste ONU:** los totales tienden a sobreestimar la población (a nivel nacional da ~35.9 millones en
  2020 frente a ~33 millones oficiales). Sirve para comparar distritos y ver cambios, no para citar cifras exactas.

**Verificación** (la imprime el script):

- Suma de los 47 distritos vs. celdas dentro de Loreto → 2000: 779 349 vs. 779 542; 2020: 1 171 326 vs. 1 171 510
  (diferencia −0,02 %, por pequeños huecos entre los polígonos de distritos de GADM)
- Distritos con población calculada → 47 de 47; distritos con clase en el mapa → 47 de 47
