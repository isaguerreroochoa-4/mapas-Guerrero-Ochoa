"""Descarga los datos de partida del proyecto a la carpeta datos/.

- Baja cada archivo de la lista URLS (si ya existe, no lo vuelve a bajar).
- Descomprime los .zip en datos/.
- Al final imprime un resumen con el tamaño de cada archivo o el motivo del fallo.

Uso (desde la raíz del repositorio):
    .venv\\Scripts\\python.exe scripts\\descargar_datos.py
"""

from pathlib import Path
from urllib.parse import unquote, urlparse
import zipfile

import requests

URLS = [
    "https://www.datosabiertos.gob.pe/sites/default/files/Compromisos%20Abiertos%20en%20Espacios%20de%20Dialogo_Jun2026.csv",
    "https://geodata.ucdavis.edu/gadm/gadm4.1/json/gadm41_PER_1.json.zip",
    "https://geodata.ucdavis.edu/gadm/gadm4.1/json/gadm41_PER_3.json.zip",
    "https://data.worldpop.org/GIS/Population/Global_2000_2020_1km/2000/PER/per_ppp_2000_1km_Aggregated.tif",
    "https://data.worldpop.org/GIS/Population/Global_2000_2020_1km/2020/PER/per_ppp_2020_1km_Aggregated.tif",
]

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"
CABECERAS = {"User-Agent": "Mozilla/5.0 (descarga de datos abiertos con Python)"}


def tamano_legible(n_bytes: int) -> str:
    for unidad in ("B", "KB", "MB", "GB"):
        if n_bytes < 1024 or unidad == "GB":
            return f"{n_bytes:,.0f} {unidad}" if unidad == "B" else f"{n_bytes:,.1f} {unidad}"
        n_bytes /= 1024


def descargar(url: str) -> Path:
    nombre = unquote(Path(urlparse(url).path).name)
    destino = DATOS / nombre
    if destino.exists() and destino.stat().st_size > 0:
        print(f"  ya existe, no se vuelve a bajar: {nombre}")
        return destino

    temporal = destino.with_name(destino.name + ".parcial")
    with requests.get(url, headers=CABECERAS, stream=True, timeout=(30, 300)) as r:
        r.raise_for_status()
        with open(temporal, "wb") as f:
            for bloque in r.iter_content(chunk_size=1024 * 1024):
                f.write(bloque)
    temporal.replace(destino)
    return destino


def descomprimir(archivo_zip: Path) -> list[Path]:
    extraidos = []
    with zipfile.ZipFile(archivo_zip) as z:
        for miembro in z.infolist():
            if miembro.is_dir():
                continue
            # Seguridad: no permitir rutas que salgan de datos/
            destino = (DATOS / miembro.filename).resolve()
            if DATOS.resolve() not in destino.parents:
                raise ValueError(f"ruta sospechosa dentro del zip: {miembro.filename}")
            z.extract(miembro, DATOS)
            extraidos.append(destino)
    return extraidos


def main() -> None:
    DATOS.mkdir(exist_ok=True)
    resumen = []  # (nombre, tamaño o None, error o None)

    for url in URLS:
        nombre = unquote(Path(urlparse(url).path).name)
        print(f"Bajando {nombre} ...")
        try:
            archivo = descargar(url)
            resumen.append((archivo.name, archivo.stat().st_size, None))
            if archivo.suffix.lower() == ".zip":
                for extraido in descomprimir(archivo):
                    resumen.append((f"  └ {extraido.name} (descomprimido)", extraido.stat().st_size, None))
        except requests.HTTPError as e:
            resumen.append((nombre, None, f"el servidor respondió {e.response.status_code} {e.response.reason}"))
        except requests.ConnectionError as e:
            resumen.append((nombre, None, f"no se pudo conectar: {e}"))
        except requests.Timeout:
            resumen.append((nombre, None, "el servidor tardó demasiado en responder"))
        except Exception as e:  # zip dañado, disco lleno, etc.
            resumen.append((nombre, None, f"{type(e).__name__}: {e}"))

    print("\nResumen")
    print("-" * 70)
    for nombre, tamano, error in resumen:
        if error:
            print(f"FALLÓ  {nombre}\n       motivo: {error}")
        else:
            print(f"OK     {nombre:<55} {tamano_legible(tamano):>10}")


if __name__ == "__main__":
    main()
