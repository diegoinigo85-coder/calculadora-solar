"""
string_design.py — Módulo 3: Configuración de strings
Motor FV | Diego

Define la configuración final Ns×Np, calcula la potencia instalada real
y detecta casos donde Np no es número entero.
"""

import math


def seleccionar_ns(
    N_mod: int,
    Ns_min: int,
    Ns_max_efectivo: int,
    preferir: str = "maximo",
) -> dict:
    """
    Selecciona el número óptimo de paneles en serie (Ns) dentro del rango válido.

    Estrategia:
        - "maximo"  → Ns más alto posible (menos strings en paralelo, menor corriente)
        - "minimo"  → Ns más bajo posible (más margen de temperatura)
        - "optimo"  → Ns que da el Np más cercano a número entero

    Args:
        N_mod              : Número de módulos calculado por energy.py
        Ns_min             : Mínimo de paneles por string (thermal.py)
        Ns_max_efectivo    : Máximo de paneles por string (thermal.py)
        preferir           : Estrategia de selección ("maximo", "minimo", "optimo")

    Returns:
        dict con Ns seleccionado, Np_exacto, Np_redondeado, N_mod_real, P_instalada_real
    """
    if Ns_min > Ns_max_efectivo:
        raise ValueError(
            f"Rango inválido: Ns_min={Ns_min} > Ns_max={Ns_max_efectivo}. "
            "Revisa la combinación panel/inversor."
        )

    rango = list(range(Ns_min, Ns_max_efectivo + 1))

    if preferir == "maximo":
        Ns = Ns_max_efectivo
    elif preferir == "minimo":
        Ns = Ns_min
    elif preferir == "optimo":
        # Busca el Ns que produce el Np más cercano a entero
        mejor_Ns = Ns_min
        mejor_residuo = abs((N_mod / Ns_min) - round(N_mod / Ns_min))
        for ns in rango:
            residuo = abs((N_mod / ns) - round(N_mod / ns))
            if residuo < mejor_residuo:
                mejor_residuo = residuo
                mejor_Ns = ns
        Ns = mejor_Ns
    else:
        raise ValueError("'preferir' debe ser 'maximo', 'minimo' u 'optimo'.")

    return calcular_configuracion(N_mod, Ns)


def calcular_configuracion(N_mod: int, Ns: int) -> dict:
    """
    Calcula la configuración completa para un Ns dado.

    Args:
        N_mod : Número de módulos requerido
        Ns    : Número de paneles en serie elegido

    Returns:
        dict con Ns, Np_exacto, Np, N_mod_real, advertencia si Np no es entero
    """
    if Ns <= 0:
        raise ValueError("Ns debe ser mayor a cero.")

    Np_exacto = N_mod / Ns
    Np = math.ceil(Np_exacto)          # Siempre redondear arriba para no quedar corto
    N_mod_real = Np * Ns               # Módulos reales instalados

    es_entero = (N_mod % Ns == 0)
    diferencia = N_mod_real - N_mod    # Módulos extra por redondeo

    advertencia = None
    if not es_entero:
        advertencia = (
            f"Np no es entero exacto ({Np_exacto:.2f}). "
            f"Se instalan {N_mod_real} módulos ({diferencia} extra) para completar "
            f"{Np} strings de {Ns} paneles. "
            "Considera ajustar Ns para minimizar el excedente."
        )

    return {
        "Ns": Ns,
        "Np_exacto": round(Np_exacto, 4),
        "Np": Np,
        "N_mod_requerido": N_mod,
        "N_mod_real": N_mod_real,
        "modulos_extra": diferencia,
        "configuracion_str": f"{Np} strings × {Ns} paneles",
        "advertencia_np": advertencia,
    }


def calcular_potencia_real(N_mod_real: int, P_mod_W: float) -> dict:
    """
    Calcula la potencia FV realmente instalada tras ajuste de configuración.

    Args:
        N_mod_real : Módulos reales instalados (Np × Ns)
        P_mod_W    : Potencia STC del módulo (W)

    Returns:
        dict con P_instalada_W y P_instalada_kWp
    """
    P_instalada_W = N_mod_real * P_mod_W
    return {
        "P_instalada_W": round(P_instalada_W, 2),
        "P_instalada_kWp": round(P_instalada_W / 1000, 4),
    }
