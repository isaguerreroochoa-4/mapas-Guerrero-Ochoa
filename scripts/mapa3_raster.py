"""Mapa 3: cambio de población 2000–2020 por distrito en Loreto (WorldPop).

Entradas: datos/per_ppp_2000_1km_Aggregated.tif, datos/per_ppp_2020_1km_Aggregated.tif (WorldPop, 1 km)
          datos/gadm41_PER_1.json (departamentos), datos/gadm41_PER_3.json (distritos), GADM 4.1
Salidas:  datos/loreto_ppp_2000.tif, datos/loreto_ppp_2020.tif (rasters recortados, no se versionan)
          mapas/indicadores.csv (población 2000 y 2020, cambio % y densidad por distrito)
          mapas/mapa3_raster.png (200 ppp)

Pasos:
1. Recorta los dos rasters al contorno de Loreto.
2. Suma la población de las celdas de cada distrito (rasterstats; una celda cuenta
   para el distrito donde cae su centro).
3. Calcula el cambio porcentual 2000–2020 y la densidad (hab/km²). El área se mide
   en una proyección de áreas iguales (Albers para Sudamérica, ESRI:102033).

GADM 4.1 trae 47 distritos en 6 provincias para Loreto; la división oficial actual
tiene 53 distritos en 8 provincias (faltan Datem del Marañón y Putumayo, creadas
después). Se usan los 47 distritos de GADM.

Morona (Alto Amazonas) pasa de ~2 600 a ~33 500 habitantes (+1 180 %) sin ninguna
celda densa: parece un efecto del modelo de WorldPop. Se deja tal cual y se anota.
"""

from pathlib import Path

import geopandas as gpd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rasterio
from matplotlib.patches import Patch
from rasterio.mask import mask
from rasterstats import zonal_stats

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"
MAPAS = RAIZ / "mapas"
DEPARTAMENTO = "Loreto"
ANIOS = (2000, 2020)
CRS_AREA = "ESRI:102033"  # South America Albers Equal Area Conic

# Clases del mapa de cambio porcentual (límites; la primera clase son los distritos que pierden población)
CORTES = [-np.inf, 0, 25, 50, 100, 200, np.inf]
ETIQUETAS = ["Disminuye", "0 – 25 %", "25 – 50 %", "50 – 100 %", "100 – 200 %", "Más de 200 %"]
COLORES = ["#e08a3c", "#e3eef6", "#b3d1e8", "#6fa8d3", "#2f72b3", "#0b3d7a"]


def recortar(anio: int, contorno: gpd.GeoDataFrame) -> Path:
    origen = DATOS / f"per_ppp_{anio}_1km_Aggregated.tif"
    destino = DATOS / f"{DEPARTAMENTO.lower()}_ppp_{anio}.tif"
    with rasterio.open(origen) as r:
        datos, transform = mask(r, contorno.to_crs(r.crs).geometry, crop=True, all_touched=True)
        perfil = r.profile | {"height": datos.shape[1], "width": datos.shape[2], "transform": transform}
    with rasterio.open(destino, "w", **perfil) as w:
        w.write(datos)
    return destino


def total_dentro(raster: Path, contorno: gpd.GeoDataFrame) -> float:
    """Población de las celdas cuyo centro cae dentro del departamento (para verificar)."""
    s = zonal_stats(contorno, str(raster), stats=["sum"], nodata=-99999)
    return float(s[0]["sum"])


def main() -> None:
    contorno = gpd.read_file(DATOS / "gadm41_PER_1.json").query("NAME_1 == @DEPARTAMENTO")[["NAME_1", "geometry"]]
    distritos = gpd.read_file(DATOS / "gadm41_PER_3.json").query("NAME_1 == @DEPARTAMENTO")
    distritos = distritos[["GID_3", "NAME_2", "NAME_3", "geometry"]].rename(columns={"NAME_2": "provincia", "NAME_3": "distrito"})
    distritos = distritos.reset_index(drop=True)

    # 1. Recorte
    recortes = {a: recortar(a, contorno) for a in ANIOS}

    # 2. Población por distrito
    for a in ANIOS:
        stats = zonal_stats(distritos, str(recortes[a]), stats=["sum", "count"], nodata=-99999)
        distritos[f"pob_{a}"] = [s["sum"] for s in stats]
        distritos[f"celdas_{a}"] = [s["count"] for s in stats]

    # 3. Indicadores
    distritos["area_km2"] = distritos.to_crs(CRS_AREA).area / 1e6
    distritos["cambio_pct"] = (distritos["pob_2020"] - distritos["pob_2000"]) / distritos["pob_2000"] * 100
    distritos["densidad_2000"] = distritos["pob_2000"] / distritos["area_km2"]
    distritos["densidad_2020"] = distritos["pob_2020"] / distritos["area_km2"]

    # Verificaciones
    assert distritos[["pob_2000", "pob_2020"]].notna().all().all(), "hay distritos sin celdas de población"
    for a in ANIOS:
        dentro = total_dentro(recortes[a], contorno)
        suma = distritos[f"pob_{a}"].sum()
        print(f"Población {a}: suma de distritos {suma:,.0f} | celdas dentro de {DEPARTAMENTO} {dentro:,.0f} "
              f"| diferencia {suma - dentro:+,.0f} ({(suma - dentro) / dentro * 100:+.2f} %)")
    distritos["clase"] = pd.cut(distritos["cambio_pct"], bins=CORTES, labels=ETIQUETAS, right=False)
    assert distritos["clase"].notna().all(), "hay distritos sin clase en el mapa"

    # Tabla
    tabla = distritos.drop(columns=["geometry", "celdas_2000", "celdas_2020", "clase"]).sort_values(["provincia", "distrito"])
    tabla = tabla.round({"pob_2000": 0, "pob_2020": 0, "area_km2": 1, "cambio_pct": 1, "densidad_2000": 2, "densidad_2020": 2})
    tabla = tabla[["GID_3", "provincia", "distrito", "area_km2", "pob_2000", "pob_2020", "cambio_pct", "densidad_2000", "densidad_2020"]]
    MAPAS.mkdir(exist_ok=True)
    tabla.to_csv(MAPAS / "indicadores.csv", index=False, encoding="utf-8-sig")

    # Mapa
    plano = distritos.to_crs("EPSG:32718")
    fig, ax = plt.subplots(figsize=(8, 8))
    color_de = dict(zip(ETIQUETAS, COLORES))
    plano.plot(color=plano["clase"].astype(str).map(color_de), ax=ax, edgecolor="white", linewidth=0.5)
    contorno.to_crs("EPSG:32718").boundary.plot(ax=ax, color="#333333", linewidth=0.8)
    conteo = plano["clase"].value_counts()
    ax.legend(
        handles=[Patch(facecolor=color_de[e], edgecolor="#999999", label=f"{e}  ({conteo.get(e, 0)})") for e in ETIQUETAS],
        title="Cambio de población 2000 – 2020\n(n.º de distritos)", loc="lower right", frameon=False, fontsize=9,
    )
    ax.set_axis_off()
    ax.set_title(f"{DEPARTAMENTO}: cambio de población por distrito, 2000 – 2020",
                 fontsize=13, fontweight="bold", loc="left")
    fig.text(0.02, 0.02,
             "Fuente: WorldPop, población estimada 1 km (2000 y 2020, sin ajuste ONU). "
             "Límites: GADM 4.1 (47 distritos). Elaboración propia.",
             fontsize=7, color="#555555")
    fig.savefig(MAPAS / "mapa3_raster.png", dpi=200, bbox_inches="tight")

    print(f"Distritos: {len(distritos)}")
    print(f"Población total Loreto: 2000 {distritos['pob_2000'].sum():,.0f} -> 2020 {distritos['pob_2020'].sum():,.0f} "
          f"({(distritos['pob_2020'].sum() / distritos['pob_2000'].sum() - 1) * 100:+.1f} %)")
    print(f"Cambio %: mín {distritos['cambio_pct'].min():.1f}, mediana {distritos['cambio_pct'].median():.1f}, máx {distritos['cambio_pct'].max():.1f}")
    print(f"Guardado: {MAPAS / 'indicadores.csv'} y {MAPAS / 'mapa3_raster.png'}")


if __name__ == "__main__":
    main()
