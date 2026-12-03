"""Mapa 2: compromisos abiertos por departamento (coropleta).

Entrada: datos/Compromisos Abiertos en Espacios de Dialogo_Jun2026.csv
         datos/gadm41_PER_1.json (límites de departamentos, GADM 4.1)
Salida:  mapas/mapa2_coropleta.png (200 ppp)

Los compromisos se cuentan por la columna REGIÓN del CSV y se unen a GADM por
nombre. Los nombres no coinciden tal cual ("SAN MARTIN" vs "SanMartín",
"ÁNCASH" vs "Ancash"), así que se comparan en mayúsculas, sin tildes y sin
espacios. GADM separa Lima en dos polígonos ("Lima" y "LimaProvince", ambos con
código CC_1 = 15); se fusionan en uno solo para que el mapa tenga los 25
departamentos del Perú (24 + Callao).
"""

import unicodedata
from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
CSV = RAIZ / "datos" / "Compromisos Abiertos en Espacios de Dialogo_Jun2026.csv"
LIMITES = RAIZ / "datos" / "gadm41_PER_1.json"
SALIDA = RAIZ / "mapas" / "mapa2_coropleta.png"

# Clases de la leyenda (límite superior de cada una)
CORTES = [5, 15, 35, 60, 141]
ETIQUETAS = ["1 – 5", "6 – 15", "16 – 35", "36 – 60", "61 – 141"]


def clave(nombre: str) -> str:
    """Nombre normalizado para unir: mayúsculas, sin tildes ni espacios."""
    sin_tildes = unicodedata.normalize("NFKD", str(nombre)).encode("ascii", "ignore").decode()
    return sin_tildes.upper().replace(" ", "")


def departamentos_con_conteo() -> tuple[gpd.GeoDataFrame, gpd.GeoDataFrame, pd.DataFrame]:
    """Devuelve (25 departamentos con su n.º de compromisos, polígonos originales de GADM, CSV).

    También la usa el tablero. Detiene el programa si la unión no cuadra.
    """
    df = pd.read_csv(CSV, encoding="latin-1", sep=";")
    conteo = df.groupby(df["REGIÓN"].map(clave)).size().rename("compromisos").reset_index()
    conteo.columns = ["clave", "compromisos"]

    gadm = gpd.read_file(LIMITES)[["CC_1", "NAME_1", "geometry"]]
    # Fusionar Lima Región y Lima Provincia (mismo código de departamento, CC_1 = 15)
    deptos = gadm.dissolve(by="CC_1", aggfunc="first").reset_index()
    deptos.loc[deptos["CC_1"] == "15", "NAME_1"] = "Lima"
    assert len(gadm) == 26 and len(deptos) == 25, f"se esperaban 26 -> 25 polígonos, hay {len(gadm)} -> {len(deptos)}"
    deptos["clave"] = deptos["NAME_1"].map(clave)
    mapa = deptos.merge(conteo, on="clave", how="left")

    # Verificaciones
    sin_match = sorted(set(conteo["clave"]) - set(deptos["clave"]))
    assert not sin_match, f"regiones del CSV sin departamento en GADM: {sin_match}"
    total = int(mapa["compromisos"].sum())
    assert total == len(df), f"la suma por departamento ({total}) no coincide con las filas ({len(df)})"
    assert int(mapa["compromisos"].max()) <= CORTES[-1], "hay valores por encima del último corte"
    return mapa, gadm, df


def main() -> None:
    mapa, gadm, df = departamentos_con_conteo()
    total = int(mapa["compromisos"].sum())

    # Proyección UTM 18S para que el Perú no se vea deformado
    mapa = mapa.to_crs("EPSG:32718")

    fig, ax = plt.subplots(figsize=(7, 9))
    mapa.plot(
        column="compromisos",
        ax=ax,
        cmap="YlOrRd",
        scheme="UserDefined",
        classification_kwds={"bins": CORTES},
        edgecolor="white",
        linewidth=0.6,
        legend=True,
        legend_kwds={"title": "Compromisos abiertos", "labels": ETIQUETAS, "loc": "lower left", "frameon": False},
        missing_kwds={"color": "#d0d0d0", "edgecolor": "white", "linewidth": 0.6, "label": "Sin compromisos"},
    )
    ax.set_axis_off()
    ax.set_title(
        "Compromisos abiertos en espacios de diálogo\npor departamento, junio 2026",
        fontsize=13, fontweight="bold", loc="left",
    )
    fig.text(
        0.02, 0.02,
        "Fuente: PCM, Compromisos Abiertos en Espacios de Diálogo (jun. 2026), datosabiertos.gob.pe.\n"
        "Límites: GADM 4.1. Elaboración propia.",
        fontsize=7, color="#555555",
    )

    SALIDA.parent.mkdir(exist_ok=True)
    fig.savefig(SALIDA, dpi=200, bbox_inches="tight")

    con_datos = mapa["compromisos"].notna().sum()
    print(f"Filas en el CSV:                 {len(df)}")
    print(f"Suma de compromisos en el mapa:  {total}")
    print(f"Polígonos de GADM nivel 1:       {len(gadm)}")
    print(f"Departamentos en el mapa:        {len(mapa)}  (Lima Región + Lima Provincia fusionadas)")
    print(f"  con compromisos:               {con_datos}")
    print(f"  sin datos (gris):              {len(mapa) - con_datos}  -> {', '.join(sorted(mapa.loc[mapa['compromisos'].isna(), 'NAME_1']))}")
    print(f"Guardado en:                     {SALIDA}")


if __name__ == "__main__":
    main()
