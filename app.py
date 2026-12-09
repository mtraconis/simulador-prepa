from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

DATA_DIR = Path(__file__).parent
UMBRAL_KM = 5
POBLACION_MINIMA = 200
RADIO_TIERRA_KM = 6371

ROJO = "#E0301E"  # localidades que siguen lejos
VERDE = "#1E9E4A"  # localidades que la prepa nueva acerca
AZUL = "#1F5FD1"  # preparatorias existentes
AMARILLO = "#F2C200"  # prepa nueva

st.set_page_config(page_title="¿Dónde pongo la próxima preparatoria?", layout="wide")
st.title("¿Dónde pongo la próxima preparatoria?")


@st.cache_data
def cargar_datos():
    localidades = pd.read_csv(DATA_DIR / "localidades_yucatan.csv")
    prepas = pd.read_csv(DATA_DIR / "preparatorias_yucatan.csv")
    localidades["etiqueta"] = localidades["localidad"] + ", " + localidades["municipio"]
    return localidades, prepas


def haversine_km(lat1, lon1, lat2, lon2):
    """Distancia en línea recta (km) sobre la Tierra; acepta arreglos de numpy."""
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = (
        np.sin((lat2 - lat1) / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    )
    return 2 * RADIO_TIERRA_KM * np.arcsin(np.sqrt(a))


localidades, prepas = cargar_datos()

radio_km = st.slider(
    "Una prepa queda lejos a partir de (km)",
    min_value=1,
    max_value=20,
    value=UMBRAL_KM,
)

opciones = sorted(
    localidades.loc[localidades["poblacion"] >= POBLACION_MINIMA, "etiqueta"]
)
eleccion = st.selectbox("¿En qué localidad pongo la prepa nueva?", opciones)
nueva = localidades.loc[localidades["etiqueta"] == eleccion].iloc[0]

# Distancia de cada localidad a la prepa nueva, y la más corta entre esa y la de hoy
km_a_nueva = haversine_km(localidades["lat"], localidades["lon"], nueva["lat"], nueva["lon"])
km_nuevo = np.minimum(localidades["km_prepa"], km_a_nueva)

lejos_hoy = localidades["km_prepa"] > radio_km
lejos_despues = km_nuevo > radio_km
acercadas = lejos_hoy & ~lejos_despues

jovenes_hoy = int(localidades.loc[lejos_hoy, "jovenes_15a17"].sum())
jovenes_despues = int(localidades.loc[lejos_despues, "jovenes_15a17"].sum())
jovenes_acercados = jovenes_hoy - jovenes_despues

col1, col2, col3 = st.columns(3)
col1.metric("Jóvenes lejos hoy", f"{jovenes_hoy:,}")
col2.metric(
    "Jóvenes lejos con la prepa nueva",
    f"{jovenes_despues:,}",
    delta=f"-{jovenes_acercados:,}",
    delta_color="inverse",
)
col3.metric("Jóvenes que acercaste", f"{jovenes_acercados:,}")


def capa(df, color, tamano):
    return pd.DataFrame(
        {"lat": df["lat"], "lon": df["lon"], "color": color, "tamano": tamano}
    )


siguen_lejos = localidades[lejos_despues]
puntos = pd.concat(
    [
        capa(prepas, AZUL, 300),
        capa(siguen_lejos, ROJO, 300 + 40 * np.sqrt(siguen_lejos["jovenes_15a17"])),
        # La prepa nueva va antes que las verdes: así no las tapa, porque
        # las localidades que acerca siempre quedan a pocos km de ella.
        capa(nueva.to_frame().T, AMARILLO, 12000),
        capa(localidades[acercadas], VERDE, 6000),
    ],
    ignore_index=True,
).dropna(subset=["lat", "lon"])
puntos[["lat", "lon", "tamano"]] = puntos[["lat", "lon", "tamano"]].astype(float)

st.map(puntos, latitude="lat", longitude="lon", color="color", size="tamano")
st.caption(
    f"🔴 Siguen a más de {radio_km} km · 🟢 Las acercó la prepa nueva · "
    f"🔵 Preparatorias · 🟡 Prepa nueva en {eleccion}. Distancias en línea recta."
)
