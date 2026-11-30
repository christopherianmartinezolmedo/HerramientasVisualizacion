"""Lógica de datos sin interfaz (para generar_resultados.py)."""
import os
import numpy as np
import pandas as pd
import requests

GRIS, AZUL, ROJO, AZUL_POS = "#B9C3D1", "#1C4C9A", "#B2182B", "#2166AC"
SIE = "https://www.banxico.org.mx/SieAPIRest/service/v1/series"
SERIES = {
    "SF43718": "Tipo de cambio FIX (MXN/USD)",
    "SF61745": "Tasa objetivo de Banxico (%)",
    "SP68257": "UDIS (valor en pesos)",
    "SF43783": "TIIE a 28 días (%)",
}
BASES = {"SF43718": 18, "SF61745": 10, "SP68257": 7.5, "SF43783": 10.2}

def token():
    return os.environ.get("BANXICO_TOKEN")

def descargar(serie, ini, fin, tk):
    r = requests.get(f"{SIE}/{serie}/datos/{ini}/{fin}", headers={"Bmx-Token": tk}, timeout=30)
    r.raise_for_status()
    df = pd.DataFrame(r.json()["bmx"]["series"][0].get("datos", []))
    df["fecha"] = pd.to_datetime(df["fecha"], format="%d/%m/%Y")
    df["dato"] = pd.to_numeric(df["dato"].str.replace(",", ""), errors="coerce")
    return df.dropna().set_index("fecha")["dato"]

def datos_demo(serie, ini, fin):
    """Datos SINTÉTICOS (no reales) con el comportamiento típico de cada serie."""
    idx = pd.bdate_range(ini, fin)
    n = len(idx)
    rng = np.random.default_rng(list(SERIES).index(serie))
    if serie == "SF43718":       # tipo de cambio: caminata aleatoria
        v = BASES[serie] * np.exp(np.cumsum(rng.normal(0, 0.005, n)))
    elif serie == "SP68257":     # UDIS: crece con la inflación (~4.5 % anual)
        v = BASES[serie] * (1.045 ** (np.arange(n) / 260))
    else:                        # tasas: escalones de 25 pb cada ~6 semanas
        obj = _tasa_objetivo(n)
        v = obj if serie == "SF61745" else (obj + 0.25 + rng.normal(0, 0.02, n).cumsum() * 0.1
                                                   + rng.normal(0, 0.015, n))
    return pd.Series(v, index=idx)


def _tasa_objetivo(n):
    rng = np.random.default_rng(7)
    v, nivel = np.empty(n), BASES["SF61745"] + 1
    for i in range(n):
        if i % 30 == 15:
            nivel += rng.choice([-0.25, -0.25, 0, 0.25])
        v[i] = nivel
    return v


# ─── Integración con el tablero de Streamlit (dashboard_evaluacion.py) ──
def descargar_varias(claves, ini, fin, tk):
    """Trae varias series en UNA sola petición al SIE.

    Devuelve un DataFrame ancho (una columna por clave) y un dict con los
    días marcados como N/E por serie.
    """
    r = requests.get(
        f"{SIE}/{','.join(claves)}/datos/{ini}/{fin}",
        headers={"Bmx-Token": tk, "Accept": "application/json"},
        timeout=60,
    )
    if r.status_code == 401:
        raise PermissionError("El token no fue aceptado por el SIE.")
    r.raise_for_status()
    if "json" not in (r.headers.get("Content-Type") or ""):
        raise ValueError("El SIE no devolvió JSON (revisa el token o las claves).")
    columnas, faltantes = {}, {}
    for s in r.json()["bmx"]["series"]:
        datos = pd.DataFrame(s.get("datos", []))
        if datos.empty:
            continue
        faltantes[s["idSerie"]] = int((datos["dato"] == "N/E").sum())
        datos["fecha"] = pd.to_datetime(datos["fecha"], format="%d/%m/%Y")
        datos["dato"] = pd.to_numeric(datos["dato"].str.replace(",", ""), errors="coerce")
        columnas[s["idSerie"]] = datos.dropna().set_index("fecha")["dato"]
    if not columnas:
        raise ValueError("Ninguna serie devolvió datos en ese rango.")
    return pd.DataFrame(columnas).sort_index(), faltantes


def demo_varias(claves, ini, fin):
    """Versión sintética de descargar_varias (sin token, NO son datos reales)."""
    return pd.DataFrame({c: datos_demo(c, ini, fin) for c in claves}), {c: 0 for c in claves}
