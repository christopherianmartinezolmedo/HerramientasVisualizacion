# HerramientasVisualizacion · Tablero del SIE de Banxico

Tablero en **Streamlit** que integra la API del **SIE de Banxico** con las cuatro series de la evaluación:

| Clave | Serie |
|---|---|
| `SF43718` | Tipo de cambio FIX (MXN/USD) |
| `SF61745` | Tasa objetivo de Banxico (%) |
| `SP68257` | UDIS (valor en pesos) |
| `SF43783` | TIIE a 28 días (%) |

## Ejecutar

```bash
pip install -r requirements.txt
streamlit run dashboard_evaluacion.py
```

**Token:** crea `.streamlit/secrets.toml` con la línea `banxico_token = "tu-token"`, o define la variable de entorno `BANXICO_TOKEN`. Puedes pedirlo gratis en https://www.banxico.org.mx/SieAPIRest/service/v1/token.
Sin token, el tablero arranca en **modo demo** con datos sintéticos y lo indica en pantalla.

## Archivos

| Archivo | Qué hace |
|---|---|
| `dashboard_evaluacion.py` | **Tablero principal** (Streamlit + Plotly) |
| `dashboard_banxico_lib.py` | Lógica de datos: consulta al SIE (`descargar`, `descargar_varias`) y datos demo |
| `generar_resultados.py` | Mismo análisis sin interfaz; guarda CSV y PNG en `resultados/` |
| `dashboard_banxico.py` | Versión anterior del tablero (una serie a la vez, matplotlib) |
| `evidencia/` | Capturas y video del tablero funcionando |

## Qué muestra el tablero

1. **Panorama:** indicadores de las 4 series (último valor y cambio en el periodo; las tasas en puntos base y los niveles en %) y una gráfica pequeña de cada una.
2. **Serie a detalle:** nivel con media móvil, cambio de un mes a otro, **volatilidad móvil** y distribución de los valores.
3. **Tasas de interés:** tasa objetivo contra TIIE y el **diferencial** entre ambas en pb, con el número de movimientos de la tasa objetivo.
4. **Relaciones:** correlación de las variaciones diarias, crecimiento comparado en base 100 y dispersión del tipo de cambio contra otra serie.
5. **Datos:** tabla, días N/E y descarga en CSV.

Detalles de la integración:
- Las cuatro series se traen en **una sola petición** al SIE, con caché de 1 hora.
- Se manejan los `N/E` y los errores 401 y de respuesta que no es JSON.
- Las comparaciones usan días hábiles, porque las tasas y la UDIS se publican también en fin de semana y el FIX no.

## Evidencia

Video del funcionamiento: [`evidencia/demo_dashboard.mp4`](evidencia/demo_dashboard.mp4)

| Panorama | Serie a detalle |
|---|---|
| ![](evidencia/01_panorama.png) | ![](evidencia/03_serie_detalle_FIX.png) |
| **Tasas de interés** | **Relaciones** |
| ![](evidencia/04_tasas_interes.png) | ![](evidencia/05_relaciones.png) |

> Las capturas y el video se grabaron en **modo demo** (datos sintéticos). Con un token válido, el tablero muestra los datos reales del SIE.

Fuente: SIE, Banco de México.

---
Comando pal git: `winget install --id Git.git -e --source winget`
