"""Importación masiva de Supplier Sites desde Excel (reporte Oracle/SplashBI XXGQ)."""
from __future__ import annotations

import re
import unicodedata
import openpyxl
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction

from supplyhub.models import LineaOC, SupplierSite


def _norm(value) -> str:
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", text).strip().lower()


def _clean_str(value, max_len: int) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    if text.lower() in {"nan", "none", "null"}:
        return ""
    return text[:max_len]


def _extract_first_valid_email(*candidates) -> str:
    for raw in candidates:
        text = _clean_str(raw, 500)
        if not text:
            continue
        for part in re.split(r"[,;\s]+", text):
            email = part.strip().lower()
            if not email or "@" not in email:
                continue
            try:
                validate_email(email)
                return email[:254]
            except ValidationError:
                continue
    return ""


def _map_columns(headers: list[str]) -> dict[str, int]:
    aliases = {
        "proveedor": {"supplier name", "proveedor", "supplier"},
        "codigo": {"supplier site code", "supplier site", "site code", "codigo", "sitio"},
        "planta": {"operating unit", "planta", "plant", "ship to org name", "unidad operativa"},
        "correo_principal": {"email address", "correo", "email", "e-mail"},
        "correo_contacto": {"contact email address", "correo contacto", "contact email"},
        "telefono": {"phone", "telefono", "telephone"},
        "area": {"area code", "lada"},
        "contacto": {"contact", "contact name", "contacto", "alternate name"},
    }
    col_map: dict[str, int] = {}
    for idx, raw_header in enumerate(headers):
        h = _norm(raw_header)
        for field, names in aliases.items():
            if h in names and field not in col_map:
                col_map[field] = idx
    return col_map


@transaction.atomic
def importar_supplier_sites_excel(archivo) -> dict:
    """Lee el reporte XXGQ Supplier Sites Detail (.xlsx) y crea/actualiza SupplierSite."""
    try:
        wb = openpyxl.load_workbook(archivo, read_only=True, data_only=True)
    except Exception as exc:
        raise ValueError("No se pudo leer el archivo Excel de Supplier Sites.") from exc

    sheet_name = "Data" if "Data" in wb.sheetnames else wb.sheetnames[0]
    ws = wb[sheet_name]

    rows_iter = ws.iter_rows(values_only=True)
    header_row = None
    col_map: dict[str, int] = {}

    for row in rows_iter:
        if not row or not any(row):
            continue
        candidate_headers = [str(cell or "") for cell in row]
        candidate_map = _map_columns(candidate_headers)
        if "proveedor" in candidate_map and "codigo" in candidate_map:
            header_row = candidate_headers
            col_map = candidate_map
            break

    if not header_row:
        wb.close()
        raise ValueError(
            "El archivo no contiene las columnas esperadas ('Supplier Name' y 'Supplier Site Code')."
        )

    insertados = 0
    actualizados = 0
    omitidos = 0
    errores: list[str] = []

    def _cell(row_vals, key: str):
        idx = col_map.get(key)
        if idx is None or idx >= len(row_vals):
            return None
        return row_vals[idx]

    for row_num, row in enumerate(rows_iter, start=2):
        if not row or not any(row):
            continue

        proveedor = _clean_str(_cell(row, "proveedor"), 200)
        codigo = _clean_str(_cell(row, "codigo"), 100)
        planta = _clean_str(_cell(row, "planta"), 100) or "GENERAL"

        if not proveedor or not codigo:
            omitidos += 1
            continue

        correo = _extract_first_valid_email(
            _cell(row, "correo_contacto"),
            _cell(row, "correo_principal"),
        )
        area = _clean_str(_cell(row, "area"), 10)
        phone = _clean_str(_cell(row, "telefono"), 30)
        telefono = f"({area}) {phone}".strip() if area and phone else (phone or area)
        telefono = telefono[:40]
        contacto = _clean_str(_cell(row, "contacto"), 150)

        existing = SupplierSite.objects.filter(
            proveedor__iexact=proveedor,
            codigo__iexact=codigo,
            planta__iexact=planta,
        ).first()

        if existing:
            changed_fields = []
            if correo and existing.correo != correo:
                existing.correo = correo
                changed_fields.append("correo")
            if telefono and existing.telefono != telefono:
                existing.telefono = telefono
                changed_fields.append("telefono")
            if contacto and existing.contacto != contacto:
                existing.contacto = contacto
                changed_fields.append("contacto")
            if not existing.activo:
                existing.activo = True
                changed_fields.append("activo")
            if changed_fields:
                changed_fields.append("actualizado_en")
                existing.save(update_fields=changed_fields)
                actualizados += 1
            else:
                omitidos += 1
        else:
            SupplierSite.objects.create(
                proveedor=proveedor,
                codigo=codigo,
                planta=planta,
                contacto=contacto,
                correo=correo,
                telefono=telefono,
                activo=True,
            )
            insertados += 1

        # Sincronizar correo en partidas abiertas que aún no tengan correo asignado
        if correo:
            LineaOC.objects.filter(
                orden__proveedor__iexact=proveedor,
                correo_proveedor="",
            ).exclude(
                orden__planta_normalizada="MACIMEX_TENANGO"
            ).update(correo_proveedor=correo)

    wb.close()
    return {
        "insertados": insertados,
        "actualizados": actualizados,
        "omitidos": omitidos,
        "errores": errores[:20],
    }