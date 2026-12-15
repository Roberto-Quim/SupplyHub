"""
Servicio de exportación a Excel para SupplyHub.
Genera archivos .xlsx descargables respetando los filtros aplicados
en los listados. No escribe nada en disco: devuelve bytes en memoria.
"""
from datetime import datetime
from io import BytesIO

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from supplyhub.models import LineaOC, OrdenCompra, RFQCapex


# ─── Paleta corporativa ───────────────────────────────────────────────────────
_PINK  = "E6007E"   # Questum brand
_GRAY  = "F3F4F6"   # Header alternativo
_WHITE = "FFFFFF"
_RED   = "FEE2E2"   # Fila vencida
_GREEN = "D1FAE5"   # Fila completada
_AMBER = "FEF3C7"   # Fila en tiempo / advertencia


def _safe_excel_cell(value):
    """Neutraliza fórmulas en celdas de texto libre para evitar formula injection."""
    if isinstance(value, str) and value.startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def _header_style(ws, row: int, columns: list[str]) -> None:
    """Aplica estilo de cabecera corporativo a la fila indicada."""
    fill = PatternFill(fill_type="solid", fgColor=_PINK)
    font = Font(bold=True, color=_WHITE, size=10)
    for col_idx, _ in enumerate(columns, start=1):
        cell = ws.cell(row=row, column=col_idx)
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _autofit(ws) -> None:
    """Ajusta el ancho de cada columna al contenido máximo (máx. 60 chars)."""
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            try:
                max_len = max(max_len, len(str(cell.value or "")))
            except Exception:
                pass
        ws.column_dimensions[col_letter].width = min(max_len + 4, 62)


def _freeze_and_filter(ws) -> None:
    """Fija la primera fila y activa autofiltros."""
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


# ─── Exportación RFQ / CAPEX ─────────────────────────────────────────────────

RFQ_COLUMNS = [
    ("RFQ / Pedido",           lambda r: r.rfq),
    ("Descripción",            lambda r: r.descripcion),
    ("Solicitante",            lambda r: r.solicitante),
    ("Planta",                 lambda r: r.get_planta_display()),
    ("Clave CAPEX",            lambda r: r.clave_capex or ""),
    ("Estado",                 lambda r: r.get_estado_display()),
    ("Decisión",               lambda r: r.get_decision_seguimiento_display()),
    ("Proveedor Seleccionado", lambda r: r.proveedor_seleccionado or ""),
    ("# OC",                   lambda r: r.numero_oc or ""),
    ("Fecha OC",               lambda r: r.fecha_oc.isoformat() if r.fecha_oc else ""),
    ("En Tiempo",              lambda r: r.en_tiempo or ""),
    ("Tiempo Total (días)",    lambda r: r.tiempo_total if r.tiempo_total is not None else ""),
    ("Comparativa",            lambda r: r.comparativa or ""),
    ("Fecha Arranque",         lambda r: r.fecha_arranque.isoformat() if r.fecha_arranque else ""),
    ("Fecha Entrega",          lambda r: r.fecha_entrega.isoformat() if r.fecha_entrega else ""),
    ("Creado Por",             lambda r: r.creado_por or ""),
    ("Actualizado",            lambda r: r.actualizado_en.strftime("%d/%m/%Y %H:%M") if r.actualizado_en else ""),
]


def exportar_rfq_excel(queryset) -> bytes:
    """
    Genera un archivo Excel con los RFQ del queryset proporcionado.
    Devuelve bytes listos para servir como descarga HTTP.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "RFQ-CAPEX"

    headers = [col[0] for col in RFQ_COLUMNS]
    ws.append(headers)
    _header_style(ws, 1, headers)

    today = datetime.today().date()

    for rfq in queryset:
        row_data = [_safe_excel_cell(extractor(rfq)) for _, extractor in RFQ_COLUMNS]
        ws.append(row_data)

        # Color de fila según estado
        fill_color = None
        if rfq.estado == RFQCapex.Estado.CONCLUIDA:
            fill_color = _GREEN
        elif rfq.decision_seguimiento == RFQCapex.Decision.PENDIENTE:
            fill_color = _AMBER

        if fill_color:
            fill = PatternFill(fill_type="solid", fgColor=fill_color)
            for cell in ws[ws.max_row]:
                cell.fill = fill

    _freeze_and_filter(ws)
    _autofit(ws)

    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


# ─── Exportación Seguimiento OC ───────────────────────────────────────────────

OC_COLUMNS = [
    # Cabecera de OC
    ("OC #",                   lambda l: l.orden.numero_oc),
    ("Release",                lambda l: l.release or ""),
    ("Línea",                  lambda l: l.numero_linea),
    ("Proveedor",              lambda l: l.orden.proveedor),
    ("Planta Original",        lambda l: l.orden.planta_original or ""),
    ("Planta Normalizada",     lambda l: l.orden.get_planta_normalizada_display()),
    ("Comprador",              lambda l: l.orden.comprador or ""),
    ("Moneda",                 lambda l: l.orden.moneda or ""),
    # Datos de línea
    ("Código Artículo",        lambda l: l.codigo_articulo or ""),
    ("Descripción",            lambda l: l.descripcion or ""),
    ("UM",                     lambda l: l.unidad_medida or ""),
    ("Cant. Solicitada",       lambda l: float(l.cantidad_solicitada) if l.cantidad_solicitada else 0),
    ("Cant. Recibida",         lambda l: float(l.cantidad_recibida) if l.cantidad_recibida else 0),
    ("Cant. Pendiente",        lambda l: float(l.cantidad_pendiente) if l.cantidad_pendiente else 0),
    ("Precio Unitario",        lambda l: float(l.precio_unitario) if l.precio_unitario else 0),
    ("Importe Pendiente",      lambda l: round(float(l.precio_unitario or 0) * float(l.cantidad_pendiente or 0), 2)),
    # Fechas
    ("Fecha Need By",          lambda l: l.fecha_original.isoformat() if l.fecha_original else ""),
    ("Fecha Comprometida",     lambda l: l.fecha_comprometida.isoformat() if l.fecha_comprometida else ""),
    ("Fecha Revisada",         lambda l: l.fecha_revisada.isoformat() if l.fecha_revisada else ""),
    # Seguimiento
    ("Estado Entrega",         lambda l: l.get_estado_entrega_display()),
    ("Días Tarde",             lambda l: l.dias_tarde if l.dias_tarde else 0),
    ("Estatus Necesidad",      lambda l: l.estatus_necesidad or ""),
    ("Comentario Actual",      lambda l: l.comentario_actual or ""),
    ("Correo Proveedor",       lambda l: l.correo_proveedor or ""),
    # Inventario
    ("Stock",                  lambda l: float(l.stock) if l.stock else 0),
    ("MIN/MAX",                lambda l: l.min_max or ""),
]


def exportar_oc_excel(queryset_ordenes) -> bytes:
    """
    Genera un Excel con todas las líneas de las OC del queryset.
    Una fila por línea de OC (aplanado), no por orden.
    Devuelve bytes listos para servir como descarga HTTP.
    """
    from datetime import date as date_type

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Seguimiento-OC"

    headers = [col[0] for col in OC_COLUMNS]
    ws.append(headers)
    _header_style(ws, 1, headers)

    hoy = date_type.today()

    lineas = (
        LineaOC.objects
        .filter(orden__in=queryset_ordenes)
        .select_related("orden")
        .order_by("orden__numero_oc", "release", "numero_linea")
    )

    for linea in lineas:
        row_data = [_safe_excel_cell(extractor(linea)) for _, extractor in OC_COLUMNS]
        ws.append(row_data)

        # Semáforo visual
        fill_color = None
        pendiente = float(linea.cantidad_pendiente or 0)
        fecha = linea.fecha_original

        if pendiente == 0:
            fill_color = _GREEN
        elif fecha and fecha < hoy:
            fill_color = _RED
        # else: sin color (blanco por defecto)

        if fill_color:
            fill = PatternFill(fill_type="solid", fgColor=fill_color)
            for cell in ws[ws.max_row]:
                cell.fill = fill

    _freeze_and_filter(ws)
    _autofit(ws)

    # Segunda hoja: resumen por OC
    ws2 = wb.create_sheet(title="Resumen por OC")
    ws2.append(["OC #", "Proveedor", "Planta", "Total Líneas", "Líneas Completadas", "Líneas Pendientes", "Líneas Vencidas"])
    _header_style(ws2, 1, [""] * 7)

    for orden in queryset_ordenes.prefetch_related("lineas"):
        total = orden.lineas.count()
        completadas = orden.lineas.filter(cantidad_pendiente=0).count()
        pendientes_count = orden.lineas.filter(cantidad_pendiente__gt=0).count()
        vencidas = orden.lineas.filter(cantidad_pendiente__gt=0, fecha_original__lt=hoy).count()
        ws2.append([
            _safe_excel_cell(orden.numero_oc),
            _safe_excel_cell(orden.proveedor),
            _safe_excel_cell(orden.get_planta_normalizada_display()),
            total,
            completadas,
            pendientes_count,
            vencidas,
        ])

    _freeze_and_filter(ws2)
    _autofit(ws2)

    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
