from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from supplyhub.services.importacion_rfq_service import importar_rfq_capex_excel
from supplyhub.services.prevision_rfq_service import previsualizar_rfq_excel

from supplyhub.forms import RFQCapexForm, RFQDecisionForm, RFQEstadoForm
from supplyhub.models import RFQCapex
from supplyhub.services.permission_guard import supplyhub_route_required
from supplyhub.services.rfq_capex_service import (
    actor_from_request,
    change_decision,
    change_status,
    create_rfq,
    update_rfq,
)
from supplyhub.services.kpis_service import kpis_rfq_capex
from supplyhub.services.exportacion_service import exportar_rfq_excel

RFQ_ROUTE = "/hub/rfq-capex/"

# En Controladores/rfq_capex_controller.py

@supplyhub_route_required(RFQ_ROUTE)
def rfq_capex_import(request):
    """Importación de RFQ/CAPEX en dos pasos: vista previa y confirmación."""
    if request.method not in ("GET", "POST"):
        return HttpResponseNotAllowed(["GET", "POST"])

    if request.method == "POST":
        # Paso 1: Previsualización sin persistir en BD
        if request.FILES.get("archivo") and not request.POST.get("confirmar"):
            prevision = previsualizar_rfq_excel(request.FILES["archivo"])
            return render(request, "rfq_capex/importar_previa.html", {
                "page_title": "Vista Previa Importación RFQ/CAPEX",
                "prevision": prevision,
                "tiene_errores": prevision["resumen"]["errores"] > 0,
            })

        # Paso 2: Confirmación con re-subida del archivo revisado
        if request.FILES.get("archivo_confirmado") and request.POST.get("confirmar"):
            try:
                resumen = importar_rfq_capex_excel(
                    request.FILES["archivo_confirmado"],
                    actor_from_request(request),
                )
            except (ValueError, OSError):
                messages.error(request, "No se pudo leer el archivo Excel.")
                return render(request, "rfq_capex/importar.html", {
                    "page_title": "Importar RFQ / CAPEX desde Excel",
                })
            messages.success(
                request,
                f"Importación completada: {resumen['insertados']} RFQ creados, "
                f"{resumen['actualizados']} actualizados.",
            )
            for error in resumen.get("errores", []):
                messages.error(request, error)
            return redirect("supplyhub:rfq_capex_index")

        messages.error(request, "Selecciona un archivo Excel válido.")

    return render(request, "rfq_capex/importar.html", {
        "page_title": "Importar RFQ / CAPEX desde Excel",
    })

@supplyhub_route_required(RFQ_ROUTE)
def rfq_capex_index(request):
    qs = RFQCapex.objects.all()

    query = (request.GET.get("q") or "").strip()
    estado = (request.GET.get("estado") or "").strip()
    planta = (request.GET.get("planta") or "").strip()
    decision = (request.GET.get("decision") or "").strip()

    if query:
        qs = qs.filter(
            Q(rfq__icontains=query)
            | Q(descripcion__icontains=query)
            | Q(solicitante__icontains=query)
            | Q(clave_capex__icontains=query)
        )
    if estado:
        qs = qs.filter(estado=estado)
    if planta:
        qs = qs.filter(planta=planta)
    if decision:
        qs = qs.filter(decision_seguimiento=decision)

    context = {
        "page_title": "RFQ / CAPEX",
        "rfqs": qs[:100],
        "query": query,
        "selected_estado": estado,
        "selected_planta": planta,
        "selected_decision": decision,
        "estado_choices": RFQCapex.Estado.choices,
        "planta_choices": RFQCapex.Planta.choices,
        "decision_choices": RFQCapex.Decision.choices,
        "stats": kpis_rfq_capex(),
    }
    return render(request, "rfq_capex/index.html", context)


@supplyhub_route_required(RFQ_ROUTE)
def rfq_capex_create(request):
    form = RFQCapexForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        cleaned_data = form.cleaned_data.copy()
        # Limpiar el carácter '#' para guardar números limpios de RFQ
        if "rfq" in cleaned_data and cleaned_data["rfq"]:
            cleaned_data["rfq"] = str(cleaned_data["rfq"]).replace("#", "").strip()

        rfq = create_rfq(
            cleaned_data=cleaned_data,
            actor=actor_from_request(request),
        )
        messages.success(request, f"RFQ {rfq.rfq} creado.")
        return redirect("supplyhub:rfq_capex_detail", pk=rfq.pk)

    return render(
        request,
        "rfq_capex/form.html",
        {"form": form, "page_title": "Nuevo RFQ / CAPEX", "editing": False},
    )


@supplyhub_route_required(RFQ_ROUTE)
def rfq_capex_edit(request, pk: int):
    rfq = get_object_or_404(RFQCapex, pk=pk)
    form = RFQCapexForm(request.POST or None, instance=rfq)
    if request.method == "POST" and form.is_valid():
        cleaned_data = form.cleaned_data.copy()
        if "rfq" in cleaned_data and cleaned_data["rfq"]:
            cleaned_data["rfq"] = str(cleaned_data["rfq"]).replace("#", "").strip()

        update_rfq(
            instance=rfq,
            cleaned_data=cleaned_data,
            actor=actor_from_request(request),
        )
        messages.success(request, f"RFQ {rfq.rfq} actualizado.")
        return redirect("supplyhub:rfq_capex_detail", pk=rfq.pk)

    return render(
        request,
        "rfq_capex/form.html",
        {
            "form": form,
            "page_title": f"Editar RFQ {rfq.rfq}",
            "editing": True,
            "rfq_obj": rfq,
        },
    )


@supplyhub_route_required(RFQ_ROUTE)
def rfq_capex_detail(request, pk: int):
    rfq = get_object_or_404(RFQCapex, pk=pk)
    return render(
        request,
        "rfq_capex/detail.html",
        {
            "rfq_obj": rfq,
            "estado_form": RFQEstadoForm(initial={"estado": rfq.estado}),
            "decision_form": RFQDecisionForm(
                initial={
                    "decision_seguimiento": rfq.decision_seguimiento,
                    "proveedor_seleccionado": rfq.proveedor_seleccionado,
                }
            ),
        },
    )


@supplyhub_route_required(RFQ_ROUTE)
def rfq_capex_status(request, pk: int):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    rfq = get_object_or_404(RFQCapex, pk=pk)
    form = RFQEstadoForm(request.POST)
    if form.is_valid():
        change_status(
            instance=rfq,
            new_status=form.cleaned_data["estado"],
            actor=actor_from_request(request),
            comment=form.cleaned_data.get("comentario", ""),
        )
        messages.success(request, "Estado actualizado.")
    else:
        messages.error(request, "No fue posible actualizar el estado.")
    return redirect("supplyhub:rfq_capex_detail", pk=pk)


@supplyhub_route_required(RFQ_ROUTE)
def rfq_capex_decision(request, pk: int):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    rfq = get_object_or_404(RFQCapex, pk=pk)
    form = RFQDecisionForm(request.POST)
    if form.is_valid():
        # Obtener la decisión soportando ambas llaves
        new_decision = form.cleaned_data.get("decision_seguimiento") or form.cleaned_data.get("decision")
        change_decision(
            instance=rfq,
            new_decision=new_decision,
            actor=actor_from_request(request),
            reason=form.cleaned_data.get("motivo", ""),
            selected_supplier=form.cleaned_data.get("proveedor_seleccionado", ""),
        )
        messages.success(request, "Decisión de seguimiento actualizada.")
    else:
        messages.error(request, "No fue posible actualizar la decisión.")
    return redirect("supplyhub:rfq_capex_detail", pk=pk)

@supplyhub_route_required(RFQ_ROUTE)
def rfq_capex_export(request):
    """
    Descarga un archivo Excel con los RFQ actualmente filtrados.
    Acepta los mismos parámetros GET que rfq_capex_index (q, estado, planta, decision).
    """
    from django.http import HttpResponse
    from datetime import datetime

    qs = RFQCapex.objects.all()

    query    = (request.GET.get("q")        or "").strip()
    estado   = (request.GET.get("estado")   or "").strip()
    planta   = (request.GET.get("planta")   or "").strip()
    decision = (request.GET.get("decision") or "").strip()

    if query:
        qs = qs.filter(
            Q(rfq__icontains=query)
            | Q(descripcion__icontains=query)
            | Q(solicitante__icontains=query)
            | Q(clave_capex__icontains=query)
        )
    if estado:
        qs = qs.filter(estado=estado)
    if planta:
        qs = qs.filter(planta=planta)
    if decision:
        qs = qs.filter(decision_seguimiento=decision)

    xlsx_bytes = exportar_rfq_excel(qs)
    fecha = datetime.today().strftime("%Y%m%d")
    filename = f"RFQ_CAPEX_{fecha}.xlsx"

    response = HttpResponse(
        xlsx_bytes,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response
