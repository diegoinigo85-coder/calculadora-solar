"""
cable.py — Módulo 5: Cálculo de conductores DC y AC
Motor FV | Diego

Calcula la sección mínima de conductor por caída de tensión.
Referencia: NOM-001-SEDE, tabla de conductividad del cobre y aluminio.
"""

import math

# Conductividad eléctrica (m / Ω·mm²)
CONDUCTIVIDAD = {
    "cobre": 56.0,
    "aluminio": 35.0,
}

# Secciones comerciales estándar AWG/mm² (en mm²)
SECCIONES_COMERCIALES = [
    1.5, 2.5, 4.0, 6.0, 10.0, 16.0, 25.0, 35.0, 50.0, 70.0, 95.0, 120.0, 150.0, 185.0, 240.0
]


def siguiente_seccion_comercial(S_calculada: float) -> float:
    """Retorna la sección comercial inmediatamente superior a la calculada."""
    for s in SECCIONES_COMERCIALES:
        if s >= S_calculada:
            return s
    return SECCIONES_COMERCIALES[-1]  # Si supera el máximo, devuelve el mayor


def calcular_seccion(
    I: float,
    L_m: float,
    V_nominal: float,
    delta_V_pct: float,
    material: str = "cobre",
    circuito: str = "DC",
) -> dict:
    """
    Calcula la sección de conductor por caída de tensión.

    Fórmula:
        S = (2 × L × I) / (K × ΔV)

        donde ΔV = V_nominal × (delta_V_pct / 100)

    El factor 2 aplica para circuitos monofásicos DC y monofásicos AC (ida y vuelta).
    Para trifásico el factor es √3, pero aquí separamos el cálculo por tramo.

    Args:
        I            : Corriente de diseño (A) — ya debe incluir factor de seguridad
        L_m          : Longitud del tramo de cable (m) — distancia ONE WAY
        V_nominal    : Voltaje nominal del circuito (V)
        delta_V_pct  : Caída de tensión máxima permitida (%). DC: 1.5%, AC: 3%
        material     : "cobre" o "aluminio"
        circuito     : "DC" o "AC" (solo informativo en esta versión)

    Returns:
        dict con S_calculada, S_comercial, delta_V_real, caida_real_pct
    """
    material = material.lower()
    if material not in CONDUCTIVIDAD:
        raise ValueError(f"Material '{material}' no reconocido. Use 'cobre' o 'aluminio'.")

    K = CONDUCTIVIDAD[material]
    delta_V = V_nominal * (delta_V_pct / 100)

    S_calculada = (2 * L_m * I) / (K * delta_V)
    S_comercial = siguiente_seccion_comercial(S_calculada)

    # Verificación: caída real con sección comercial
    caida_real_V = (2 * L_m * I) / (K * S_comercial)
    caida_real_pct = round((caida_real_V / V_nominal) * 100, 3)

    return {
        "circuito": circuito,
        "I_diseno_A": I,
        "longitud_m": L_m,
        "V_nominal_V": V_nominal,
        "delta_V_max_pct": delta_V_pct,
        "material": material,
        "S_calculada_mm2": round(S_calculada, 4),
        "S_comercial_mm2": S_comercial,
        "caida_real_V": round(caida_real_V, 4),
        "caida_real_pct": caida_real_pct,
        "cumple": caida_real_pct <= delta_V_pct,
    }


def calcular_corriente_diseno_dc(Isc: float, Np: int) -> float:
    """
    Corriente de diseño para el lado DC.

    NOM-001-SEDE: 1.25 (factor Isc) × 1.25 (factor de protección) = 1.5625 × Isc × Np

    Args:
        Isc : Corriente de cortocircuito del módulo (A)
        Np  : Strings en paralelo

    Returns:
        I_diseno_DC en A
    """
    return round(Isc * Np * 1.25 * 1.25, 4)


def calcular_corriente_ac_trifasico(P_inv_W: float, V_LL: float, FP: float = 1.0) -> float:
    """
    Corriente de línea en el lado AC para sistema trifásico.

    I_AC = P / (√3 × V_LL × FP)

    Args:
        P_inv_W : Potencia nominal AC del inversor (W)
        V_LL    : Voltaje de línea a línea (V). Ejemplo: 220V (monofásico ref L-N) o 380V (trifásico)
        FP      : Factor de potencia (0 a 1). Default 1.0 para inversores con FP unitario.

    Returns:
        I_AC en A
    """
    return round(P_inv_W / (math.sqrt(3) * V_LL * FP), 4)


def calcular_corriente_diseno_ac(I_AC: float) -> float:
    """
    Corriente de diseño AC: 125% de la corriente nominal (NOM-001-SEDE).

    Args:
        I_AC : Corriente AC nominal del inversor (A)

    Returns:
        I_diseno_AC en A
    """
    return round(I_AC * 1.25, 4)


def calcular_cables_sistema(
    panel: dict,
    inversor: dict,
    string: dict,
    longitud_dc_m: float,
    longitud_ac_m: float,
    V_string: float,
    V_ac_LL: float = 220.0,
    material_dc: str = "cobre",
    material_ac: str = "cobre",
    delta_V_dc_pct: float = 1.5,
    delta_V_ac_pct: float = 3.0,
    FP: float = 1.0,
) -> dict:
    """
    Calcula cables DC y AC del sistema completo en un solo llamado.

    Args:
        panel          : dict con Isc
        inversor       : dict con P_ac_kW
        string         : dict con Np
        longitud_dc_m  : Longitud del tramo DC string→inversor (m)
        longitud_ac_m  : Longitud del tramo AC inversor→tablero (m)
        V_string       : Voltaje del string en condición normal (Vmp × Ns) (V)
        V_ac_LL        : Voltaje AC línea a línea (V). Default 220V.
        material_dc    : Material conductor DC. Default "cobre".
        material_ac    : Material conductor AC. Default "cobre".
        delta_V_dc_pct : Caída permitida DC (%). Default 1.5%.
        delta_V_ac_pct : Caída permitida AC (%). Default 3.0%.
        FP             : Factor de potencia. Default 1.0.

    Returns:
        dict con resultados DC y AC separados
    """
    I_dc = calcular_corriente_diseno_dc(panel["Isc"], string["Np"])
    cable_dc = calcular_seccion(I_dc, longitud_dc_m, V_string, delta_V_dc_pct, material_dc, "DC")

    I_ac_nominal = calcular_corriente_ac_trifasico(inversor["P_ac_kW"] * 1000, V_ac_LL, FP)
    I_ac = calcular_corriente_diseno_ac(I_ac_nominal)
    cable_ac = calcular_seccion(I_ac, longitud_ac_m, V_ac_LL, delta_V_ac_pct, material_ac, "AC")

    return {
        "corriente_diseno_DC_A": I_dc,
        "cable_DC": cable_dc,
        "corriente_nominal_AC_A": I_ac_nominal,
        "corriente_diseno_AC_A": I_ac,
        "cable_AC": cable_ac,
    }
