from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

DATA_DIR = Path(__file__).parent
UMBRAL_KM = 5

st.set_page_config(page_title="¿Dónde pongo la próxima preparatoria?", layout="wide")
st.title("¿Dónde pongo la próxima preparatoria?")


@st.cache_data
def cargar_datos():
    localidades = pd.read_csv(DATA_DIR / "localidades_yucatan.csv")
    prepas = pd.read_csv(DATA_DIR / "preparatorias_yucatan.csv")
    return localidades, prepas


localidades, prepas = cargar_datos()

radio_km = st.slider(
    "Una prepa queda lejos a partir de (km)",
    min_value=1,
    max_value=20,
    value=UMBRAL_KM,
)

lejanas = localidades[localidades["km_prepa"] > radio_km]

col1, col2, col3 = st.columns(3)
col1.metric(
    f"Jóvenes de 15 a 17 que viven a más de {radio_km} km",
    f"{int(lejanas['jovenes_15a17'].sum()):,}",
)
col2.metric(f"Localidades a más de {radio_km} km", f"{len(lejanas):,}")
col3.metric("Preparatorias", f"{len(prepas):,}")

puntos = pd.concat(
    [
        pd.DataFrame(
            {
                "lat": lejanas["lat"],
                "lon": lejanas["lon"],
                "color": "#E0301E",  # rojo: localidades lejanas
                "tamano": 300 + 40 * np.sqrt(lejanas["jovenes_15a17"]),
            }
        ),
        pd.DataFrame(
            {
                "lat": prepas["lat"],
                "lon": prepas["lon"],
                "color": "#1F5FD1",  # azul: preparatorias
                "tamano": 300,
            }
        ),
    ],
    ignore_index=True,
).dropna(subset=["lat", "lon"])

st.map(puntos, latitude="lat", longitude="lon", color="color", size="tamano")
st.caption(
    f"🔴 Localidades a más de {radio_km} km de una preparatoria · 🔵 Preparatorias. "
    "Distancias en línea recta."
)
