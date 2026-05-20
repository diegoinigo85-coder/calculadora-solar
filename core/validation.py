"""
validation.py — Módulo 9: Validaciones automáticas y resumen de alertas
Motor FV | Diego

Consolida todos los resultados del motor y genera una lista clasificada
de errores, advertencias e información. Es el "árbitro" del sistema.
"""

from dataclasses import dataclass, field
from enum import Enum


class Severidad(str, Enum):
    ERROR = "error"          # Detiene el diseño — no se puede proceder
    ADVERTENCIA = "advertencia"  # Requiere revisión pero no bloquea
    INFO = "info"            # Observación técnica sin impacto crítico
    OK = "ok"                # Validación pasada


@dataclass
class Alerta:
    severidad: Severidad
    modulo: str          # Qué módulo la generó (energy, thermal, inverter, etc.)
    codigo: str          # Código corto para identificarla
    mensaje: str         # Descripción legible


def validar_resultado_completo(
    energia: dict,
    termico: dict,
    string: dict,
    inversor_validacion: dict,
    cables: dict,
    protecciones: dict,
) -> dict:
    """
    Recorre todos los resultados del motor y genera la lista de alertas.

    Args:
        energia              : Resultado de energy.py
        termico              : Resultado de thermal.py
        string               : Resultado de string_design.py
        inversor_validacion  : Resultado de inverter.validar_inversor_completo()
        cables               : Resultado de cable.calcular_cables_sistema()
        protecciones         : Resultado de protections.calcular_protecciones_sistema()

    Returns:
        dict con lista de alertas, conteo por severidad, y ok_global
    """
    alertas: list[Alerta] = []

    # ── Térmico ──────────────────────────────────────────────────────────────
    if not termico.get("rango_valido", True):
        alertas.append(Alerta(
            severidad=Severidad.ERROR,
            modulo="thermal",
            codigo="RANGO_STRING_INVALIDO",
            mensaje=(
                f"No existe un rango válido de paneles/string con esta combinación "
                f"panel/inversor. Ns_min={termico.get('Ns_min')} > "
                f"Ns_max={termico.get('Ns_max_efectivo')}. "
                "Cambia el panel o el inversor."
            ),
        ))

    # ── Strings ──────────────────────────────────────────────────────────────
    if string.get("advertencia_np"):
        alertas.append(Alerta(
            severidad=Severidad.INFO,
            modulo="string_design",
            codigo="NP_NO_ENTERO",
            mensaje=string["advertencia_np"],
        ))

    # ── Inversor — Voltaje DC ─────────────────────────────────────────────────
    v_dc = inversor_validacion.get("voltaje_dc", {})
    if not v_dc.get("ok", True):
        alertas.append(Alerta(
            severidad=Severidad.ERROR,
            modulo="inverter",
            codigo="VOLTAJE_DC_EXCEDIDO",
            mensaje=v_dc.get("mensaje", "Voltaje DC fuera de límite."),
        ))
    elif v_dc.get("margen_pct", 100) < 5:
        alertas.append(Alerta(
            severidad=Severidad.ADVERTENCIA,
            modulo="inverter",
            codigo="VOLTAJE_DC_MARGEN_BAJO",
            mensaje=f"Margen de voltaje DC muy ajustado: {v_dc.get('margen_pct')}%.",
        ))

    # ── Inversor — Rango MPPT ────────────────────────────────────────────────
    v_mppt = inversor_validacion.get("rango_mppt", {})
    if not v_mppt.get("ok_global", True):
        alertas.append(Alerta(
            severidad=Severidad.ERROR,
            modulo="inverter",
            codigo="MPPT_FUERA_DE_RANGO",
            mensaje=v_mppt.get("mensaje", "String fuera del rango MPPT."),
        ))

    # ── Inversor — Corriente MPPT ────────────────────────────────────────────
    v_corr = inversor_validacion.get("corriente_mppt", {})
    if not v_corr.get("ok", True):
        alertas.append(Alerta(
            severidad=Severidad.ERROR,
            modulo="inverter",
            codigo="CORRIENTE_MPPT_EXCEDIDA",
            mensaje=v_corr.get("mensaje", "Corriente MPPT excedida."),
        ))

    # ── Inversor — Ratio DC/AC ───────────────────────────────────────────────
    v_ratio = inversor_validacion.get("ratio_dc_ac", {})
    if not v_ratio.get("ok", True):
        alertas.append(Alerta(
            severidad=Severidad.ADVERTENCIA,
            modulo="inverter",
            codigo="RATIO_DC_AC_FUERA_RANGO",
            mensaje=f"Ratio DC/AC: {v_ratio.get('ratio_DC_AC')} — {v_ratio.get('categoria')}",
        ))

    # ── Cables ───────────────────────────────────────────────────────────────
    cable_dc = cables.get("cable_DC", {})
    if not cable_dc.get("cumple", True):
        alertas.append(Alerta(
            severidad=Severidad.ADVERTENCIA,
            modulo="cable",
            codigo="CAIDA_TENSION_DC",
            mensaje=(
                f"Caída de tensión DC real ({cable_dc.get('caida_real_pct')}%) "
                f"supera el límite permitido ({cable_dc.get('delta_V_max_pct')}%)."
            ),
        ))

    cable_ac = cables.get("cable_AC", {})
    if not cable_ac.get("cumple", True):
        alertas.append(Alerta(
            severidad=Severidad.ADVERTENCIA,
            modulo="cable",
            codigo="CAIDA_TENSION_AC",
            mensaje=(
                f"Caída de tensión AC real ({cable_ac.get('caida_real_pct')}%) "
                f"supera el límite permitido ({cable_ac.get('delta_V_max_pct')}%)."
            ),
        ))

    # ── Protecciones ────────────────────────────────────────────────────────
    fusible = protecciones.get("fusible_dc_por_string", {})
    if fusible and not fusible.get("ok", True):
        alertas.append(Alerta(
            severidad=Severidad.ADVERTENCIA,
            modulo="protections",
            codigo="FUSIBLE_FUERA_RANGO",
            mensaje=fusible.get("mensaje", "Fusible DC fuera del rango permitido."),
        ))

    # ── Resumen ──────────────────────────────────────────────────────────────
    conteo = {s.value: 0 for s in Severidad}
    for a in alertas:
        conteo[a.severidad.value] += 1

    hay_errores = conteo[Severidad.ERROR.value] > 0
    ok_global = not hay_errores

    return {
        "ok_global": ok_global,
        "total_alertas": len(alertas),
        "conteo": conteo,
        "alertas": [
            {
                "severidad": a.severidad.value,
                "modulo": a.modulo,
                "codigo": a.codigo,
                "mensaje": a.mensaje,
            }
            for a in alertas
        ],
        "resumen": (
            "Sistema válido — sin errores críticos."
            if ok_global
            else f"Sistema con {conteo[Severidad.ERROR.value]} error(es) crítico(s). Revisar antes de proceder."
        ),
    }
