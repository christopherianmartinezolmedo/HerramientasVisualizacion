# Tablero de la evaluación: SIE de Banxico en Streamlit
# Herramientas de Visualización · IDIA224 · Unidad III
#
# Integra la lógica de dashboard_banxico_lib.py (la que usa
# generar_resultados.py) en un tablero interactivo.
#
#     pip install -r requirements.txt
#     streamlit run dashboard_evaluacion.py
#
# Token: .streamlit/secrets.toml con  banxico_token = "tu-token"
# (o la variable de entorno BANXICO_TOKEN). Sin token, el tablero
# arranca en MODO DEMO con datos sintéticos y lo avisa en pantalla.

import os
from datetime import date, datetime

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import dashboard_banxico_lib as lib

st.set_page_config(page_title="Banxico · Tablero de la evaluación",
                   page_icon="📈", layout="wide")

GRIS, AZUL, ROJO, AZUL_POS = lib.GRIS, lib.AZUL, lib.ROJO, lib.AZUL_POS
CUALI = ["#E69F00", "#56B4E9", "#009E73", "#0072B2"]
COLOR = dict(zip(lib.SERIES, CUALI))

# Las tasas se comparan en puntos base; los niveles (FIX, UDIS) en %.
ES_TASA = {"SF43718": False, "SF61745": True, "SP68257": False, "SF43783": True}
CORTO = {"SF43718": "FIX", "SF61745": "Tasa objetivo", "SP68257": "UDIS",
         "SF43783": "TIIE 28"}


# ─── Token y datos ─────────────────────────────────────────────────────
def leer_token():
    try:
        if "banxico_token" in st.secrets:
            return str(st.secrets["banxico_token"]).strip()
    except Exception:
        pass
    return (os.environ.get("BANXICO_TOKEN") or "").strip() or None


@st.cache_data(ttl=3600, show_spinner="Consultando el SIE de Banxico...")
def cargar(ini, fin, tk):
    claves = list(lib.SERIES)
    if tk:
        return (*lib.descargar_varias(claves, ini, fin, tk), "Banxico SIE")
    return (*lib.demo_varias(claves, ini, fin), "DEMO (sintéticos)")


def cambio(s, tasa):
    """Variación diaria: pb para tasas, % para niveles."""
    return s.diff() * 100 if tasa else s.pct_change() * 100


def unidad_cambio(tasa):
    return "pb" if tasa else "%"


def estilo(fig, alto=340):
    fig.update_layout(height=alto, margin=dict(l=10, r=10, t=40, b=10),
                      legend=dict(orientation="h", y=1.08, x=0),
                      hovermode="x unified", template="plotly_white")
    return fig


# ─── Barra lateral ─────────────────────────────────────────────────────
TOKEN = leer_token()
with st.sidebar:
    st.header("Parámetros")
    ini = st.date_input("Desde", date(2023, 1, 1))
    fin = st.date_input("Hasta", date.today())
    ventana = st.slider("Ventana móvil (días)", 5, 120, 30)
    if st.button("🔄 Volver a consultar"):
        st.cache_data.clear()
        st.rerun()
    st.divider()
    st.caption("🟢 Token detectado" if TOKEN else "🟠 Sin token: modo demo")
    st.caption("Fuente: SIE, Banco de México")

if ini >= fin:
    st.error("La fecha inicial debe ser anterior a la final.")
    st.stop()

try:
    df, faltantes, fuente = cargar(ini.isoformat(), fin.isoformat(), TOKEN)
except PermissionError as e:
    st.error(str(e))
    st.stop()
except Exception as e:
    st.error(f"No se pudo consultar el SIE: {e}")
    st.stop()

# Días hábiles comunes: las tasas se repiten en fin de semana y el FIX no.
habiles = df[df.index.dayofweek < 5].ffill()

st.title("📈 Indicadores financieros de México")
st.caption(f"Fuente: {fuente} · del {ini:%d/%m/%Y} al {fin:%d/%m/%Y} · "
           f"consultado el {datetime.now():%d/%m/%Y %H:%M}")
if not TOKEN:
    st.warning("No se encontró el token de Banxico: los valores son "
               "**sintéticos** y solo sirven para probar el tablero.")

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["Panorama", "Serie a detalle", "Tasas de interés", "Relaciones", "Datos"])


# ─── 1. Panorama ───────────────────────────────────────────────────────
with tab1:
    cols = st.columns(4)
    for col, clave in zip(cols, lib.SERIES):
        s = df[clave].dropna()
        if s.empty:
            col.metric(CORTO[clave], "sin datos")
            continue
        tasa = ES_TASA[clave]
        delta = ((s.iloc[-1] - s.iloc[0]) * 100 if tasa
                 else (s.iloc[-1] / s.iloc[0] - 1) * 100)
        sufijo = "%" if tasa else ""
        col.metric(lib.SERIES[clave], f"{s.iloc[-1]:,.4f}{sufijo}",
                   f"{delta:+,.1f} {unidad_cambio(tasa)} en el periodo",
                   delta_color="off" if clave == "SP68257" else "normal",
                   border=True)

    st.subheader("Las cuatro series en el periodo")
    c1, c2 = st.columns(2)
    for i, clave in enumerate(lib.SERIES):
        s = df[clave].dropna()
        fig = go.Figure(go.Scatter(x=s.index, y=s, line=dict(color=COLOR[clave], width=2),
                                   name=CORTO[clave]))
        fig.add_hline(y=s.mean(), line_dash="dash", line_color=ROJO, line_width=1,
                      annotation_text="promedio", annotation_font_size=10)
        fig.update_layout(title=lib.SERIES[clave], showlegend=False)
        (c1 if i % 2 == 0 else c2).plotly_chart(estilo(fig, 260), width="stretch")


# ─── 2. Serie a detalle ────────────────────────────────────────────────
with tab2:
    clave = st.selectbox("Serie", list(lib.SERIES),
                         format_func=lambda k: f"{k} · {lib.SERIES[k]}")
    tasa = ES_TASA[clave]
    s = df[clave].dropna()
    if clave != "SP68257":          # la UDIS sí se publica todos los días
        s = s[s.index.dayofweek < 5]
    u = unidad_cambio(tasa)

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Último dato", f"{s.iloc[-1]:,.4f}")
    k2.metric(f"Máximo ({s.idxmax():%d/%m/%Y})", f"{s.max():,.4f}")
    k3.metric(f"Mínimo ({s.idxmin():%d/%m/%Y})", f"{s.min():,.4f}")
    k4.metric("Promedio", f"{s.mean():,.4f}")
    k5.metric("Días N/E", faltantes.get(clave, 0))

    fig = go.Figure()
    fig.add_scatter(x=s.index, y=s, name="Observado", line=dict(color=GRIS, width=1))
    fig.add_scatter(x=s.index, y=s.rolling(ventana).mean(),
                    name=f"Media móvil {ventana} d", line=dict(color=AZUL, width=2.5))
    fig.add_hline(y=s.mean(), line_dash="dash", line_color=ROJO, line_width=1,
                  annotation_text="promedio")
    fig.update_layout(title=f"{lib.SERIES[clave]}: nivel y tendencia")
    st.plotly_chart(estilo(fig, 380), width="stretch")

    a, b = st.columns(2)
    with a:
        mensual = s.resample("ME").last()
        cm = (mensual.diff() * 100 if tasa else mensual.pct_change() * 100).dropna()
        fig = go.Figure(go.Bar(x=cm.index, y=cm,
                               marker_color=[ROJO if v > 0 else AZUL_POS for v in cm],
                               hovertemplate=f"%{{y:+.2f}} {u}<extra></extra>"))
        fig.add_hline(y=0, line_color="gray", line_width=1)
        fig.update_layout(title=f"Cambio de un mes a otro ({u})", hovermode="closest")
        st.plotly_chart(estilo(fig), width="stretch")
        st.caption("Rojo: subió · Azul: bajó (valor de cierre de cada mes).")
    with b:
        var = cambio(s, tasa)
        vol = var.rolling(ventana).std()
        fig = go.Figure(go.Scatter(x=vol.index, y=vol, line=dict(color=AZUL, width=2),
                                   name="Volatilidad"))
        if vol.notna().any():
            fig.add_hline(y=vol.median(), line_dash="dash", line_color=ROJO,
                          line_width=1, annotation_text="mediana")
        fig.update_layout(title=f"Volatilidad móvil ({ventana} d, {u})")
        st.plotly_chart(estilo(fig), width="stretch")
        st.caption("Desviación estándar de la variación diaria: los picos "
                   "marcan episodios de estrés.")

    fig = px.histogram(s, nbins=30, color_discrete_sequence=[AZUL_POS])
    fig.add_vline(x=s.mean(), line_dash="dash", line_color=ROJO, annotation_text="promedio")
    fig.add_vline(x=s.iloc[-1], line_color="black", annotation_text="último")
    fig.update_layout(title="Distribución de los valores del periodo", showlegend=False,
                      xaxis_title="Valor", yaxis_title="Días", hovermode="closest")
    st.plotly_chart(estilo(fig, 300), width="stretch")


# ─── 3. Tasas de interés ───────────────────────────────────────────────
with tab3:
    st.markdown("La **TIIE a 28 días** es la tasa a la que se prestan los bancos; "
                "la **tasa objetivo** la fija Banxico. El diferencial muestra qué tan "
                "pegado está el mercado a la política monetaria.")
    t = habiles[["SF61745", "SF43783"]].dropna()
    fig = go.Figure()
    fig.add_scatter(x=t.index, y=t["SF61745"], name="Tasa objetivo",
                    line=dict(color=COLOR["SF61745"], width=2.5, shape="hv"))
    fig.add_scatter(x=t.index, y=t["SF43783"], name="TIIE 28 días",
                    line=dict(color=COLOR["SF43783"], width=2))
    fig.update_layout(title="Tasa objetivo vs TIIE (%)")
    st.plotly_chart(estilo(fig, 360), width="stretch")

    dif = (t["SF43783"] - t["SF61745"]) * 100
    fig = go.Figure(go.Scatter(x=dif.index, y=dif, fill="tozeroy",
                               line=dict(color=AZUL, width=1.5), name="Diferencial"))
    fig.add_hline(y=0, line_color="gray", line_width=1)
    fig.update_layout(title="Diferencial TIIE − tasa objetivo (puntos base)")
    st.plotly_chart(estilo(fig, 280), width="stretch")

    m1, m2, m3 = st.columns(3)
    m1.metric("Diferencial actual", f"{dif.iloc[-1]:+.1f} pb")
    m2.metric("Diferencial promedio", f"{dif.mean():+.1f} pb")
    cambios = int((t["SF61745"].diff().abs() > 1e-9).sum())
    m3.metric("Movimientos de la tasa objetivo", cambios)


# ─── 4. Relaciones ─────────────────────────────────────────────────────
with tab4:
    a, b = st.columns([1, 1])
    variaciones = pd.DataFrame({CORTO[c]: cambio(habiles[c], ES_TASA[c])
                                for c in lib.SERIES}).dropna()
    with a:
        corr = variaciones.corr()
        fig = px.imshow(corr, text_auto=".2f", zmin=-1, zmax=1,
                        color_continuous_scale="RdBu_r", aspect="auto")
        fig.update_layout(title="Correlación de las variaciones diarias")
        st.plotly_chart(estilo(fig, 380), width="stretch")
        st.caption("Escala divergente: aquí el 0 sí tiene significado "
                   "(sin relación).")
    with b:
        base = habiles.dropna()
        base100 = base / base.iloc[0] * 100
        fig = go.Figure()
        for c in lib.SERIES:
            fig.add_scatter(x=base100.index, y=base100[c], name=CORTO[c],
                            line=dict(color=COLOR[c], width=2))
        fig.add_hline(y=100, line_color="gray", line_width=1)
        fig.update_layout(title="Crecimiento comparado (base 100 = primer día)")
        st.plotly_chart(estilo(fig, 380), width="stretch")

    x = st.selectbox("Comparar el tipo de cambio contra", ["SF43783", "SF61745", "SP68257"],
                     format_func=lambda k: lib.SERIES[k])
    par = habiles[["SF43718", x]].dropna().resample("W").last()
    fig = px.scatter(par, x=x, y="SF43718", color=par.index.year.astype(str),
                     color_discrete_sequence=CUALI,
                     labels={x: lib.SERIES[x], "SF43718": lib.SERIES["SF43718"],
                             "color": "Año"})
    fig.update_layout(title="Tipo de cambio vs otra serie (cierre semanal)",
                      hovermode="closest")
    st.plotly_chart(estilo(fig, 360), width="stretch")


# ─── 5. Datos ──────────────────────────────────────────────────────────
with tab5:
    tabla = df.rename(columns=CORTO)
    tabla.index = tabla.index.date
    tabla.index.name = "Fecha"
    st.write("Días marcados como N/E por serie:", {CORTO[k]: v for k, v in faltantes.items()})
    st.dataframe(tabla, width="stretch")
    resumen = pd.DataFrame({
        "serie": list(lib.SERIES), "nombre": list(lib.SERIES.values()),
        "n": [df[c].count() for c in lib.SERIES],
        "ultimo": [df[c].dropna().iloc[-1] for c in lib.SERIES],
        "max": [df[c].max() for c in lib.SERIES],
        "min": [df[c].min() for c in lib.SERIES],
        "promedio": [df[c].mean() for c in lib.SERIES],
    })
    st.subheader("Resumen")
    st.dataframe(resumen, width="stretch", hide_index=True)
    c1, c2 = st.columns(2)
    c1.download_button("⬇️ Descargar series (CSV)", tabla.to_csv().encode("utf-8"),
                       f"banxico_{ini}_{fin}.csv", "text/csv")
    c2.download_button("⬇️ Descargar resumen (CSV)",
                       resumen.to_csv(index=False).encode("utf-8"),
                       "resumen.csv", "text/csv")
