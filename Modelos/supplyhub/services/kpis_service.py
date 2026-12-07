"""
Servicio de cálculo de KPIs operativos para el dashboard de SupplyHub.
Centraliza las consultas de indicadores para evitar duplicación entre controladores.
"""
from datetime import date
from django.db.models import Count, Q, Sum
from supplyhub.models import LineaOC, OrdenCompra, RFQCapex


def kpis_seguimiento_oc() -> dict:
    """
    Calcula KPIs operativos del módulo de Seguimiento OC (Jacqueline).
    Excluye Macimex Tenango (misma regla que el índice).

    Retorna dict con:
        - total_lineas: líneas activas totales
        - lineas_vencidas: Need By pasada con cantidad pendiente > 0
        - lineas_en_tiempo: pendientes con fecha futura o sin fecha
        - lineas_completadas: cantidad_pendiente == 0
        - total_oc: órdenes de compra distintas
        - pct_recibido: % de cantidad recibida sobre cantidad solicitada total
        - criticas: líneas vencidas hace más de 15 días con pendiente
        - sin_proveedor_email: líneas sin correo de proveedor
    """
    hoy = date.today()

    base_lineas = LineaOC.objects.filter(
        orden__planta_normalizada__in=[
            OrdenCompra.PlantaNormalizada.MAQ_RA,
            OrdenCompra.PlantaNormalizada.DESCONOCIDA,
        ]
    )

    total_lineas = base_lineas.count()
    total_oc = OrdenCompra.objects.exclude(
        planta_normalizada=OrdenCompra.PlantaNormalizada.MACIMEX_TENANGO
    ).count()

    # Líneas con pendiente vencido
    lineas_vencidas = base_lineas.filter(
        cantidad_pendiente__gt=0,
        fecha_original__lt=hoy,
    ).count()

    # Críticas: vencidas hace más de 15 días
    from datetime import timedelta
    criticas = base_lineas.filter(
        cantidad_pendiente__gt=0,
        fecha_original__lt=hoy - timedelta(days=15),
    ).count()

    # Completadas: sin pendiente
    lineas_completadas = base_lineas.filter(cantidad_pendiente=0).count()

    # En tiempo: pendiente con fecha futura o sin fecha
    lineas_en_tiempo = base_lineas.filter(
        cantidad_pendiente__gt=0,
    ).filter(
        Q(fecha_original__gte=hoy) | Q(fecha_original__isnull=True)
    ).count()

    # % recibido global
    agg = base_lineas.aggregate(
        total_sol=Sum('cantidad_solicitada'),
        total_rec=Sum('cantidad_recibida'),
    )
    total_sol = float(agg['total_sol'] or 0)
    total_rec = float(agg['total_rec'] or 0)
    pct_recibido = round((total_rec / total_sol * 100), 1) if total_sol > 0 else 0.0

    # Sin correo de proveedor y con pendiente
    sin_proveedor_email = base_lineas.filter(
        cantidad_pendiente__gt=0,
        correo_proveedor='',
    ).count()

    return {
        "total_oc": total_oc,
        "total_lineas": total_lineas,
        "lineas_vencidas": lineas_vencidas,
        "lineas_en_tiempo": lineas_en_tiempo,
        "lineas_completadas": lineas_completadas,
        "criticas": criticas,
        "pct_recibido": pct_recibido,
        "sin_proveedor_email": sin_proveedor_email,
    }


def kpis_rfq_capex() -> dict:
    """
    Calcula KPIs operativos del módulo RFQ/CAPEX (Edith).

    Retorna dict con:
        - total: total de RFQ registrados
        - pendientes: pendientes de decisión
        - cotizacion: en estado cotización
        - concluidas: concluidas
        - con_oc: RFQ que ya tienen OC asignada
        - sin_comparativa: RFQ en cotización sin comparativa
        - en_tiempo: RFQ marcados como en tiempo
    """
    total = RFQCapex.objects.count()

    pendientes = RFQCapex.objects.filter(
        decision_seguimiento=RFQCapex.Decision.PENDIENTE
    ).count()

    cotizacion = RFQCapex.objects.filter(
        estado=RFQCapex.Estado.COTIZACION
    ).count()

    concluidas = RFQCapex.objects.filter(
        estado=RFQCapex.Estado.CONCLUIDA
    ).count()

    # Con OC asignada (numero_oc no vacío)
    con_oc = RFQCapex.objects.exclude(
        Q(numero_oc__isnull=True) | Q(numero_oc='')
    ).count()

    # En cotización sin comparativa cargada
    sin_comparativa = RFQCapex.objects.filter(
        estado=RFQCapex.Estado.COTIZACION,
    ).filter(
        Q(comparativa__isnull=True) | Q(comparativa='')
    ).count()

    # Marcados como en tiempo (campo CharField "SI"/"NO")
    en_tiempo = RFQCapex.objects.filter(en_tiempo__iexact='SI').count()

    return {
        "total": total,
        "pendientes": pendientes,
        "cotizacion": cotizacion,
        "concluidas": concluidas,
        "con_oc": con_oc,
        "sin_comparativa": sin_comparativa,
        "en_tiempo": en_tiempo,
    }


def kpis_hub() -> dict:
    """
    KPIs consolidados para la página principal del Hub.
    Une los datos de ambos módulos para el resumen ejecutivo.
    """
    from supplyhub.services.alertas_service import resumen_alertas
    oc = kpis_seguimiento_oc()
    rfq = kpis_rfq_capex()
    alertas = resumen_alertas()
    return {
        "oc": oc,
        "rfq": rfq,
        "alertas_oc": alertas,
        # Banner de alertas críticas cruzadas para el hub
        "alertas": alertas["total_urgentes"] + rfq["pendientes"],
    }
