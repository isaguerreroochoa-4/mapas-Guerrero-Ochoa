# Mapas — Guerrero Ochoa

Mapas de compromisos en espacios de diálogo para conflictos sociales en el Perú y de población en Loreto. Hecho con
Python (geopandas, folium, rasterio) y Claude para la clase 3 del curso de IA (QLAB, PUCP).

**Tablero en línea:** <https://isaguerreroochoa-4.github.io/mapas-Guerrero-Ochoa/>

## Qué hay en este repositorio

### El tablero — `index.html`

Una sola página con cuatro cifras clave arriba y cuatro mapas interactivos, uno debajo del otro, todos con zoom y
fondo de OpenStreetMap:

1. **Compromisos abiertos:** un punto por compromiso (506), agrupados por cercanía, con un popup que muestra el
   caso, la región y el tipo de compromiso.
2. **Dónde se concentran:** mapa de calor de los mismos 506 puntos.
3. **Compromisos por departamento:** coropleta de los 25 departamentos; al pasar el cursor muestra el dato.
4. **Loreto:** la grilla de población 2020 de WorldPop y el cambio de población 2000–2020 por distrito, cada uno en
   una capa que se prende y se apaga.

Cifras clave: **506** compromisos abiertos · **16 de 25** departamentos con al menos uno · **141** en Apurímac
(28 %) · **+50 %** de población estimada en Loreto entre 2000 y 2020.

> El tablero debe verse desde un enlace web (GitHub Pages o un servidor local). Si se abre con doble clic
> (`file:///…`), OpenStreetMap bloquea el fondo y aparece "403 Access blocked" (ver errores, punto 9).

### Los tres mapas — carpeta `mapas/`

| Archivo | Qué muestra | Script |
|---|---|---|
| `mapa1_puntos.html` | Mapa interactivo: un punto por compromiso, popup con caso, región y tipo. | `scripts/mapa1_puntos.py` |
| `mapa2_coropleta.png` | Mapa estático (200 ppp): compromisos por departamento, departamentos sin datos en gris. | `scripts/mapa2_coropleta.py` |
| `mapa3_raster.png` | Mapa estático (200 ppp): cambio de población 2000–2020 por distrito en Loreto. | `scripts/mapa3_raster.py` |
| `indicadores.csv` | Tabla de Loreto por distrito: población 2000 y 2020, cambio %, área y densidad. | `scripts/mapa3_raster.py` |

### Estructura

```
datos/      archivos descargados (no se guardan en Git; se bajan con scripts/descargar_datos.py)
scripts/    descarga de datos, un script por mapa y el tablero
mapas/      mapas e indicadores generados
index.html  tablero
```

### Cómo reproducirlo

Con Python 3.12, desde la carpeta del repositorio:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe scripts\descargar_datos.py
.venv\Scripts\python.exe scripts\mapa1_puntos.py
.venv\Scripts\python.exe scripts\mapa2_coropleta.py
.venv\Scripts\python.exe scripts\mapa3_raster.py
.venv\Scripts\python.exe scripts\tablero.py
```

Para ver el tablero en la propia computadora: `.venv\Scripts\python.exe -m http.server 8000` y abrir
<http://localhost:8000>.

## Fuentes

Todos los archivos se descargaron el **2 de diciembre de 2026**.

| Dato | Publica | Dirección de descarga | Licencia |
|---|---|---|---|
| Compromisos abiertos en espacios de diálogo, **junio 2026** (CSV, 506 filas) | Presidencia del Consejo de Ministros (PCM), en la Plataforma Nacional de Datos Abiertos | <https://www.datosabiertos.gob.pe/sites/default/files/Compromisos%20Abiertos%20en%20Espacios%20de%20Dialogo_Jun2026.csv> (ficha: <https://www.datosabiertos.gob.pe/dataset/compromisos-abiertos-en-espacios-de-di%C3%A1logo>) | Open Data Commons Attribution |
| Límites de departamentos, GADM 4.1 nivel 1 | GADM | <https://geodata.ucdavis.edu/gadm/gadm4.1/json/gadm41_PER_1.json.zip> | Uso académico y no comercial |
| Límites de distritos, GADM 4.1 nivel 3 | GADM | <https://geodata.ucdavis.edu/gadm/gadm4.1/json/gadm41_PER_3.json.zip> | Uso académico y no comercial |
| Población estimada 2000, grilla de 1 km | WorldPop | <https://data.worldpop.org/GIS/Population/Global_2000_2020_1km/2000/PER/per_ppp_2000_1km_Aggregated.tif> | CC BY 4.0 |
| Población estimada 2020, grilla de 1 km | WorldPop | <https://data.worldpop.org/GIS/Population/Global_2000_2020_1km/2020/PER/per_ppp_2020_1km_Aggregated.tif> | CC BY 4.0 |
| Mapa de fondo | © colaboradores de OpenStreetMap | <https://www.openstreetmap.org> | ODbL |

La ficha de la PCM ya tiene una versión más reciente (setiembre 2026); este trabajo usa la de junio 2026.

## Errores que encontré al verificar

Ningún mapa avisa cuando un dato está mal: lo dibuja en otro lugar, lo omite o lo pinta de gris. Por eso cada script
imprime una verificación y se detiene si las cuentas no cuadran.

### En el CSV de compromisos

**1. Latitudes que no se leen como número (29 filas, Puno).** La latitud viene escrita `?-14.8818`, con un signo de
interrogación delante (IDs 374 al 431, longitud `-70.59`).
*Decisión: corregir* — se quita el `?`. El punto cae en Ayaviri (Melgar), uno de los distritos que indica el CSV
(`UMACHIRI/AYAVIRI/CUPI/LLALLI`).

**2. Puntos fuera del Perú (13 filas, Loreto).** La latitud viene como `3.48972`, positiva: el punto cae en Colombia,
a unos 393 km del borde (IDs 13, 20, 24–33 y 47, longitud `-74.7817`).
*Decisión: corregir* — se cambia a `-3.48972` (todo el Perú está al sur del ecuador). El punto cae en Tigre
(Loreto), que es justo el distrito que indica el CSV.

En total, **42 de 506 filas** tenían problemas de coordenadas. Las correcciones se hacen en
`scripts/mapa1_puntos.py`; el CSV original no se modifica.
Verificación: filas del CSV = puntos en el mapa + filas excluidas → **506 = 506 + 0**; puntos fuera del Perú → **0**.

**3. Codificación y separador.** El CSV no está en UTF-8 sino en latin-1, y separa las columnas con punto y coma.
Leído sin indicarlo, falla o rompe las tildes y la Ñ.

### Al unir los compromisos con los departamentos

**4. Nombres que no coinciden.** El CSV escribe `SAN MARTIN`, `LA LIBERTAD`, `ÁNCASH`; GADM escribe `SanMartín`,
`LaLibertad`, `Ancash`. Uniendo el texto tal cual, **0 de 16** regiones encuentran pareja; pasando solo a mayúscula
inicial se pierden 3 regiones y **42 compromisos sin ningún aviso** (el mapa se ve normal, con tres departamentos
grises que no deberían estarlo).
*Solución:* comparar en mayúsculas, sin tildes y sin espacios. Verificación: **16 de 16** con pareja;
**506 = 506** compromisos en el mapa.

**5. Lima partida en dos.** GADM trae 26 polígonos porque separa "Lima" (región) y "LimaProvince", ambos con el mismo
código de departamento (15).
*Decisión: fusionarlos* para que el mapa tenga los 25 departamentos del Perú (24 + Callao).

### En los límites y la población de Loreto

**6. Distritos desactualizados.** GADM 4.1 trae **47 distritos en 6 provincias** para Loreto; la división oficial
actual tiene **53 en 8**. Faltan Datem del Marañón (2005) y Putumayo (2014), cuyos distritos aparecen dentro de Alto
Amazonas y Maynas. Se trabaja con los 47 de GADM: un distrito del mapa puede abarcar más de uno actual.

**7. Morona (+1 180 %).** Según WorldPop pasa de ~2 600 a ~33 500 habitantes sin ninguna celda densa: la población
aparece repartida por todo el distrito. Parece un efecto del modelo, no un crecimiento real.
*Decisión: dejarlo tal cual y señalarlo.* No conviene citarlo como dato.

**8. WorldPop sobreestima los totales.** Esta versión no está ajustada a las cifras de la ONU: para todo el Perú da
~35.9 millones en 2020, frente a ~33 millones oficiales. Sirve para comparar distritos y ver cambios, no para citar
cifras exactas.
Verificación: la suma de los 47 distritos coincide con el total del raster dentro de Loreto con una diferencia de
**−0,02 %** (2000: 779 349 vs. 779 542; 2020: 1 171 326 vs. 1 171 510), por pequeños huecos entre los polígonos de
GADM.

### En el tablero

**9. Fondo bloqueado al abrirlo con doble clic.** Abierto como archivo (`file:///…`), cada cuadro del fondo muestra
"403 Access blocked": OpenStreetMap exige saber desde qué sitio web se piden sus imágenes y un archivo local no tiene
sitio. *Solución:* publicarlo con GitHub Pages (o verlo con un servidor local).
