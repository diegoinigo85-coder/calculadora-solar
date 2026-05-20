"""
protections.py — Módulo 6: Protecciones eléctricas (fusibles DC y breakers AC)
Motor FV | Diego

Calcula los valores mínimos de fusibles DC por string y el interruptor AC.
Referencia: NOM-001-SEDE, UL 1741.
"""

# Calibres comerciales estándar de fusibles DC (A)
FUSIBLES_DC_COMERCIALES = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 35, 40, 50, 60, 70, 80, 100]

# Calibres comerciales de interruptores termomagnéticos (A)
BREAKERS_COMERCIALES = [6, 10, 15, 16, 20, 25, 30, 32, 40, 50, 60, 63, 70, 80, 100, 125, 150, 175, 200, 225, 250]


def siguiente_calibre(valor: float, lista: list) -> int:
    """Retorna el calibre comercial inmediatamente superior al valor calculado."""
    for c in lista:
        if c >= valor:
            return c
    return lista[-1]


def calcular_fusible_dc(Isc: float) -> dict:
    """
    Fusible DC por string.

    NOM-001-SEDE: el fusible debe ser ≥ 1.25 × Isc y ≤ 2.0 × Isc.
    Se selecciona el calibre comercial dentro de ese rango.

    Args:
        Isc : Corriente de cortocircuito del módulo (A)

    Returns:
        dict con I_min_fusible, I_max_fusible, calibre_seleccionado, ok
    """
    I_min = round(Isc * 1.25, 2)
    I_max = round(Isc * 2.00, 2)
    calibre = siguiente_calibre(I_min, FUSIBLES_DC_COMERCIALES)

    ok = I_min <= calibre <= I_max

    return {
        "Isc_modulo_A": Isc,
        "I_min_fusible_A": I_min,
        "I_max_fusible_A": I_max,
        "calibre_fusible_DC_A": calibre,
        "ok": ok,
        "mensaje": f"Fusible {calibre}A — OK"
        if ok
        else f"Fusible {calibre}A fuera del rango permitido ({I_min}–{I_max}A)",
    }


def calcular_breaker_ac(I_diseno_AC: float) -> dict:
    """
    Interruptor termomagnético AC.

    Se selecciona el calibre comercial inmediatamente superior a la corriente de diseño AC.

    Args:
        I_diseno_AC : Corriente de diseño AC = 1.25 × I_AC_nominal (A)

    Returns:
        dict con I_diseno, calibre_breaker, margen_pct
    """
    calibre = siguiente_calibre(I_diseno_AC, BREAKERS_COMERCIALES)
    margen = round((calibre / I_diseno_AC - 1) * 100, 1)

    return {
        "I_diseno_AC_A": round(I_diseno_AC, 2),
        "calibre_breaker_AC_A": calibre,
        "margen_pct": margen,
        "mensaje": f"Breaker {calibre}A — margen {margen}% sobre corriente de diseño",
    }


def calcular_protecciones_sistema(
    panel: dict,
    I_diseno_AC: float,
    Np: int,
    usar_combinador: bool = True,
) -> dict:
    """
    Calcula las protecciones completas del sistema.

    Args:
        panel          : dict con Isc
        I_diseno_AC    : Corriente de diseño AC calculada por cable.py (A)
        Np             : Número de strings en paralelo
        usar_combinador: True si se usa caja combinadora con fusible por string.
                         False si los strings van directo al inversor.

    Returns:
        dict con protecciones DC (por string) y AC (interruptor principal)
    """
    fusible = calcular_fusible_dc(panel["Isc"])
    breaker = calcular_breaker_ac(I_diseno_AC)

    resultado = {
        "breaker_ac": breaker,
        "Np_strings": Np,
    }

    if usar_combinador:
        resultado["fusible_dc_por_string"] = fusible
        resultado["nota_dc"] = (
            f"Instalar {Np} fusibles de {fusible['calibre_fusible_DC_A']}A "
            f"(uno por string) en caja combinadora."
        )
    else:
        resultado["nota_dc"] = (
            f"Sin combinador: strings van directo al inversor. "
            f"Verificar que el inversor tenga protección interna por MPPT."
        )

    return resultado
