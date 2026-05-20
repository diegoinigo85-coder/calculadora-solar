"""
economics.py — Módulo 8: Análisis económico y sustentabilidad
Motor FV | Diego

Calcula producción energética anual, ahorro, payback, flujo de caja a 25 años,
CO₂ evitado y equivalencias ambientales.
"""


# Factor de emisión típico para México (CFE) en kgCO₂/kWh
# Fuente: SENER / BNE 2023 — valor promedio del sistema eléctrico nacional
FACTOR_EMISION_MX = 0.454   # kgCO₂/kWh

# Absorción de CO₂ por árbol adulto por año (kg)
CO2_POR_ARBOL_KG = 22.0


def calcular_produccion_anual(
    P_instalada_kWp: float,
    HSP: float,
    PR: float,
) -> dict:
    """
    Producción energética anual estimada (Nivel 1 — HSP fija).

    E_FV = P_instalada × HSP × 365 × PR

    Args:
        P_instalada_kWp : Potencia FV instalada (kWp)
        HSP             : Horas solar pico promedio anual (h/día)
        PR              : Performance Ratio (0 a 1)

    Returns:
        dict con E_FV_anual_kWh, E_FV_mensual_promedio_kWh
    """
    E_FV_anual = round(P_instalada_kWp * HSP * 365 * PR, 2)
    E_FV_mensual = round(E_FV_anual / 12, 2)

    return {
        "P_instalada_kWp": P_instalada_kWp,
        "HSP": HSP,
        "PR": PR,
        "E_FV_anual_kWh": E_FV_anual,
        "E_FV_mensual_promedio_kWh": E_FV_mensual,
        "nota": "Estimación Nivel 1 con HSP fija. Para mayor precisión usar pvlib.",
    }


def calcular_economia(
    E_FV_anual_kWh: float,
    tarifa_kwh: float,
    CAPEX: float,
    degradacion_anual_pct: float = 0.5,
    inflacion_tarifa_pct: float = 5.0,
    anos: int = 25,
) -> dict:
    """
    Análisis económico completo: ahorro anual, payback simple y flujo de caja a N años.

    Args:
        E_FV_anual_kWh      : Producción energética anual año 1 (kWh)
        tarifa_kwh          : Costo del kWh actual ($/kWh, MXN o USD)
        CAPEX               : Inversión inicial total ($ instalado)
        degradacion_anual_pct: Degradación del panel por año (%). Default 0.5%
        inflacion_tarifa_pct : Incremento anual de tarifa eléctrica (%). Default 5%
        anos                : Horizonte de análisis (años). Default 25

    Returns:
        dict con payback_simple, ahorro_año1, flujo_acumulado (lista), VAN básico
    """
    ahorro_anio1 = round(E_FV_anual_kWh * tarifa_kwh, 2)
    payback_simple = round(CAPEX / ahorro_anio1, 2) if ahorro_anio1 > 0 else None

    flujo = []
    acumulado = -CAPEX
    E_actual = E_FV_anual_kWh
    tarifa_actual = tarifa_kwh

    for n in range(1, anos + 1):
        E_actual = E_actual * (1 - degradacion_anual_pct / 100)
        tarifa_actual = tarifa_actual * (1 + inflacion_tarifa_pct / 100)
        ahorro_n = round(E_actual * tarifa_actual, 2)
        acumulado = round(acumulado + ahorro_n, 2)
        flujo.append({
            "año": n,
            "E_generada_kWh": round(E_actual, 2),
            "tarifa_kwh": round(tarifa_actual, 4),
            "ahorro_anual": ahorro_n,
            "flujo_acumulado": acumulado,
        })

    # Ahorro total sin descontar (nominal)
    ahorro_total = sum(f["ahorro_anual"] for f in flujo)

    return {
        "CAPEX": CAPEX,
        "ahorro_año1": ahorro_anio1,
        "payback_simple_años": payback_simple,
        "ahorro_total_nominal": round(ahorro_total, 2),
        "flujo_caja": flujo,
        "anos_analisis": anos,
    }


def calcular_sustentabilidad(
    E_FV_anual_kWh: float,
    factor_emision: float = FACTOR_EMISION_MX,
) -> dict:
    """
    Calcula el impacto ambiental evitado por el sistema FV.

    Args:
        E_FV_anual_kWh  : Producción anual del sistema (kWh)
        factor_emision  : Factor de emisión de la red eléctrica (kgCO₂/kWh)

    Returns:
        dict con CO₂ evitado anual y en 25 años, equivalencia en árboles y autos
    """
    CO2_anual_kg = round(E_FV_anual_kWh * factor_emision, 2)
    CO2_25_anos_ton = round(CO2_anual_kg * 25 / 1000, 2)
    arboles_equiv = round(CO2_anual_kg / CO2_POR_ARBOL_KG, 1)

    # Equivalencia aproximada: auto promedio emite ~2.4 tonCO₂/año (FHWA)
    autos_equiv = round(CO2_25_anos_ton / (2.4 * 25), 1)

    return {
        "E_FV_anual_kWh": E_FV_anual_kWh,
        "factor_emision_kgCO2_kWh": factor_emision,
        "CO2_evitado_anual_kg": CO2_anual_kg,
        "CO2_evitado_25anos_ton": CO2_25_anos_ton,
        "arboles_equivalentes": arboles_equiv,
        "autos_retirados_equiv": autos_equiv,
    }
