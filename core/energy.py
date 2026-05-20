"""
energy.py — Módulo 1: Análisis energético
Motor FV | Diego

Calcula: consumo diario, potencia FV requerida, número de módulos inicial.
Todas las funciones son puras: reciben parámetros, devuelven dict. Sin prints, sin Streamlit.
"""

import math


def calcular_consumo(consumos_mensuales: list[float]) -> dict:
    """
    Calcula consumo anual y diario a partir de lista de 12 meses en kWh.

    Args:
        consumos_mensuales: Lista con consumo de cada mes [kWh]. Puede tener
                            menos de 12 meses; se extrapola si es necesario.

    Returns:
        dict con E_anual, E_diaria (kWh)
    """
    if not consumos_mensuales:
        raise ValueError("La lista de consumos no puede estar vacía.")

    E_anual = sum(consumos_mensuales)

    # Si no son 12 meses, extrapolar al año completo
    if len(consumos_mensuales) < 12:
        factor = 12 / len(consumos_mensuales)
        E_anual = E_anual * factor

    E_diaria = E_anual / 365

    return {
        "E_anual_kWh": round(E_anual, 2),
        "E_diaria_kWh": round(E_diaria, 4),
        "meses_capturados": len(consumos_mensuales),
    }


def calcular_potencia_fv(
    E_diaria_kWh: float,
    HSP: float,
    PR: float,
    offset: float = 1.0,
) -> dict:
    """
    Calcula la potencia FV requerida para cubrir el offset del consumo diario.

    Args:
        E_diaria_kWh : Consumo diario promedio en kWh.
        HSP          : Horas solar pico del sitio (horas/día).
        PR           : Performance Ratio (0 a 1). Típico 0.75–0.85.
        offset       : Fracción del consumo a cubrir. 1.0 = 100%, 0.9 = 90%, etc.

    Returns:
        dict con E_objetivo, P_FV_kW, P_FV_W
    """
    if HSP <= 0:
        raise ValueError("HSP debe ser mayor a cero.")
    if not (0 < PR <= 1):
        raise ValueError("PR debe estar entre 0 y 1.")
    if offset <= 0:
        raise ValueError("Offset debe ser mayor a cero.")

    E_objetivo = E_diaria_kWh * offset
    P_FV_kW = E_objetivo / (HSP * PR)
    P_FV_W = P_FV_kW * 1000

    return {
        "E_objetivo_kWh": round(E_objetivo, 4),
        "P_FV_kW": round(P_FV_kW, 4),
        "P_FV_W": round(P_FV_W, 2),
        "HSP_usada": HSP,
        "PR_usado": PR,
        "offset_pct": round(offset * 100, 1),
    }


def calcular_numero_modulos(P_FV_W: float, P_mod_W: float) -> dict:
    """
    Calcula el número mínimo de módulos necesarios (siempre redondea arriba).

    Args:
        P_FV_W  : Potencia FV requerida en Watts.
        P_mod_W : Potencia STC del módulo en Watts.

    Returns:
        dict con N_mod, P_instalada_W, P_instalada_kW
    """
    if P_mod_W <= 0:
        raise ValueError("La potencia del módulo debe ser mayor a cero.")

    N_mod = math.ceil(P_FV_W / P_mod_W)
    P_instalada_W = N_mod * P_mod_W

    return {
        "N_mod": N_mod,
        "P_instalada_W": round(P_instalada_W, 2),
        "P_instalada_kW": round(P_instalada_W / 1000, 4),
        "P_modulo_W": P_mod_W,
    }
