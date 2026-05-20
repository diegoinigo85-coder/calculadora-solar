"""
thermal.py — Módulo 2: Diseño térmico de strings
Motor FV | Diego

Calcula voltajes críticos (frío/calor) y el rango válido de paneles por string.
La validación eléctrica fundamental del sistema FV.
"""

import math


def calcular_temperatura_celda(T_amb_max: float, NOCT: float) -> float:
    """
    Temperatura de operación de la celda en condición crítica de calor.

    Fórmula estándar IEC / fabricantes:
        T_celda = T_amb_max + (NOCT - 20)

    Args:
        T_amb_max : Temperatura ambiente máxima del sitio (°C).
        NOCT      : Temperatura Normal de Operación de Celda del módulo (°C).
                    Típico: 43–48 °C.

    Returns:
        T_celda en °C
    """
    return round(T_amb_max + (NOCT - 20), 2)


def calcular_voc_frio(Voc: float, beta_Voc_pct: float, T_min: float) -> float:
    """
    Voc del módulo a temperatura mínima del sitio (condición crítica de voltaje máximo).

    Fórmula:
        Voc_frio = Voc × [1 + (β_Voc/100) × (T_min - 25)]

    Args:
        Voc          : Voltaje de circuito abierto en STC (V).
        beta_Voc_pct : Coeficiente de temperatura de Voc (%/°C). Valor negativo típico.
        T_min        : Temperatura mínima del sitio (°C).

    Returns:
        Voc_frio en V
    """
    return round(Voc * (1 + (beta_Voc_pct / 100) * (T_min - 25)), 4)


def calcular_vmp_calor(Vmp: float, beta_Vmp_pct: float, T_celda: float) -> float:
    """
    Vmp del módulo a temperatura máxima de celda (condición crítica de voltaje mínimo MPPT).

    Fórmula:
        Vmp_calor = Vmp × [1 + (β_Vmp/100) × (T_celda - 25)]

    Args:
        Vmp          : Voltaje de máxima potencia en STC (V).
        beta_Vmp_pct : Coeficiente de temperatura de Vmp (%/°C). Valor negativo típico.
        T_celda      : Temperatura de celda calculada (°C).

    Returns:
        Vmp_calor en V
    """
    return round(Vmp * (1 + (beta_Vmp_pct / 100) * (T_celda - 25)), 4)


def calcular_rango_string(
    Voc_frio: float,
    Vmp_calor: float,
    Vdc_max: float,
    Vmppt_min: float,
    Vmppt_max: float,
) -> dict:
    """
    Calcula el rango válido de paneles en serie por string.

    Ns_max → limitado por voltaje DC máximo del inversor (seguridad, Voc en frío)
    Ns_min → limitado por mínimo del rango MPPT (funcionalidad, Vmp en calor)

    Args:
        Voc_frio   : Voc del módulo a temperatura mínima (V).
        Vmp_calor  : Vmp del módulo a temperatura máxima de celda (V).
        Vdc_max    : Voltaje DC máximo del inversor (V).
        Vmppt_min  : Límite inferior del rango MPPT del inversor (V).
        Vmppt_max  : Límite superior del rango MPPT del inversor (V).

    Returns:
        dict con Ns_max, Ns_min, Ns_mppt_max, rango_valido (bool), rango_str
    """
    Ns_max = math.floor(Vdc_max / Voc_frio)
    Ns_min = math.ceil(Vmppt_min / Vmp_calor)
    Ns_mppt_max = math.floor(Vmppt_max / Vmp_calor)

    # El rango válido de diseño es: Ns_min ≤ Ns ≤ min(Ns_max, Ns_mppt_max)
    Ns_max_efectivo = min(Ns_max, Ns_mppt_max)
    rango_valido = Ns_min <= Ns_max_efectivo

    return {
        "Ns_max_vdc": Ns_max,
        "Ns_mppt_max": Ns_mppt_max,
        "Ns_max_efectivo": Ns_max_efectivo,
        "Ns_min": Ns_min,
        "rango_valido": rango_valido,
        "rango_str": f"{Ns_min} a {Ns_max_efectivo} paneles/string"
        if rango_valido
        else "SIN RANGO VÁLIDO — revisar panel/inversor",
    }


def resumen_termico(
    panel: dict,
    T_min: float,
    T_max: float,
    inversor: dict,
) -> dict:
    """
    Función de conveniencia: ejecuta todo el análisis térmico en un solo llamado.

    Args:
        panel    : Dict con claves Voc, Vmp, beta_Voc_pct, beta_Vmp_pct, NOCT
        T_min    : Temperatura mínima del sitio (°C)
        T_max    : Temperatura máxima ambiente (°C)
        inversor : Dict con claves Vdc_max, Vmppt_min, Vmppt_max

    Returns:
        Dict completo con todos los resultados térmicos
    """
    T_celda = calcular_temperatura_celda(T_max, panel["NOCT"])
    Voc_frio = calcular_voc_frio(panel["Voc"], panel["beta_Voc_pct"], T_min)
    Vmp_calor = calcular_vmp_calor(panel["Vmp"], panel["beta_Vmp_pct"], T_celda)
    rango = calcular_rango_string(
        Voc_frio,
        Vmp_calor,
        inversor["Vdc_max"],
        inversor["Vmppt_min"],
        inversor["Vmppt_max"],
    )

    return {
        "T_min_sitio": T_min,
        "T_max_sitio": T_max,
        "NOCT": panel["NOCT"],
        "T_celda_max": T_celda,
        "Voc_STC": panel["Voc"],
        "Voc_frio": Voc_frio,
        "Vmp_STC": panel["Vmp"],
        "Vmp_calor": Vmp_calor,
        **rango,
    }
