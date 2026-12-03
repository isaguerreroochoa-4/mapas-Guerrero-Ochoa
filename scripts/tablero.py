"""Tablero: un solo index.html en la raíz del repositorio con cuatro mapas folium.

1) Puntos de compromisos (igual que el mapa 1).
2) Mapa de calor de esos mismos puntos.
3) Coropleta de compromisos por departamento, con el dato al pasar el cursor.
4) Loreto: grilla de población WorldPop 2020 y cambio 2000–2020 por distrito,
   cada uno en una capa que se prende y se apaga.

Cada mapa es un documento folium completo, incrustado en el tablero con un
<iframe srcdoc="...">, así todo queda en un único archivo.

Requiere haber corrido antes scripts/mapa3_raster.py (genera mapas/indicadores.csv
y el raster recortado datos/loreto_ppp_2020.tif).
"""

import sys
import warnings
from html import escape
from pathlib import Path

import folium
import geopandas as gpd
import matplotlib
import numpy as np
import pandas as pd
import rasterio
from folium.plugins import HeatMap
from rasterio.warp import Resampling, calculate_default_transform, reproject

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mapa1_puntos  # noqa: E402
import mapa2_coropleta  # noqa: E402
import mapa3_raster  # noqa: E402

warnings.filterwarnings("ignore", category=UserWarning)

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "datos"
SALIDA = RAIZ / "index.html"
CENTRO_PERU = [-9.2, -75.0]


def mapa_base(location=CENTRO_PERU, zoom=5) -> folium.Map:
    return folium.Map(location=location, zoom_start=zoom, tiles="OpenStreetMap", control_scale=True)


def leyenda_html(titulo: str, items: list[tuple[str, str]]) -> folium.Element:
    filas = "".join(
        f'<div><span style="display:inline-block;width:14px;height:14px;background:{c};'
        f'border:1px solid #999;margin-right:6px;vertical-align:middle"></span>{escape(t)}</div>'
        for t, c in items
    )
    return folium.Element(
        f'<div style="position:fixed;bottom:24px;left:12px;z-index:9999;background:rgba(255,255,255,.92);'
        f'padding:8px 10px;border:1px solid #bbb;border-radius:4px;font:12px/1.5 sans-serif">'
        f"<b>{escape(titulo)}</b>{filas}</div>"
    )


# ---------- Mapa 2: calor ----------
def mapa_calor(con_coord: pd.DataFrame) -> folium.Map:
    m = mapa_base()
    HeatMap(con_coord[["lat", "lon"]].values.tolist(), radius=22, blur=18, min_opacity=0.35).add_to(m)
    return m


# ---------- Mapa 3: coropleta ----------
def mapa_coropleta(deptos: gpd.GeoDataFrame) -> folium.Map:
    d = deptos[["NAME_1", "compromisos", "geometry"]].copy()
    d["departamento"] = d["NAME_1"].str.replace(r"(?<=[a-zá-ú])(?=[A-Z])", " ", regex=True)  # "LaLibertad" -> "La Libertad"
    d["dato"] = d["compromisos"].map(lambda v: "Sin compromisos" if pd.isna(v) else f"{int(v)}")
    d["geometry"] = d.geometry.simplify(0.005, preserve_topology=True)

    cortes = [0] + mapa2_coropleta.CORTES
    colores = [matplotlib.colors.to_hex(c) for c in matplotlib.colormaps["YlOrRd"](np.linspace(0, 1, len(mapa2_coropleta.CORTES)))]

    def color(v):
        if pd.isna(v):
            return "#d0d0d0"
        for i, tope in enumerate(cortes[1:]):
            if v <= tope:
                return colores[i]
        return colores[-1]

    m = mapa_base()
    folium.GeoJson(
        d[["departamento", "dato", "compromisos", "geometry"]].to_json(),
        name="Compromisos por departamento",
        style_function=lambda f: {"fillColor": color(f["properties"]["compromisos"]), "color": "white",
                                  "weight": 1, "fillOpacity": 0.8},
        highlight_function=lambda f: {"weight": 3, "color": "#333"},
        tooltip=folium.GeoJsonTooltip(fields=["departamento", "dato"], aliases=["Departamento:", "Compromisos abiertos:"]),
    ).add_to(m)
    items = list(zip(mapa2_coropleta.ETIQUETAS, colores)) + [("Sin compromisos", "#d0d0d0")]
    m.get_root().html.add_child(leyenda_html("Compromisos abiertos", items))
    return m


# ---------- Mapa 4: Loreto ----------
def grilla_a_imagen(ruta: Path):
    """Reproyecta el raster a Web Mercator (EPSG:3857) y lo colorea (escala logarítmica)."""
    with rasterio.open(ruta) as r:
        transform, ancho, alto = calculate_default_transform(r.crs, "EPSG:3857", r.width, r.height, *r.bounds)
        dst = np.full((alto, ancho), np.nan, dtype="float32")
        reproject(rasterio.band(r, 1), dst, src_transform=r.transform, src_crs=r.crs, src_nodata=r.nodata,
                  dst_transform=transform, dst_crs="EPSG:3857", dst_nodata=np.nan, resampling=Resampling.nearest)
    # Límites en lat/lon para folium
    from pyproj import Transformer
    t = Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True)
    oeste, norte = t.transform(transform.c, transform.f)
    este, sur = t.transform(transform.c + transform.a * ancho, transform.f + transform.e * alto)

    valido = np.isfinite(dst) & (dst > 0)
    norma = matplotlib.colors.LogNorm(vmin=0.1, vmax=1000, clip=True)
    rgba = matplotlib.colormaps["magma_r"](norma(np.where(valido, dst, 0.1)))
    rgba[..., 3] = np.where(valido, 0.75, 0)
    return (rgba * 255).astype("uint8"), [[sur, oeste], [norte, este]]


def mapa_loreto() -> folium.Map:
    ind = pd.read_csv(RAIZ / "mapas" / "indicadores.csv", encoding="utf-8-sig")
    dist = gpd.read_file(DATOS / "gadm41_PER_3.json").query("NAME_1 == @mapa3_raster.DEPARTAMENTO")[["GID_3", "geometry"]]
    dist = dist.merge(ind, on="GID_3", how="inner")
    assert len(dist) == len(ind) == 47, f"se esperaban 47 distritos, hay {len(dist)}"
    dist["geometry"] = dist.geometry.simplify(0.002, preserve_topology=True)
    for c in ("distrito", "provincia"):  # "AltoAmazonas" -> "Alto Amazonas"
        dist[c] = dist[c].str.replace(r"(?<=[a-zá-ú])(?=[A-Z])", " ", regex=True)
    dist["cambio_txt"] = dist["cambio_pct"].map(lambda v: f"{v:+.1f} %")
    for c in ("pob_2000", "pob_2020"):
        dist[c + "_txt"] = dist[c].map(lambda v: f"{v:,.0f}".replace(",", " "))
    dist["dens_txt"] = dist["densidad_2020"].map(lambda v: f"{v:.2f}")
    cortes, colores = mapa3_raster.CORTES, mapa3_raster.COLORES

    def color(v):
        for i in range(len(cortes) - 1):
            if cortes[i] <= v < cortes[i + 1]:
                return colores[i]
        return colores[-1]

    c = dist.to_crs("EPSG:4326").union_all().centroid
    m = mapa_base(location=[c.y, c.x], zoom=6)

    img, limites = grilla_a_imagen(DATOS / f"{mapa3_raster.DEPARTAMENTO.lower()}_ppp_2020.tif")
    folium.raster_layers.ImageOverlay(img, bounds=limites, name="Población 2020 (grilla 1 km, WorldPop)",
                                      interactive=False, zindex=1).add_to(m)

    folium.GeoJson(
        dist[["distrito", "provincia", "pob_2000_txt", "pob_2020_txt", "cambio_txt", "dens_txt", "cambio_pct", "geometry"]].to_json(),
        name="Cambio de población 2000–2020 por distrito",
        show=False,
        style_function=lambda f: {"fillColor": color(f["properties"]["cambio_pct"]), "color": "white",
                                  "weight": 0.8, "fillOpacity": 0.8},
        highlight_function=lambda f: {"weight": 3, "color": "#333"},
        tooltip=folium.GeoJsonTooltip(
            fields=["distrito", "provincia", "pob_2000_txt", "pob_2020_txt", "cambio_txt", "dens_txt"],
            aliases=["Distrito:", "Provincia:", "Población 2000:", "Población 2020:", "Cambio:", "Densidad 2020 (hab/km²):"],
        ),
    ).add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)

    escala = matplotlib.colormaps["magma_r"]
    norma = matplotlib.colors.LogNorm(vmin=0.1, vmax=1000)
    items_grilla = [(t, matplotlib.colors.to_hex(escala(norma(v)))) for t, v in
                    [("menos de 1", 0.3), ("1 – 10", 3), ("10 – 100", 30), ("más de 100", 300)]]
    m.get_root().html.add_child(folium.Element(
        '<div style="position:fixed;bottom:24px;left:12px;z-index:9999;background:rgba(255,255,255,.92);'
        'padding:8px 10px;border:1px solid #bbb;border-radius:4px;font:12px/1.5 sans-serif;max-width:220px">'
        "<b>Grilla: habitantes por celda de ~1 km (2020)</b>"
        + "".join(f'<div><span style="display:inline-block;width:14px;height:14px;background:{c};border:1px solid #999;'
                  f'margin-right:6px;vertical-align:middle"></span>{t}</div>' for t, c in items_grilla)
        + '<div style="margin-top:6px"><b>Distritos: cambio 2000–2020</b></div>'
        + "".join(f'<div><span style="display:inline-block;width:14px;height:14px;background:{c};border:1px solid #999;'
                  f'margin-right:6px;vertical-align:middle"></span>{t}</div>' for t, c in zip(mapa3_raster.ETIQUETAS, colores))
        + "</div>"))
    return m, dist


# ---------- Tablero ----------
def incrustar(m: folium.Map, alto: int = 540) -> str:
    html = m.get_root().render()
    return f'<iframe class="mapa" style="height:{alto}px" srcdoc="{escape(html, quote=True)}" loading="lazy"></iframe>'


def main() -> None:
    df = mapa1_puntos.cargar()
    con_coord = df.dropna(subset=["lat", "lon"])
    assert len(con_coord) == len(df) == 506

    deptos, _, _ = mapa2_coropleta.departamentos_con_conteo()
    m4, dist = mapa_loreto()

    # Cifras clave
    top = deptos.sort_values("compromisos", ascending=False).iloc[0]
    con_datos = int(deptos["compromisos"].notna().sum())
    p0, p1 = dist["pob_2000"].sum(), dist["pob_2020"].sum()
    cifras = [
        (f"{len(df)}", "compromisos abiertos en espacios de diálogo (junio 2026)"),
        (f"{con_datos} de {len(deptos)}", "departamentos con al menos un compromiso"),
        (f"{int(top['compromisos'])}", f"compromisos en {top['NAME_1']}, el departamento con más ({top['compromisos'] / len(df) * 100:.0f} %)"),
        (f"{(p1 / p0 - 1) * 100:+.0f} %", f"población estimada de {mapa3_raster.DEPARTAMENTO}, 2000–2020 (WorldPop)"),
    ]

    secciones = [
        ("1. Compromisos abiertos",
         "Un punto por compromiso. Los números agrupan compromisos cercanos: haga clic o acérquese para separarlos.",
         mapa1_puntos.crear_mapa(con_coord)),
        ("2. Dónde se concentran",
         "Mapa de calor de los mismos 506 compromisos.",
         mapa_calor(con_coord)),
        ("3. Compromisos por departamento",
         "Pase el cursor sobre un departamento para ver cuántos compromisos tiene.",
         mapa_coropleta(deptos)),
        (f"4. {mapa3_raster.DEPARTAMENTO}: población y cambio por distrito",
         "Use el control de capas (arriba a la derecha) para prender o apagar la grilla de población 2020 "
         "y el cambio 2000–2020 por distrito. Pase el cursor sobre un distrito para ver sus cifras.",
         m4),
    ]

    tarjetas = "".join(f'<div class="cifra"><div class="valor">{escape(v)}</div><div class="texto">{escape(t)}</div></div>'
                       for v, t in cifras)
    bloques = "".join(f'<section><h2>{escape(t)}</h2><p>{escape(d)}</p>{incrustar(m)}</section>'
                      for t, d, m in secciones)

    pagina = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Compromisos en espacios de diálogo y población — Tablero</title>
<style>
  body {{ margin: 0; font-family: system-ui, -apple-system, "Segoe UI", sans-serif; color: #1f2933; background: #f5f6f8; }}
  main {{ max-width: 1100px; margin: 0 auto; padding: 28px 20px 40px; }}
  h1 {{ font-size: 1.7rem; margin: 0 0 4px; }}
  .bajada {{ color: #52606d; margin: 0 0 22px; }}
  .cifras {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; margin-bottom: 28px; }}
  .cifra {{ background: white; border-radius: 8px; padding: 16px 18px; box-shadow: 0 1px 3px rgba(0,0,0,.08); }}
  .valor {{ font-size: 2rem; font-weight: 700; color: #b4361e; font-variant-numeric: tabular-nums; }}
  .texto {{ font-size: .9rem; color: #52606d; margin-top: 4px; }}
  section {{ background: white; border-radius: 8px; padding: 16px 18px 18px; margin-bottom: 22px; box-shadow: 0 1px 3px rgba(0,0,0,.08); }}
  h2 {{ font-size: 1.15rem; margin: 0 0 4px; }}
  section p {{ margin: 0 0 12px; color: #52606d; font-size: .92rem; }}
  .mapa {{ width: 100%; border: 1px solid #d9dde3; border-radius: 6px; display: block; }}
  footer {{ font-size: .82rem; color: #52606d; border-top: 1px solid #d9dde3; padding-top: 14px; }}
  footer li {{ margin-bottom: 4px; }}
</style>
</head>
<body>
<main>
  <h1>Compromisos en espacios de diálogo y población</h1>
  <p class="bajada">Perú, compromisos abiertos a junio de 2026 · {escape(mapa3_raster.DEPARTAMENTO)}, población 2000–2020</p>
  <div class="cifras">{tarjetas}</div>
  {bloques}
  <footer>
    <b>Fuentes</b>
    <ul>
      <li>Compromisos Abiertos en Espacios de Diálogo, junio 2026. Plataforma Nacional de Datos Abiertos (datosabiertos.gob.pe).
          Se corrigieron las coordenadas de 42 filas (29 de Puno y 13 de Loreto); ver README.</li>
      <li>Límites de departamentos y distritos: GADM 4.1 (gadm.org). Lima Región y Lima Provincia fusionadas; Loreto con 47 distritos.</li>
      <li>Población: WorldPop, estimaciones de 1 km, 2000 y 2020, sin ajuste ONU (worldpop.org). Sirve para comparar, no para citar totales exactos.</li>
      <li>Mapas de fondo: © colaboradores de OpenStreetMap. Elaboración propia con Python y folium.</li>
    </ul>
  </footer>
</main>
</body>
</html>
"""
    SALIDA.write_text(pagina, encoding="utf-8")
    print("Cifras clave:")
    for v, t in cifras:
        print(f"  {v:>10}  {t}")
    print(f"Guardado en: {SALIDA} ({SALIDA.stat().st_size / 1024 / 1024:.1f} MB)")


if __name__ == "__main__":
    main()
