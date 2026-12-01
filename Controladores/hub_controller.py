from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from supplyhub.services.kpis_service import kpis_hub


@login_required
def hub_index(request):
    """Inicio autenticado con resumen ejecutivo de ambos módulos."""
    return render(
        request,
        "hub/index.html",
        {
            "page_title": "SupplyHub",
            "foundation_ready": True,
            "auth_ready": True,
            "step3_ready": True,
            "kpis": kpis_hub(),
        },
    )
