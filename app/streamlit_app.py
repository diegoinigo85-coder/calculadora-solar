"""
streamlit_app.py — Interfaz web del Motor FV
Motor FV | Diego

Correr con: streamlit run app/streamlit_app.py
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

from core import energy, thermal, string_design, inverter, cable, protections, shading, economics, validation

# ─────────────────────────────────────────────────────────────────────────────
# CONFIGURACIÓN DE PÁGINA
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Motor FV — Dimensionamiento On-Grid",
    page_icon="☀️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("☀️ Motor FV — Dimensionamiento On-Grid (CFE)")
st.caption("Diego · Ingeniería Fotovoltaica + Python · Nivel 1")

# ─────────────────────────────────────────────────────────────────────────────
# CARGA DE CATÁLOGOS
# ─────────────────────────────────────────────────────────────────────────────
DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")

@st.cache_data
def cargar_paneles():
    return pd.read_csv(os.path.join(DATA_DIR, "panels.csv"))

@st.cache_data
def cargar_inversores():
    return pd.read_csv(os.path.join(DATA_DIR, "inverters.csv"))

df_paneles = cargar_paneles()
df_inversores = cargar_inversores()

# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR — ENTRADAS
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("📋 Datos de entrada")

    # ── 1. Consumo ────────────────────────────────────────────────────────────
    st.subheader("1. Consumo del cliente")
    modo_consumo = st.radio(
        "Modo de captura",
        ["Consumo anual directo", "12 meses individuales"],
        index=0,
    )

    if modo_consumo == "Consumo anual directo":
        E_anual_input = st.number_input("Consumo anual (kWh/año)", min_value=100.0, value=18000.0, step=100.0)
        consumos_mensuales = [E_anual_input / 12] * 12
    else:
        st.caption("Ingresa el consumo de cada mes en kWh:")
        meses = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
        consumos_mensuales = []
        cols = st.columns(2)
        for i, mes in enumerate(meses):
            with cols[i % 2]:
                c = st.number_input(mes, min_value=0.0, value=1500.0, step=50.0, key=f"mes_{i}")
                consumos_mensuales.append(c)

    offset_pct = st.slider("Offset de compensación (%)", min_value=50, max_value=100, value=100, step=5)

    # ── 2. Sitio ──────────────────────────────────────────────────────────────
    st.subheader("2. Datos del sitio")
    col1, col2 = st.columns(2)
    with col1:
        latitud = st.number_input("Latitud (°)", value=20.6, step=0.1)
        HSP = st.number_input("HSP (h/día)", min_value=1.0, max_value=10.0, value=5.5, step=0.1)
        T_min = st.number_input("T mínima (°C)", value=5.0, step=1.0)
    with col2:
        longitud = st.number_input("Longitud (°)", value=-100.4, step=0.1)
        T_max = st.number_input("T máxima (°C)", value=35.0, step=1.0)
        altitud = st.number_input("Altitud (msnm)", value=1800.0, step=100.0)

    PR = st.slider("Performance Ratio (PR)", min_value=0.65, max_value=0.90, value=0.80, step=0.01)

    # ── 3. Panel FV ───────────────────────────────────────────────────────────
    st.subheader("3. Módulo FV")
    panel_modo = st.radio("Selección de panel", ["Catálogo", "Manual"], index=0, horizontal=True)

    if panel_modo == "Catálogo":
        panel_nombre = st.selectbox("Panel", df_paneles["nombre"].tolist())
        fila_panel = df_paneles[df_paneles["nombre"] == panel_nombre].iloc[0]
        panel = {
            "nombre": fila_panel["nombre"],
            "P_mod_W": float(fila_panel["P_mod_W"]),
            "Voc": float(fila_panel["Voc"]),
            "Vmp": float(fila_panel["Vmp"]),
            "Isc": float(fila_panel["Isc"]),
            "Imp": float(fila_panel["Imp"]),
            "beta_Voc_pct": float(fila_panel["beta_Voc_pct"]),
            "beta_Vmp_pct": float(fila_panel["beta_Vmp_pct"]),
            "NOCT": float(fila_panel["NOCT"]),
            "largo_m": float(fila_panel["largo_m"]),
            "ancho_m": float(fila_panel["ancho_m"]),
        }
    else:
        panel = {
            "nombre": "Personalizado",
            "P_mod_W": st.number_input("Pmod (W)", value=580.0),
            "Voc": st.number_input("Voc (V)", value=49.8),
            "Vmp": st.number_input("Vmp (V)", value=41.8),
            "Isc": st.number_input("Isc (A)", value=14.73),
            "Imp": st.number_input("Imp (A)", value=13.88),
            "beta_Voc_pct": st.number_input("β Voc (%/°C)", value=-0.25),
            "beta_Vmp_pct": st.number_input("β Vmp (%/°C)", value=-0.29),
            "NOCT": st.number_input("NOCT (°C)", value=43.0),
            "largo_m": st.number_input("Largo panel (m)", value=2.256),
            "ancho_m": st.number_input("Ancho panel (m)", value=1.134),
        }

    # ── 4. Inversor ───────────────────────────────────────────────────────────
    st.subheader("4. Inversor")
    inv_modo = st.radio("Selección de inversor", ["Catálogo", "Manual"], index=0, horizontal=True)

    if inv_modo == "Catálogo":
        inv_nombre = st.selectbox("Inversor", df_inversores["nombre"].tolist())
        fila_inv = df_inversores[df_inversores["nombre"] == inv_nombre].iloc[0]
        inv = {
            "nombre": fila_inv["nombre"],
            "P_ac_kW": float(fila_inv["P_ac_kW"]),
            "Vdc_max": float(fila_inv["Vdc_max"]),
            "Vmppt_min": float(fila_inv["Vmppt_min"]),
            "Vmppt_max": float(fila_inv["Vmppt_max"]),
            "I_mppt_max": float(fila_inv["I_mppt_max"]),
            "n_mppt": int(fila_inv["n_mppt"]),
        }
    else:
        inv = {
            "nombre": "Personalizado",
            "P_ac_kW": st.number_input("Potencia AC (kW)", value=15.0),
            "Vdc_max": st.number_input("Vdc máx (V)", value=1000.0),
            "Vmppt_min": st.number_input("MPPT mín (V)", value=150.0),
            "Vmppt_max": st.number_input("MPPT máx (V)", value=800.0),
            "I_mppt_max": st.number_input("I MPPT máx (A)", value=18.0),
            "n_mppt": st.number_input("Núm. MPPT", value=2, min_value=1),
        }

    # ── 5. Eléctrico ──────────────────────────────────────────────────────────
    st.subheader("5. Eléctrico")
    col1, col2 = st.columns(2)
    with col1:
        longitud_dc_m = st.number_input("Longitud cable DC (m)", value=20.0, step=5.0)
        V_ac_LL = st.number_input("Voltaje AC L-L (V)", value=220.0)
    with col2:
        longitud_ac_m = st.number_input("Longitud cable AC (m)", value=15.0, step=5.0)
        tarifa_kwh = st.number_input("Tarifa CFE ($/kWh)", value=3.50, step=0.10)

    # ── 6. Económico ──────────────────────────────────────────────────────────
    st.subheader("6. Económico")
    CAPEX = st.number_input("CAPEX estimado ($)", value=250000.0, step=10000.0)
    tilt_deg = st.slider("Inclinación paneles (°)", min_value=5, max_value=45, value=20)

    estrategia_ns = st.selectbox(
        "Estrategia de selección Ns",
        ["maximo", "minimo", "optimo"],
        index=0,
        help="maximo=menos strings, minimo=más margen térmico, optimo=Np más cercano a entero",
    )

    calcular = st.button("⚡ Calcular sistema", type="primary", use_container_width=True)

# ─────────────────────────────────────────────────────────────────────────────
# CÁLCULO DEL MOTOR
# ─────────────────────────────────────────────────────────────────────────────
if calcular:
    try:
        # 1. Energía
        res_consumo = energy.calcular_consumo(consumos_mensuales)
        res_potencia = energy.calcular_potencia_fv(
            res_consumo["E_diaria_kWh"], HSP, PR, offset=offset_pct / 100
        )
        res_modulos = energy.calcular_numero_modulos(res_potencia["P_FV_W"], panel["P_mod_W"])

        # 2. Térmico
        res_termico = thermal.resumen_termico(panel, T_min, T_max, inv)

        # 3. String design
        res_string = string_design.seleccionar_ns(
            res_modulos["N_mod"],
            res_termico["Ns_min"],
            res_termico["Ns_max_efectivo"],
            preferir=estrategia_ns,
        )
        res_potencia_real = string_design.calcular_potencia_real(
            res_string["N_mod_real"], panel["P_mod_W"]
        )

        # 4. Inversor
        res_inv = inverter.validar_inversor_completo(
            panel, inv, res_termico, res_string,
            res_potencia_real["P_instalada_kWp"],
        )

        # 5. Cables — Vstring nominal = Vmp × Ns
        V_string_nom = round(panel["Vmp"] * res_string["Ns"], 2)
        res_cables = cable.calcular_cables_sistema(
            panel, inv, res_string,
            longitud_dc_m, longitud_ac_m,
            V_string_nom, V_ac_LL,
        )

        # 6. Protecciones
        res_prot = protections.calcular_protecciones_sistema(
            panel,
            res_cables["corriente_diseno_AC_A"],
            res_string["Np"],
        )

        # 7. Sombras
        res_sombra = shading.calcular_separacion_minima(
            panel["largo_m"], tilt_deg, latitud
        )

        # 8. Producción y economía
        res_prod = economics.calcular_produccion_anual(
            res_potencia_real["P_instalada_kWp"], HSP, PR
        )
        res_eco = economics.calcular_economia(
            res_prod["E_FV_anual_kWh"], tarifa_kwh, CAPEX
        )
        res_sust = economics.calcular_sustentabilidad(res_prod["E_FV_anual_kWh"])

        # 9. Validación global
        res_valid = validation.validar_resultado_completo(
            res_consumo, res_termico, res_string, res_inv, res_cables, res_prot
        )

        # ─────────────────────────────────────────────────────────────────────
        # RESULTADOS EN PANTALLA
        # ─────────────────────────────────────────────────────────────────────

        # Banner de estado
        if res_valid["ok_global"]:
            st.success(f"✅ {res_valid['resumen']}")
        else:
            st.error(f"🚨 {res_valid['resumen']}")

        # Alertas detalladas
        if res_valid["total_alertas"] > 0:
            with st.expander(f"📋 Ver {res_valid['total_alertas']} alerta(s)", expanded=not res_valid["ok_global"]):
                for alerta in res_valid["alertas"]:
                    if alerta["severidad"] == "error":
                        st.error(f"**[{alerta['codigo']}]** {alerta['mensaje']}")
                    elif alerta["severidad"] == "advertencia":
                        st.warning(f"**[{alerta['codigo']}]** {alerta['mensaje']}")
                    else:
                        st.info(f"**[{alerta['codigo']}]** {alerta['mensaje']}")

        st.markdown("---")

        # ── KPIs principales ──────────────────────────────────────────────────
        st.subheader("📊 Resumen del sistema")
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Potencia FV", f"{res_potencia_real['P_instalada_kWp']:.2f} kWp")
        c2.metric("Módulos totales", f"{res_string['N_mod_real']} ud")
        c3.metric("Configuración", res_string["configuracion_str"])
        c4.metric("Producción anual", f"{res_prod['E_FV_anual_kWh']:,.0f} kWh")
        c5.metric("Payback", f"{res_eco['payback_simple_años']:.1f} años")

        c1b, c2b, c3b, c4b, c5b = st.columns(5)
        c1b.metric("Ratio DC/AC", f"{res_inv['ratio_dc_ac']['ratio_DC_AC']:.3f}")
        c2b.metric("Ahorro año 1", f"${res_eco['ahorro_año1']:,.0f}")
        c3b.metric("Ahorro 25 años", f"${res_eco['ahorro_total_nominal']:,.0f}")
        c4b.metric("CO₂ evitado/año", f"{res_sust['CO2_evitado_anual_kg']:,.0f} kg")
        c5b.metric("Árboles equiv.", f"{res_sust['arboles_equivalentes']:,.0f}")

        st.markdown("---")

        # ── Tabs de detalle ───────────────────────────────────────────────────
        tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
            "⚡ Eléctrico", "🌡️ Térmico", "🔌 Inversor", "📐 Cables y prot.", "💰 Economía", "🌿 Sombras"
        ])

        with tab1:
            st.subheader("Análisis energético")
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Consumo**")
                st.dataframe(pd.DataFrame([{
                    "E anual (kWh)": res_consumo["E_anual_kWh"],
                    "E diaria (kWh)": res_consumo["E_diaria_kWh"],
                    "Offset (%)": offset_pct,
                    "E objetivo diaria (kWh)": res_potencia["E_objetivo_kWh"],
                }]).T.rename(columns={0: "Valor"}), use_container_width=True)
            with col2:
                st.markdown("**Dimensionamiento FV**")
                st.dataframe(pd.DataFrame([{
                    "P FV requerida (kW)": res_potencia["P_FV_kW"],
                    "P FV requerida (W)": res_potencia["P_FV_W"],
                    "N módulos requerido": res_modulos["N_mod"],
                    "N módulos real": res_string["N_mod_real"],
                    "P instalada (kWp)": res_potencia_real["P_instalada_kWp"],
                }]).T.rename(columns={0: "Valor"}), use_container_width=True)

            # Gráfica de consumo mensual
            fig = go.Figure(go.Bar(
                x=["Ene","Feb","Mar","Abr","May","Jun","Jul","Ago","Sep","Oct","Nov","Dic"],
                y=consumos_mensuales,
                marker_color="#f59e0b",
                name="Consumo mensual",
            ))
            fig.add_hline(
                y=res_prod["E_FV_mensual_promedio_kWh"],
                line_dash="dash", line_color="#10b981",
                annotation_text=f"Producción FV promedio: {res_prod['E_FV_mensual_promedio_kWh']} kWh/mes",
            )
            fig.update_layout(
                title="Consumo mensual vs Producción FV estimada",
                xaxis_title="Mes", yaxis_title="kWh",
                height=350, margin=dict(t=50, b=30),
            )
            st.plotly_chart(fig, use_container_width=True)

        with tab2:
            st.subheader("Diseño térmico de strings")
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Voltajes críticos**")
                st.dataframe(pd.DataFrame([{
                    "Voc STC (V)": res_termico["Voc_STC"],
                    "Voc frío (V)": res_termico["Voc_frio"],
                    "Vmp STC (V)": res_termico["Vmp_STC"],
                    "Vmp calor (V)": res_termico["Vmp_calor"],
                    "T celda máx (°C)": res_termico["T_celda_max"],
                }]).T.rename(columns={0: "Valor"}), use_container_width=True)
            with col2:
                st.markdown("**Rango de string válido**")
                st.dataframe(pd.DataFrame([{
                    "Ns mín (MPPT)": res_termico["Ns_min"],
                    "Ns máx (Vdc)": res_termico["Ns_max_vdc"],
                    "Ns máx (MPPT)": res_termico["Ns_mppt_max"],
                    "Ns máx efectivo": res_termico["Ns_max_efectivo"],
                    "Rango válido": res_termico["rango_str"],
                }]).T.rename(columns={0: "Valor"}), use_container_width=True)

            st.markdown("**Configuración seleccionada**")
            st.dataframe(pd.DataFrame([{
                "Ns (paneles/string)": res_string["Ns"],
                "Np (strings paralelo)": res_string["Np"],
                "Módulos reales": res_string["N_mod_real"],
                "Módulos extra": res_string["modulos_extra"],
                "Configuración": res_string["configuracion_str"],
            }]).T.rename(columns={0: "Valor"}), use_container_width=True)

        with tab3:
            st.subheader("Validación del inversor")
            validaciones = [
                ("Voltaje DC máximo", res_inv["voltaje_dc"]["ok"], res_inv["voltaje_dc"]["mensaje"]),
                ("Rango MPPT", res_inv["rango_mppt"]["ok_global"], res_inv["rango_mppt"]["mensaje"]),
                ("Corriente MPPT", res_inv["corriente_mppt"]["ok"], res_inv["corriente_mppt"]["mensaje"]),
                ("Ratio DC/AC", res_inv["ratio_dc_ac"]["ok"], f"{res_inv['ratio_dc_ac']['ratio_DC_AC']} — {res_inv['ratio_dc_ac']['categoria']}"),
            ]
            for nombre_val, ok, msg in validaciones:
                icon = "✅" if ok else "❌"
                color = "green" if ok else "red"
                st.markdown(f"{icon} **{nombre_val}**: {msg}")

            st.markdown("---")
            col1, col2 = st.columns(2)
            with col1:
                st.metric("Voc string frío", f"{res_inv['voltaje_dc']['Voc_string_frio_V']} V",
                          delta=f"Margen {res_inv['voltaje_dc']['margen_pct']}%")
                st.metric("Vstring calor (MPPT)", f"{res_inv['rango_mppt']['Vstring_calor_V']} V")
            with col2:
                st.metric("I MPPT total", f"{res_inv['corriente_mppt']['I_mppt_total_A']} A",
                          delta=f"Margen {res_inv['corriente_mppt']['margen_pct']}%")
                st.metric("Ratio DC/AC", res_inv["ratio_dc_ac"]["ratio_DC_AC"])

        with tab4:
            st.subheader("Cables y protecciones")
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Cable DC**")
                dc = res_cables["cable_DC"]
                st.dataframe(pd.DataFrame([{
                    "I diseño DC (A)": res_cables["corriente_diseno_DC_A"],
                    "Longitud (m)": dc["longitud_m"],
                    "Sección calculada (mm²)": dc["S_calculada_mm2"],
                    "Sección comercial (mm²)": dc["S_comercial_mm2"],
                    "Caída real (%)": dc["caida_real_pct"],
                    "Cumple 1.5%": "✅" if dc["cumple"] else "❌",
                }]).T.rename(columns={0: "Valor"}), use_container_width=True)
            with col2:
                st.markdown("**Cable AC**")
                ac = res_cables["cable_AC"]
                st.dataframe(pd.DataFrame([{
                    "I nominal AC (A)": res_cables["corriente_nominal_AC_A"],
                    "I diseño AC (A)": res_cables["corriente_diseno_AC_A"],
                    "Longitud (m)": ac["longitud_m"],
                    "Sección calculada (mm²)": ac["S_calculada_mm2"],
                    "Sección comercial (mm²)": ac["S_comercial_mm2"],
                    "Caída real (%)": ac["caida_real_pct"],
                    "Cumple 3%": "✅" if ac["cumple"] else "❌",
                }]).T.rename(columns={0: "Valor"}), use_container_width=True)

            st.markdown("**Protecciones**")
            prot_data = {
                "Fusible DC por string (A)": res_prot.get("fusible_dc_por_string", {}).get("calibre_fusible_DC_A", "N/A"),
                "Breaker AC (A)": res_prot["breaker_ac"]["calibre_breaker_AC_A"],
                "Margen breaker (%)": res_prot["breaker_ac"]["margen_pct"],
                "Nota DC": res_prot.get("nota_dc", ""),
            }
            st.dataframe(pd.DataFrame([prot_data]).T.rename(columns={0: "Valor"}), use_container_width=True)

        with tab5:
            st.subheader("Análisis económico")
            col1, col2 = st.columns(2)
            with col1:
                st.metric("CAPEX", f"${CAPEX:,.0f}")
                st.metric("Ahorro año 1", f"${res_eco['ahorro_año1']:,.0f}")
                st.metric("Payback simple", f"{res_eco['payback_simple_años']:.1f} años")
            with col2:
                st.metric("Ahorro total 25 años", f"${res_eco['ahorro_total_nominal']:,.0f}")
                st.metric("Ganancia neta (25 años)", f"${res_eco['ahorro_total_nominal'] - CAPEX:,.0f}")
                st.metric("CO₂ evitado (25 años)", f"{res_sust['CO2_evitado_25anos_ton']:.1f} ton")

            # Gráfica flujo de caja
            flujo_df = pd.DataFrame(res_eco["flujo_caja"])
            fig2 = go.Figure()
            fig2.add_trace(go.Bar(x=flujo_df["año"], y=flujo_df["ahorro_anual"], name="Ahorro anual", marker_color="#f59e0b"))
            fig2.add_trace(go.Scatter(x=flujo_df["año"], y=flujo_df["flujo_acumulado"], name="Flujo acumulado", line=dict(color="#10b981", width=2)))
            fig2.add_hline(y=0, line_dash="dash", line_color="red", annotation_text="Recuperación inversión")
            fig2.update_layout(title="Flujo de caja a 25 años", xaxis_title="Año", yaxis_title="$", height=380, margin=dict(t=50, b=30))
            st.plotly_chart(fig2, use_container_width=True)

        with tab6:
            st.subheader("Separación entre filas y sombras")
            col1, col2 = st.columns(2)
            with col1:
                st.dataframe(pd.DataFrame([{
                    "Inclinación (°)": res_sombra["tilt_deg"],
                    "Ángulo solar mín (°)": res_sombra["alpha_solar_min_deg"],
                    "Altura proyectada H (m)": res_sombra["H_proyectada_m"],
                    "Longitud de sombra (m)": res_sombra["longitud_sombra_m"],
                    "Separación mínima D (m)": res_sombra["D_min_m"],
                }]).T.rename(columns={0: "Valor"}), use_container_width=True)
            with col2:
                st.info(res_sombra["nota"])
                st.caption(
                    "D mínima se mide de inicio a inicio de fila (frente de panel a frente del siguiente). "
                    "Agregar margen adicional en proyectos con limitación de espacio."
                )

    except Exception as e:
        st.error(f"Error en el cálculo: {e}")
        st.exception(e)

else:
    st.info("👈 Ingresa los datos en el panel lateral y presiona **⚡ Calcular sistema**.")

    # Vista previa del catálogo
    with st.expander("📂 Ver catálogo de paneles e inversores"):
        col1, col2 = st.columns(2)
        with col1:
            st.caption("Paneles disponibles")
            st.dataframe(df_paneles[["nombre", "P_mod_W", "Voc", "Vmp", "Isc"]], use_container_width=True)
        with col2:
            st.caption("Inversores disponibles")
            st.dataframe(df_inversores[["nombre", "P_ac_kW", "Vdc_max", "Vmppt_min", "Vmppt_max"]], use_container_width=True)
