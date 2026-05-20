"""
inverter.py — Módulo 4: Selección y validación del inversor
Motor FV | Diego

Valida que la configuración de strings sea compatible con el inversor
en todas las condiciones de operación.
"""


def validar_voltaje_dc(Voc_frio: float, Ns: int, Vdc_max: float) -> dict:
    """
    Validación 1: El voltaje de string en frío NO debe superar el Vdc_max del inversor.
    Es la condición de seguridad más crítica — puede destruir el inversor.

    Args:
        Voc_frio : Voc del módulo a temperatura mínima (V)
        Ns       : Paneles en serie del string
        Vdc_max  : Voltaje DC máximo del inversor (V)

    Returns:
        dict con Voc_string_frio, Vdc_max, ok, margen_pct
    """
    Voc_string = round(Voc_frio * Ns, 2)
    ok = Voc_string < Vdc_max
    margen = round((1 - Voc_string / Vdc_max) * 100, 2)

    return {
        "Voc_string_frio_V": Voc_string,
        "Vdc_max_V": Vdc_max,
        "ok": ok,
        "margen_pct": margen,
        "mensaje": f"OK — margen {margen}%"
        if ok
        else f"FALLA — Voc_string ({Voc_string}V) supera Vdc_max ({Vdc_max}V)",
    }


def validar_rango_mppt(
    Vmp_calor: float,
    Voc_frio: float,
    Ns: int,
    Vmppt_min: float,
    Vmppt_max: float,
) -> dict:
    """
    Validación 2: El string debe operar dentro del rango MPPT del inversor.
    Verifica tanto la condición caliente (mínimo MPPT) como la fría (máximo MPPT).

    Args:
        Vmp_calor  : Vmp del módulo a temperatura máxima de celda (V)
        Voc_frio   : Voc del módulo a temperatura mínima (V) — proxy conservador de Vmp frío
        Ns         : Paneles en serie
        Vmppt_min  : Límite inferior del MPPT (V)
        Vmppt_max  : Límite superior del MPPT (V)

    Returns:
        dict con Vstring_calor, Vstring_frio_ref, ok_calor, ok_frio, ok_global
    """
    Vstring_calor = round(Vmp_calor * Ns, 2)
    Vstring_frio_ref = round(Voc_frio * Ns, 2)   # Voc como límite superior conservador

    ok_calor = Vstring_calor >= Vmppt_min
    ok_frio = Vstring_frio_ref <= Vmppt_max
    ok_global = ok_calor and ok_frio

    mensajes = []
    if not ok_calor:
        mensajes.append(
            f"Vmp_string en calor ({Vstring_calor}V) < Vmppt_min ({Vmppt_min}V)"
        )
    if not ok_frio:
        mensajes.append(
            f"Voc_string en frío ({Vstring_frio_ref}V) > Vmppt_max ({Vmppt_max}V)"
        )

    return {
        "Vstring_calor_V": Vstring_calor,
        "Vstring_frio_ref_V": Vstring_frio_ref,
        "Vmppt_min_V": Vmppt_min,
        "Vmppt_max_V": Vmppt_max,
        "ok_calor": ok_calor,
        "ok_frio": ok_frio,
        "ok_global": ok_global,
        "mensaje": "OK — string dentro del rango MPPT"
        if ok_global
        else " | ".join(mensajes),
    }


def validar_corriente_mppt(Isc: float, Np: int, I_mppt_max: float) -> dict:
    """
    Validación 3: La corriente total de los strings paralelos no debe superar
    la corriente máxima de entrada al MPPT del inversor.

    Args:
        Isc        : Corriente de cortocircuito del módulo en STC (A)
        Np         : Strings en paralelo
        I_mppt_max : Corriente máxima de entrada MPPT del inversor (A)

    Returns:
        dict con I_total, I_mppt_max, ok, margen_pct
    """
    I_total = round(Isc * Np, 2)
    ok = I_total <= I_mppt_max
    margen = round((1 - I_total / I_mppt_max) * 100, 2) if I_mppt_max > 0 else 0

    return {
        "I_mppt_total_A": I_total,
        "I_mppt_max_A": I_mppt_max,
        "ok": ok,
        "margen_pct": margen,
        "mensaje": f"OK — margen {margen}%"
        if ok
        else f"FALLA — I_total ({I_total}A) supera I_mppt_max ({I_mppt_max}A)",
    }


def calcular_ratio_dc_ac(P_instalada_kWp: float, P_inv_kW: float) -> dict:
    """
    Relación DC/AC (también llamado clipping ratio o sobredimensionamiento DC).

    Valores de referencia:
        < 1.10  → subdimensionado (desaprovechar el inversor)
        1.10–1.20 → conservador
        1.20–1.30 → normal / recomendado
        1.30–1.40 → agresivo (mayor clipping, mayor producción anual)
        > 1.40  → revisar — pérdidas por clipping elevadas

    Args:
        P_instalada_kWp : Potencia DC instalada (kWp)
        P_inv_kW        : Potencia AC nominal del inversor (kW)

    Returns:
        dict con DC_AC, categoria, ok
    """
    if P_inv_kW <= 0:
        raise ValueError("Potencia del inversor debe ser mayor a cero.")

    ratio = round(P_instalada_kWp / P_inv_kW, 4)

    if ratio < 1.05:
        categoria = "Subdimensionado — el inversor está subutilizado"
        ok = False
    elif ratio <= 1.20:
        categoria = "Conservador"
        ok = True
    elif ratio <= 1.30:
        categoria = "Normal / recomendado"
        ok = True
    elif ratio <= 1.40:
        categoria = "Agresivo — evaluar clipping anual"
        ok = True
    else:
        categoria = "Muy agresivo — revisar pérdidas por clipping"
        ok = False

    return {
        "P_dc_kWp": P_instalada_kWp,
        "P_ac_kW": P_inv_kW,
        "ratio_DC_AC": ratio,
        "categoria": categoria,
        "ok": ok,
    }


def validar_inversor_completo(
    panel: dict,
    inversor: dict,
    termico: dict,
    string: dict,
    P_instalada_kWp: float,
) -> dict:
    """
    Ejecuta las 4 validaciones del inversor en un solo llamado.

    Args:
        panel          : dict con Isc
        inversor       : dict con Vdc_max, Vmppt_min, Vmppt_max, I_mppt_max, P_ac_kW
        termico        : dict resultado de thermal.resumen_termico()
        string         : dict resultado de string_design.calcular_configuracion()
        P_instalada_kWp: Potencia DC instalada en kWp

    Returns:
        dict con los 4 resultados de validación y un campo ok_global
    """
    v_voltaje = validar_voltaje_dc(
        termico["Voc_frio"], string["Ns"], inversor["Vdc_max"]
    )
    v_mppt = validar_rango_mppt(
        termico["Vmp_calor"],
        termico["Voc_frio"],
        string["Ns"],
        inversor["Vmppt_min"],
        inversor["Vmppt_max"],
    )
    v_corriente = validar_corriente_mppt(
        panel["Isc"], string["Np"], inversor["I_mppt_max"]
    )
    v_ratio = calcular_ratio_dc_ac(P_instalada_kWp, inversor["P_ac_kW"])

    ok_global = (
        v_voltaje["ok"] and v_mppt["ok_global"] and v_corriente["ok"] and v_ratio["ok"]
    )

    return {
        "voltaje_dc": v_voltaje,
        "rango_mppt": v_mppt,
        "corriente_mppt": v_corriente,
        "ratio_dc_ac": v_ratio,
        "ok_global": ok_global,
    }
