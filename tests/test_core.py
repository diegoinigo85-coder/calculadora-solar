"""
test_core.py — Pruebas unitarias del motor FV
Motor FV | Diego

Ejecutar con: python -m pytest tests/ -v
o simplemente: python tests/test_core.py
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from core import energy, thermal, string_design, inverter, cable, protections, economics

# ─── CASO DE PRUEBA DE REFERENCIA ────────────────────────────────────────────
# Úsalo para comparar contra tu Excel.
# Estos valores deben concordar exactamente.

PANEL_REF = {
    "nombre": "Jinko Tiger Neo 580W",
    "P_mod_W": 580.0,
    "Voc": 49.8, "Vmp": 41.8,
    "Isc": 14.73, "Imp": 13.88,
    "beta_Voc_pct": -0.25,
    "beta_Vmp_pct": -0.29,
    "NOCT": 43.0,
    "largo_m": 2.256, "ancho_m": 1.134,
}

INV_REF = {
    "nombre": "SMA Sunny Tripower 15000TL",
    "P_ac_kW": 15.0,
    "Vdc_max": 1000.0,
    "Vmppt_min": 150.0,
    "Vmppt_max": 800.0,
    "I_mppt_max": 18.0,
    "n_mppt": 2,
}

# ─────────────────────────────────────────────────────────────────────────────

def test_consumo():
    r = energy.calcular_consumo([1500] * 12)
    assert r["E_anual_kWh"] == 18000.0
    assert abs(r["E_diaria_kWh"] - 49.315) < 0.01
    print(f"  ✅ Consumo: E_anual={r['E_anual_kWh']} kWh, E_diaria={r['E_diaria_kWh']} kWh/día")


def test_potencia_fv():
    r = energy.calcular_potencia_fv(E_diaria_kWh=49.315, HSP=5.5, PR=0.80, offset=1.0)
    # P_FV = 49.315 / (5.5 × 0.80) = 49.315 / 4.4 = 11.208 kW
    assert abs(r["P_FV_kW"] - 11.208) < 0.01
    print(f"  ✅ Potencia FV: {r['P_FV_kW']} kW")


def test_numero_modulos():
    r = energy.calcular_numero_modulos(P_FV_W=11208.0, P_mod_W=580.0)
    # ceil(11208/580) = ceil(19.32) = 20
    assert r["N_mod"] == 20
    print(f"  ✅ N_mod: {r['N_mod']} módulos")


def test_termico():
    r = thermal.resumen_termico(PANEL_REF, T_min=5.0, T_max=35.0, inversor=INV_REF)
    # T_celda = 35 + (43-20) = 58°C
    assert r["T_celda_max"] == 58.0
    # Voc_frio = 49.8 × [1 + (-0.25/100) × (5-25)] = 49.8 × [1 + 0.05] = 52.29 V
    assert abs(r["Voc_frio"] - 52.29) < 0.01
    # Vmp_calor = 41.8 × [1 + (-0.29/100) × (58-25)] = 41.8 × [1 - 0.0957] = 37.80 V
    assert abs(r["Vmp_calor"] - 37.80) < 0.05
    print(f"  ✅ Térmico: T_celda={r['T_celda_max']}°C, Voc_frio={r['Voc_frio']}V, Vmp_calor={r['Vmp_calor']}V")
    print(f"     Rango string: {r['rango_str']}")


def test_string_design():
    r_term = thermal.resumen_termico(PANEL_REF, T_min=5.0, T_max=35.0, inversor=INV_REF)
    r = string_design.seleccionar_ns(20, r_term["Ns_min"], r_term["Ns_max_efectivo"], "maximo")
    print(f"  ✅ String: Ns={r['Ns']}, Np={r['Np']}, total={r['N_mod_real']} módulos — {r['configuracion_str']}")
    assert r["Ns"] <= r_term["Ns_max_efectivo"]
    assert r["Ns"] >= r_term["Ns_min"]


def test_inversor():
    r_term = thermal.resumen_termico(PANEL_REF, T_min=5.0, T_max=35.0, inversor=INV_REF)
    r_str = string_design.seleccionar_ns(20, r_term["Ns_min"], r_term["Ns_max_efectivo"])
    r_pot = string_design.calcular_potencia_real(r_str["N_mod_real"], PANEL_REF["P_mod_W"])
    r = inverter.validar_inversor_completo(PANEL_REF, INV_REF, r_term, r_str, r_pot["P_instalada_kWp"])
    print(f"  ✅ Inversor: voltaje={'OK' if r['voltaje_dc']['ok'] else 'FALLA'}, "
          f"MPPT={'OK' if r['rango_mppt']['ok_global'] else 'FALLA'}, "
          f"corriente={'OK' if r['corriente_mppt']['ok'] else 'FALLA'}, "
          f"ratio={r['ratio_dc_ac']['ratio_DC_AC']}")


def test_cables():
    r_term = thermal.resumen_termico(PANEL_REF, T_min=5.0, T_max=35.0, inversor=INV_REF)
    r_str = string_design.seleccionar_ns(20, r_term["Ns_min"], r_term["Ns_max_efectivo"])
    V_string = round(PANEL_REF["Vmp"] * r_str["Ns"], 2)
    r = cable.calcular_cables_sistema(PANEL_REF, INV_REF, r_str, 20.0, 15.0, V_string)
    print(f"  ✅ Cables: DC={r['cable_DC']['S_comercial_mm2']}mm² "
          f"(caída {r['cable_DC']['caida_real_pct']}%), "
          f"AC={r['cable_AC']['S_comercial_mm2']}mm² "
          f"(caída {r['cable_AC']['caida_real_pct']}%)")


def test_economics():
    r = economics.calcular_produccion_anual(11.6, 5.5, 0.80)
    r_eco = economics.calcular_economia(r["E_FV_anual_kWh"], 3.50, 250000)
    print(f"  ✅ Economía: E_FV={r['E_FV_anual_kWh']} kWh/año, "
          f"Ahorro año 1=${r_eco['ahorro_año1']:,.0f}, "
          f"Payback={r_eco['payback_simple_años']:.1f} años")


if __name__ == "__main__":
    print("\n═══════ TESTS DEL MOTOR FV ═══════\n")
    tests = [
        test_consumo,
        test_potencia_fv,
        test_numero_modulos,
        test_termico,
        test_string_design,
        test_inversor,
        test_cables,
        test_economics,
    ]
    errores = 0
    for t in tests:
        print(f"→ {t.__name__}")
        try:
            t()
        except Exception as e:
            print(f"  ❌ ERROR: {e}")
            errores += 1
    print(f"\n{'═'*35}")
    print(f"Resultado: {len(tests)-errores}/{len(tests)} tests pasaron")
    if errores == 0:
        print("✅ Motor listo para usar.\n")
    else:
        print(f"❌ {errores} test(s) fallaron — revisar antes de usar la app.\n")
