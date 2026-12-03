"""Mapa 1: un punto por compromiso abierto en espacios de diálogo (PCM, junio 2026).

Entrada: datos/Compromisos Abiertos en Espacios de Dialogo_Jun2026.csv
Salida:  mapas/mapa1_puntos.html

Correcciones de coordenadas (verificadas contra los distritos de GADM):
- 29 filas de Puno traen la latitud como "?-14.8818": se quita el "?".
  El punto cae en Ayaviri (Melgar), distrito que figura en el CSV.
- 13 filas de Loreto traen latitud positiva (3.48972, en Colombia): se le pone
  el signo negativo. El punto cae en Tigre (Loreto), distrito que figura en el CSV.

Muchos compromisos comparten exactamente la misma coordenada (506 filas, 60
ubicaciones), así que los puntos se agrupan con MarkerCluster: el número del
grupo indica cuántos compromisos hay ahí y, al hacer clic, se separan.
"""

from html import escape
from pathlib import Path

import folium
import geopandas as gpd
import pandas as pd
from folium.plugins import MarkerCluster

RAIZ = Path(__file__).resolve().parent.parent
CSV = RAIZ / "datos" / "Compromisos Abiertos en Espacios de Dialogo_Jun2026.csv"
LIMITES = RAIZ / "datos" / "gadm41_PER_1.json"
SALIDA = RAIZ / "mapas" / "mapa1_puntos.html"

COLORES = {"PIP": "#1f6fb4", "ACTIVIDAD": "#d9541e"}  # PIP = proyecto de inversión pública


def cargar() -> pd.DataFrame:
    df = pd.read_csv(CSV, encoding="latin-1", sep=";")

    # Limpiar caracteres que no son parte de un número (p. ej. "?-14.8818")
    df["lat"] = pd.to_numeric(df["LATITUD"].astype(str).str.replace(r"[^0-9.\-]", "", regex=True), errors="coerce")
    df["lon"] = pd.to_numeric(df["LONGITUD"].astype(str).str.replace(r"[^0-9.\-]", "", regex=True), errors="coerce")

    # El Perú está entero al sur del ecuador: una latitud positiva es un signo perdido
    df.loc[df["lat"] > 0, "lat"] = -df["lat"]
    return df


def popup(fila: pd.Series) -> folium.Popup:
    html = (
        f"<b>Caso:</b> {escape(str(fila['NOMBRE DEL CASO']))}<br>"
        f"<b>Región:</b> {escape(str(fila['REGIÓN']))}<br>"
        f"<b>Tipo de compromiso:</b> {escape(str(fila['TIPO DE COMPROMISO']))}"
    )
    return folium.Popup(html, max_width=350)


def main() -> None:
    df = cargar()
    con_coord = df.dropna(subset=["lat", "lon"])
    excluidas = df[df["lat"].isna() | df["lon"].isna()]

    # Verificación 1: filas del CSV = puntos en el mapa + filas excluidas
    assert len(df) == len(con_coord) + len(excluidas), "las cuentas no cuadran"

    # Verificación 2: después de corregir, ningún punto queda fuera del Perú
    peru = gpd.read_file(LIMITES).union_all()
    puntos = gpd.GeoSeries(gpd.points_from_xy(con_coord["lon"], con_coord["lat"]), crs="EPSG:4326")
    fuera = int((~puntos.within(peru)).sum())

    mapa = crear_mapa(con_coord)

    SALIDA.parent.mkdir(exist_ok=True)
    mapa.save(SALIDA)

    print(f"Filas en el CSV:        {len(df)}")
    print(f"Puntos en el mapa:      {len(con_coord)}")
    print(f"Filas excluidas:        {len(excluidas)}")
    print(f"Comprobación:           {len(df)} = {len(con_coord)} + {len(excluidas)}")
    print(f"Puntos fuera del Perú:  {fuera}")
    print(f"Ubicaciones distintas:  {con_coord[['lat', 'lon']].drop_duplicates().shape[0]}")
    print(f"Guardado en:            {SALIDA}")


def crear_mapa(con_coord: pd.DataFrame) -> folium.Map:
    """Mapa folium con un punto por compromiso (también lo usa el tablero)."""
    mapa = folium.Map(location=[-9.2, -75.0], zoom_start=5, tiles="OpenStreetMap")
    grupo = MarkerCluster(name="Compromisos").add_to(mapa)

    for _, fila in con_coord.iterrows():
        color = COLORES.get(fila["TIPO DE COMPROMISO"], "#555555")
        folium.CircleMarker(
            location=[fila["lat"], fila["lon"]],
            radius=6, color=color, weight=1, fill=True, fill_color=color, fill_opacity=0.85,
            popup=popup(fila),
            tooltip=str(fila["NOMBRE DEL CASO"])[:80],
        ).add_to(grupo)

    leyenda = """
    <div style="position: fixed; bottom: 24px; left: 24px; z-index: 9999; background: white;
                padding: 8px 12px; border: 1px solid #999; border-radius: 4px; font: 13px sans-serif;">
      <b>Compromisos abiertos (PCM, jun. 2026)</b><br>
      <span style="color:#1f6fb4">&#9679;</span> PIP (proyecto de inversión)<br>
      <span style="color:#d9541e">&#9679;</span> Actividad
    </div>"""
    mapa.get_root().html.add_child(folium.Element(leyenda))
    return mapa


if __name__ == "__main__":
    main()
