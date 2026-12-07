"""
Servicio de alertas internas para SupplyHub.
Genera listas de líneas de OC que requieren atención inmediata,
clasificadas por urgencia, para mostrar en la UI sin enviar email.
"""
from datetime import date, timedelta

from django.db.models import Q

from supplyhub.models import LineaOC, OrdenCompra


URGENCIA_CRITICA  = "critica"   # vencida >15 días
URGENCIA_ALTA     = "alta"      # vencida 1-15 días
URGENCIA_MEDIA    = "media"     # vence en <= 3 días
URGENCIA_BAJA     = "baja"      # vence en 4-7 días
URGENCIA_INFO     = "info"      # sin fecha o futura > 7 días


def _dias_restantes(linea, hoy: date) -> int | None:
    """
    Días hasta la fecha de referencia (revisada > comprometida > original).
    Negativo = ya venció. None = sin fecha.
    """
    ref = linea.fecha_revisada or linea.fecha_comprometida or linea.fecha_original
    if ref is None:
        return None
    return (ref - hoy).days


def clasificar_urgencia(linea, hoy: date) -> tuple[str, int | None]:
    """
    Retorna (nivel_urgencia, dias_restantes).
    dias_restantes: negativo = vencida, 0 = hoy, positivo = días que quedan.
    """
    dias = _dias_restantes(linea, hoy)
    if dias is None:
        return URGENCIA_INFO, None
    if dias < -15:
        return URGENCIA_CRITICA, dias
    if dias < 0:
        return URGENCIA_ALTA, dias
    if dias <= 3:
        return URGENCIA_MEDIA, dias
    if dias <= 7:
        return URGENCIA_BAJA, dias
    return URGENCIA_INFO, dias


def alertas_lineas_oc(limite: int = 50) -> list[dict]:
    """
    Devuelve las líneas de OC pendientes ordenadas por urgencia, con metadatos
    para renderizar en la UI (sin enviar email).
    Excluye Macimex Tenango y líneas entregadas/canceladas.
    Límite: 50 líneas por defecto para mantener la vista manejable.

    Retorna lista de dicts con:
        - linea: instancia LineaOC
        - urgencia: nivel URGENCIA_*
        - dias_restantes: int o None
        - etiqueta: texto legible ("Vencida hace 3 días", "Vence hoy", etc.)
        - correo_ok: bool — el correo del proveedor es válido y no vacío
    """
    hoy = date.today()

    candidatas = (
        LineaOC.objects
        .exclude(orden__planta_normalizada=OrdenCompra.PlantaNormalizada.MACIMEX_TENANGO)
        .filter(orden__estado=OrdenCompra.EstadoOC.ABIERTA, cantidad_pendiente__gt=0)
        .exclude(estado_entrega__in=[
            LineaOC.EstadoEntrega.ENTREGADA,
            LineaOC.EstadoEntrega.CANCELADA,
        ])
        .select_related("orden")
    )

    resultados = []
    for linea in candidatas.iterator():
        urgencia, dias = clasificar_urgencia(linea, hoy)

        # Etiqueta legible
        if dias is None:
            etiqueta = "Sin fecha definida"
        elif dias < 0:
            etiqueta = f"Vencida hace {-dias} día{'s' if -dias != 1 else ''}"
        elif dias == 0:
            etiqueta = "Vence hoy"
        elif dias == 1:
            etiqueta = "Vence mañana"
        else:
            etiqueta = f"Vence en {dias} días"

        correo_ok = bool(linea.correo_proveedor and "@" in linea.correo_proveedor)

        resultados.append({
            "linea": linea,
            "urgencia": urgencia,
            "dias_restantes": dias,
            "etiqueta": etiqueta,
            "correo_ok": correo_ok,
        })

    # Ordenar: critica → alta → media → baja → info
    # Dentro de cada grupo, primero las más vencidas (dias más negativo primero)
    _orden = {URGENCIA_CRITICA: 0, URGENCIA_ALTA: 1, URGENCIA_MEDIA: 2, URGENCIA_BAJA: 3, URGENCIA_INFO: 4}
    resultados.sort(key=lambda r: (
        _orden[r["urgencia"]],
        r["dias_restantes"] if r["dias_restantes"] is not None else 9999,
    ))

    return resultados[:limite]


def resumen_alertas() -> dict:
    """
    Resumen rápido de conteos por nivel de urgencia.
    Usado por el dashboard y el badge del menú.
    """
    hoy = date.today()
    alertas = alertas_lineas_oc(limite=9999)  # conteo completo
    conteos = {
        URGENCIA_CRITICA: 0,
        URGENCIA_ALTA: 0,
        URGENCIA_MEDIA: 0,
        URGENCIA_BAJA: 0,
        URGENCIA_INFO: 0,
    }
    for a in alertas:
        conteos[a["urgencia"]] += 1

    return {
        "critica": conteos[URGENCIA_CRITICA],
        "alta": conteos[URGENCIA_ALTA],
        "media": conteos[URGENCIA_MEDIA],
        "baja": conteos[URGENCIA_BAJA],
        "total_urgentes": conteos[URGENCIA_CRITICA] + conteos[URGENCIA_ALTA] + conteos[URGENCIA_MEDIA],
    }
