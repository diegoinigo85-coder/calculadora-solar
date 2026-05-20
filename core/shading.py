"""
shading.py — Módulo 7: Separación entre filas y análisis de sombras
Motor FV | Diego

Calcula la distancia mínima entre filas de paneles para evitar sombras
en el peor momento del año (solsticio de invierno, hora solar mínima).
"""

import math


def angulo_solar_minimo(latitud: float) -> float:
    """
    Calcula el ángulo de elevación solar mínimo en el solsticio de invierno
    al mediodía solar. Este es el caso crítico de diseño para separación de filas.

    Fórmula aproximada:
        alpha_min = 90° - latitud - 23.45°  (declinación en solsticio de invierno)

    Para el hemisferio norte: solsticio de invierno ≈ 21 de diciembre.
    Para el hemisferio sur: el signo se invierte automáticamente con latitud negativa.

    Args:
        latitud : Latitud del sitio en grados decimales.
                  Norte positivo, Sur negativo.

    Returns:
        alpha_min en grados
    """
    declinacion_invierno = -23.45   # grados, solsticio de diciembre
    alpha = 90 - abs(latitud) + declinacion_invierno
    return round(max(alpha, 5.0), 2)   # mínimo 5° para evitar división por cero


def calcular_altura_proyectada(L_panel_m: float, tilt_deg: float) -> float:
    """
    Altura vertical proyectada del panel instalado con inclinación.

    H = L_panel × sin(tilt)

    Args:
        L_panel_m : Longitud del panel en la dirección de la inclinación (m).
                    Si el panel está en retrato (vertical), es la dimensión mayor.
        tilt_deg  : Ángulo de inclinación del panel respecto a la horizontal (°).

    Returns:
        H en metros
    """
    tilt_rad = math.radians(tilt_deg)
    return round(L_panel_m * math.sin(tilt_rad), 4)


def calcular_longitud_sombra(H: float, alpha_deg: float) -> float:
    """
    Longitud de sombra proyectada sobre el plano horizontal.

    Sombra = H / tan(alpha)

    Args:
        H         : Altura proyectada del panel (m)
        alpha_deg : Ángulo de elevación solar (°). Usar el mínimo del año.

    Returns:
        Longitud de sombra en metros
    """
    if alpha_deg <= 0:
        raise ValueError("El ángulo solar debe ser mayor a 0°.")
    alpha_rad = math.radians(alpha_deg)
    return round(H / math.tan(alpha_rad), 4)


def calcular_separacion_minima(
    L_panel_m: float,
    tilt_deg: float,
    latitud: float,
    margen_adicional: float = 0.0,
) -> dict:
    """
    Calcula la separación mínima entre filas de paneles (de inicio a inicio de fila).

    D_min = proyeccion_horizontal_panel + longitud_sombra + margen

    La proyección horizontal del panel también suma porque D se mide
    desde el inicio de una fila hasta el inicio de la siguiente.

    Args:
        L_panel_m       : Longitud del panel en la dirección de inclinación (m)
        tilt_deg        : Inclinación del panel (°)
        latitud         : Latitud del sitio (°). Norte +, Sur -.
        margen_adicional: Metros extra de seguridad adicionales. Default 0.

    Returns:
        dict completo con todos los valores intermedios y D_min
    """
    alpha = angulo_solar_minimo(latitud)
    H = calcular_altura_proyectada(L_panel_m, tilt_deg)
    sombra = calcular_longitud_sombra(H, alpha)
    proyeccion_h = round(L_panel_m * math.cos(math.radians(tilt_deg)), 4)
    D_min = round(proyeccion_h + sombra + margen_adicional, 4)

    return {
        "latitud_deg": latitud,
        "tilt_deg": tilt_deg,
        "L_panel_m": L_panel_m,
        "alpha_solar_min_deg": alpha,
        "H_proyectada_m": H,
        "proyeccion_horizontal_m": proyeccion_h,
        "longitud_sombra_m": sombra,
        "margen_adicional_m": margen_adicional,
        "D_min_m": D_min,
        "nota": (
            f"Con inclinación {tilt_deg}° en latitud {latitud}°, "
            f"el ángulo solar mínimo es {alpha}°. "
            f"Separación mínima fila a fila: {D_min} m."
        ),
    }
