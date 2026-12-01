"""
Tests para FASE D: Exportación de datos a Excel.
Verifica que los servicios generen bytes válidos y que las vistas HTTP
devuelvan el Content-Type y Content-Disposition correctos.
"""
from datetime import date, timedelta
from io import BytesIO

import openpyxl
from django.test import Client, TestCase
from django.contrib.auth.models import User

from supplyhub.models import LineaOC, OrdenCompra, RFQCapex
from supplyhub.services.exportacion_service import exportar_oc_excel, exportar_rfq_excel


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _rfq(**kwargs):
    defaults = dict(
        rfq="99001", descripcion="Test RFQ exportacion",
        solicitante="Edith", planta=RFQCapex.Planta.MAQ_RA,
    )
    defaults.update(kwargs)
    return RFQCapex.objects.create(**defaults)


def _oc_con_linea(numero="OC-EXP-001", **lkwargs):
    orden = OrdenCompra.objects.create(
        numero_oc=numero, sistema_origen="ORACLE_QES",
        proveedor="Proveedor Test",
        planta_normalizada=OrdenCompra.PlantaNormalizada.MAQ_RA,
    )
    linea_defaults = dict(
        orden=orden, release="1", numero_linea="1",
        descripcion="Artículo de prueba", cantidad_solicitada=100,
        cantidad_pendiente=50, cantidad_recibida=50,
    )
    linea_defaults.update(lkwargs)
    LineaOC.objects.create(**linea_defaults)
    return orden


# ─── Servicio RFQ ─────────────────────────────────────────────────────────────

class ExportacionRFQServiceTest(TestCase):

    def test_genera_bytes_validos(self):
        _rfq()
        xlsx = exportar_rfq_excel(RFQCapex.objects.all())
        self.assertIsInstance(xlsx, bytes)
        self.assertGreater(len(xlsx), 0)

    def test_archivo_es_xlsx_legible(self):
        _rfq(rfq="99002", descripcion="Segundo RFQ")
        xlsx = exportar_rfq_excel(RFQCapex.objects.all())
        wb = openpyxl.load_workbook(BytesIO(xlsx))
        self.assertIn("RFQ-CAPEX", wb.sheetnames)

    def test_contiene_cabeceras(self):
        _rfq()
        xlsx = exportar_rfq_excel(RFQCapex.objects.all())
        wb = openpyxl.load_workbook(BytesIO(xlsx))
        ws = wb["RFQ-CAPEX"]
        headers = [ws.cell(1, c).value for c in range(1, ws.max_column + 1)]
        self.assertIn("RFQ / Pedido", headers)
        self.assertIn("Proveedor Seleccionado", headers)
        self.assertIn("Fecha OC", headers)

    def test_datos_en_filas(self):
        _rfq(rfq="77001", solicitante="Edith Test", numero_oc="OC-77")
        xlsx = exportar_rfq_excel(RFQCapex.objects.all())
        wb = openpyxl.load_workbook(BytesIO(xlsx))
        ws = wb["RFQ-CAPEX"]
        # Fila 1 = cabeceras, fila 2 = primer registro
        self.assertEqual(ws.max_row, 2)
        rfq_col = [ws.cell(1, c).value for c in range(1, ws.max_column + 1)].index("RFQ / Pedido") + 1
        self.assertEqual(ws.cell(2, rfq_col).value, "77001")

    def test_queryset_vacio_genera_solo_cabecera(self):
        xlsx = exportar_rfq_excel(RFQCapex.objects.none())
        wb = openpyxl.load_workbook(BytesIO(xlsx))
        ws = wb["RFQ-CAPEX"]
        self.assertEqual(ws.max_row, 1)

    def test_respeta_filtro_del_queryset(self):
        _rfq(rfq="F001", estado=RFQCapex.Estado.COTIZACION)
        _rfq(rfq="F002", estado=RFQCapex.Estado.CONCLUIDA)
        qs = RFQCapex.objects.filter(estado=RFQCapex.Estado.COTIZACION)
        xlsx = exportar_rfq_excel(qs)
        wb = openpyxl.load_workbook(BytesIO(xlsx))
        ws = wb["RFQ-CAPEX"]
        self.assertEqual(ws.max_row, 2)  # cabecera + 1 fila


# ─── Servicio OC ──────────────────────────────────────────────────────────────

class ExportacionOCServiceTest(TestCase):

    def test_genera_bytes_validos(self):
        _oc_con_linea()
        xlsx = exportar_oc_excel(OrdenCompra.objects.all())
        self.assertIsInstance(xlsx, bytes)
        self.assertGreater(len(xlsx), 0)

    def test_tiene_dos_hojas(self):
        _oc_con_linea()
        xlsx = exportar_oc_excel(OrdenCompra.objects.all())
        wb = openpyxl.load_workbook(BytesIO(xlsx))
        self.assertIn("Seguimiento-OC", wb.sheetnames)
        self.assertIn("Resumen por OC", wb.sheetnames)

    def test_cabeceras_hoja_lineas(self):
        _oc_con_linea()
        xlsx = exportar_oc_excel(OrdenCompra.objects.all())
        wb = openpyxl.load_workbook(BytesIO(xlsx))
        ws = wb["Seguimiento-OC"]
        headers = [ws.cell(1, c).value for c in range(1, ws.max_column + 1)]
        self.assertIn("OC #", headers)
        self.assertIn("Cant. Pendiente", headers)
        self.assertIn("Importe Pendiente", headers)
        self.assertIn("Fecha Need By", headers)

    def test_una_fila_por_linea(self):
        orden = OrdenCompra.objects.create(
            numero_oc="OC-M01", sistema_origen="ORACLE_QES",
            proveedor="Multi", planta_normalizada=OrdenCompra.PlantaNormalizada.MAQ_RA,
        )
        for i in range(3):
            LineaOC.objects.create(
                orden=orden, release="1", numero_linea=str(i),
                descripcion=f"Línea {i}", cantidad_solicitada=10,
                cantidad_pendiente=5, cantidad_recibida=5,
            )
        xlsx = exportar_oc_excel(OrdenCompra.objects.all())
        wb = openpyxl.load_workbook(BytesIO(xlsx))
        ws = wb["Seguimiento-OC"]
        self.assertEqual(ws.max_row, 4)  # cabecera + 3 líneas

    def test_importe_pendiente_calculado(self):
        _oc_con_linea("OC-IMP", cantidad_pendiente=10, precio_unitario=25)
        xlsx = exportar_oc_excel(OrdenCompra.objects.all())
        wb = openpyxl.load_workbook(BytesIO(xlsx))
        ws = wb["Seguimiento-OC"]
        headers = [ws.cell(1, c).value for c in range(1, ws.max_column + 1)]
        imp_col = headers.index("Importe Pendiente") + 1
        self.assertEqual(ws.cell(2, imp_col).value, 250.0)

    def test_queryset_vacio_genera_solo_cabecera(self):
        xlsx = exportar_oc_excel(OrdenCompra.objects.none())
        wb = openpyxl.load_workbook(BytesIO(xlsx))
        ws = wb["Seguimiento-OC"]
        self.assertEqual(ws.max_row, 1)


# ─── Vistas HTTP ──────────────────────────────────────────────────────────────

class ExportacionHTTPTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user("exp_user", password="pass")
        self.client.force_login(self.user)

    def _set_route(self, route):
        session = self.client.session
        session["supplyhub_route"] = route
        session.save()

    def test_exportar_rfq_devuelve_xlsx(self):
        self._set_route("/hub/rfq-capex/")
        _rfq()
        resp = self.client.get("/hub/rfq-capex/exportar/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(
            resp["Content-Type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        self.assertIn("RFQ_CAPEX_", resp["Content-Disposition"])
        self.assertIn(".xlsx", resp["Content-Disposition"])

    def test_exportar_rfq_sin_datos_devuelve_200(self):
        self._set_route("/hub/rfq-capex/")
        resp = self.client.get("/hub/rfq-capex/exportar/")
        self.assertEqual(resp.status_code, 200)

    def test_exportar_rfq_respeta_filtro_estado(self):
        self._set_route("/hub/rfq-capex/")
        _rfq(rfq="E001", estado=RFQCapex.Estado.COTIZACION)
        _rfq(rfq="E002", estado=RFQCapex.Estado.CONCLUIDA)
        resp = self.client.get("/hub/rfq-capex/exportar/?estado=COTIZACION")
        self.assertEqual(resp.status_code, 200)
        wb = openpyxl.load_workbook(BytesIO(b"".join(resp.streaming_content if hasattr(resp, "streaming_content") else [resp.content])))
        ws = wb["RFQ-CAPEX"]
        self.assertEqual(ws.max_row, 2)  # cabecera + 1

    def test_exportar_oc_devuelve_xlsx(self):
        self._set_route("/hub/seguimiento-oc/")
        _oc_con_linea()
        resp = self.client.get("/hub/seguimiento-oc/exportar/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(
            resp["Content-Type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        self.assertIn("Seguimiento_OC_", resp["Content-Disposition"])

    def test_exportar_oc_excluye_tenango(self):
        self._set_route("/hub/seguimiento-oc/")
        # OC en MAQ_RA
        orden_ra = OrdenCompra.objects.create(
            numero_oc="OC-RA", sistema_origen="ORACLE_QES",
            proveedor="RA Corp", planta_normalizada=OrdenCompra.PlantaNormalizada.MAQ_RA,
        )
        LineaOC.objects.create(
            orden=orden_ra, release="1", numero_linea="1",
            descripcion="Línea RA", cantidad_solicitada=100,
            cantidad_pendiente=50, cantidad_recibida=50,
        )
        # OC en Tenango (debe excluirse)
        orden_ten = OrdenCompra.objects.create(
            numero_oc="OC-TEN", sistema_origen="ORACLE_QES",
            proveedor="Tenango", planta_normalizada=OrdenCompra.PlantaNormalizada.MACIMEX_TENANGO,
        )
        LineaOC.objects.create(
            orden=orden_ten, release="1", numero_linea="1",
            descripcion="Línea Tenango", cantidad_solicitada=100,
            cantidad_pendiente=100, cantidad_recibida=0,
        )
        resp = self.client.get("/hub/seguimiento-oc/exportar/")
        wb = openpyxl.load_workbook(BytesIO(resp.content))
        ws = wb["Seguimiento-OC"]
        # Solo la línea de MAQ_RA debe aparecer (cabecera + 1)
        self.assertEqual(ws.max_row, 2)

    def test_exportar_sin_login_redirige(self):
        client_anon = Client()
        resp = client_anon.get("/hub/rfq-capex/exportar/")
        self.assertIn(resp.status_code, [302, 403])
