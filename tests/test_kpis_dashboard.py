"""
Tests para FASE C: Dashboard / KPIs operativos.
Verifica que los servicios de KPIs calculen correctamente los indicadores
para ambos módulos y que el hub devuelva los datos consolidados.
"""
from datetime import date, timedelta
from django.test import TestCase, Client
from django.contrib.auth.models import User
from supplyhub.models import OrdenCompra, LineaOC, RFQCapex
from supplyhub.services.kpis_service import kpis_seguimiento_oc, kpis_rfq_capex, kpis_hub


class KPIsOCTest(TestCase):
    """Tests para KPIs del módulo Seguimiento OC"""

    def setUp(self):
        self.hoy = date.today()
        self.orden = OrdenCompra.objects.create(
            numero_oc="OC-001",
            sistema_origen="ORACLE_QES",
            proveedor="ACME Corp",
            planta_normalizada=OrdenCompra.PlantaNormalizada.MAQ_RA,
        )

    def _linea(self, **kwargs):
        defaults = dict(
            orden=self.orden,
            release="1",
            numero_linea="1",
            descripcion="Test",
            cantidad_solicitada=100,
            cantidad_pendiente=100,
            cantidad_recibida=0,
        )
        defaults.update(kwargs)
        return LineaOC.objects.create(**defaults)

    def test_total_oc_y_lineas(self):
        self._linea(numero_linea="1")
        self._linea(numero_linea="2")
        kpis = kpis_seguimiento_oc()
        self.assertEqual(kpis["total_oc"], 1)
        self.assertEqual(kpis["total_lineas"], 2)

    def test_lineas_vencidas(self):
        self._linea(numero_linea="1", fecha_original=self.hoy - timedelta(days=5), cantidad_pendiente=50)
        self._linea(numero_linea="2", fecha_original=self.hoy + timedelta(days=5), cantidad_pendiente=50)
        self._linea(numero_linea="3", fecha_original=self.hoy - timedelta(days=5), cantidad_pendiente=0)  # completada
        kpis = kpis_seguimiento_oc()
        self.assertEqual(kpis["lineas_vencidas"], 1)

    def test_criticas_mas_15_dias(self):
        self._linea(numero_linea="1", fecha_original=self.hoy - timedelta(days=20), cantidad_pendiente=50)
        self._linea(numero_linea="2", fecha_original=self.hoy - timedelta(days=5), cantidad_pendiente=50)
        kpis = kpis_seguimiento_oc()
        self.assertEqual(kpis["criticas"], 1)

    def test_pct_recibido(self):
        self._linea(numero_linea="1", cantidad_solicitada=100, cantidad_recibida=60, cantidad_pendiente=40)
        self._linea(numero_linea="2", cantidad_solicitada=100, cantidad_recibida=40, cantidad_pendiente=60)
        kpis = kpis_seguimiento_oc()
        self.assertEqual(kpis["pct_recibido"], 50.0)

    def test_lineas_completadas_no_cuentan_vencidas(self):
        self._linea(numero_linea="1", fecha_original=self.hoy - timedelta(days=5),
                    cantidad_pendiente=0, cantidad_recibida=100)
        kpis = kpis_seguimiento_oc()
        self.assertEqual(kpis["lineas_vencidas"], 0)

    def test_sin_proveedor_email(self):
        self._linea(numero_linea="1", cantidad_pendiente=50, correo_proveedor="")
        self._linea(numero_linea="2", cantidad_pendiente=50, correo_proveedor="prov@test.com")
        kpis = kpis_seguimiento_oc()
        self.assertEqual(kpis["sin_proveedor_email"], 1)

    def test_tenango_excluido_de_kpis(self):
        orden_tenango = OrdenCompra.objects.create(
            numero_oc="OC-TEN",
            sistema_origen="ORACLE_QES",
            proveedor="Proveedor Tenango",
            planta_normalizada=OrdenCompra.PlantaNormalizada.MACIMEX_TENANGO,
        )
        linea_ten = LineaOC.objects.create(
            orden=orden_tenango, release="1", numero_linea="1",
            descripcion="Línea Tenango", cantidad_solicitada=100,
            cantidad_pendiente=100, cantidad_recibida=0,
            fecha_original=self.hoy - timedelta(days=30),
        )
        kpis = kpis_seguimiento_oc()
        # Solo la OC de setUp (MAQ_RA) cuenta — Tenango excluida
        self.assertEqual(kpis["total_oc"], 1)
        # La línea de Tenango no cuenta como vencida
        self.assertEqual(kpis["lineas_vencidas"], 0)

    def test_kpis_vacio(self):
        """Sin datos propios del test (solo la OC de setUp sin líneas), KPIs básicos correctos"""
        kpis = kpis_seguimiento_oc()
        # La OC de setUp sí existe, pero sin líneas vencidas ni criticas
        self.assertEqual(kpis["lineas_vencidas"], 0)
        self.assertEqual(kpis["criticas"], 0)
        self.assertEqual(kpis["pct_recibido"], 0.0)
        self.assertEqual(kpis["sin_proveedor_email"], 0)


class KPIsRFQTest(TestCase):
    """Tests para KPIs del módulo RFQ/CAPEX"""

    def test_totales_basicos(self):
        RFQCapex.objects.create(rfq="1001", descripcion="RFQ A", solicitante="Edith",
                                planta=RFQCapex.Planta.MAQ_RA, estado=RFQCapex.Estado.COTIZACION,
                                decision_seguimiento=RFQCapex.Decision.PENDIENTE)
        RFQCapex.objects.create(rfq="1002", descripcion="RFQ B", solicitante="Edith",
                                planta=RFQCapex.Planta.MAQ_RA, estado=RFQCapex.Estado.CONCLUIDA,
                                decision_seguimiento=RFQCapex.Decision.COTIZAR,
                                numero_oc="OC-9999")
        kpis = kpis_rfq_capex()
        self.assertEqual(kpis["total"], 2)
        self.assertEqual(kpis["pendientes"], 1)
        self.assertEqual(kpis["cotizacion"], 1)
        self.assertEqual(kpis["concluidas"], 1)
        self.assertEqual(kpis["con_oc"], 1)

    def test_sin_comparativa(self):
        RFQCapex.objects.create(rfq="2001", descripcion="Sin comp", solicitante="Edith",
                                planta=RFQCapex.Planta.MAQ_RA, estado=RFQCapex.Estado.COTIZACION,
                                comparativa="")
        RFQCapex.objects.create(rfq="2002", descripcion="Con comp", solicitante="Edith",
                                planta=RFQCapex.Planta.MAQ_RA, estado=RFQCapex.Estado.COTIZACION,
                                comparativa="https://docs.google.com/spreadsheets/d/xxx")
        kpis = kpis_rfq_capex()
        self.assertEqual(kpis["sin_comparativa"], 1)

    def test_kpis_vacio(self):
        kpis = kpis_rfq_capex()
        self.assertEqual(kpis["total"], 0)
        self.assertEqual(kpis["pendientes"], 0)
        self.assertEqual(kpis["sin_comparativa"], 0)


class KPIsHubTest(TestCase):
    """Tests para KPIs consolidados del Hub"""

    def test_estructura_hub(self):
        kpis = kpis_hub()
        self.assertIn("oc", kpis)
        self.assertIn("rfq", kpis)
        self.assertIn("alertas", kpis)

    def test_alertas_suman_criticas_y_pendientes(self):
        orden = OrdenCompra.objects.create(
            numero_oc="OC-H01", sistema_origen="ORACLE_QES", proveedor="X",
            planta_normalizada=OrdenCompra.PlantaNormalizada.MAQ_RA,
        )
        # 2 líneas críticas
        for i in range(2):
            LineaOC.objects.create(
                orden=orden, release="1", numero_linea=str(i),
                descripcion="Crítica", cantidad_solicitada=10,
                cantidad_pendiente=10, cantidad_recibida=0,
                fecha_original=date.today() - timedelta(days=20),
            )
        # 3 RFQ pendientes
        for j in range(3):
            RFQCapex.objects.create(
                rfq=f"300{j}", descripcion="Pendiente", solicitante="Edith",
                planta=RFQCapex.Planta.MAQ_RA,
                decision_seguimiento=RFQCapex.Decision.PENDIENTE,
            )
        kpis = kpis_hub()
        self.assertEqual(kpis["alertas"], 2 + 3)


class DashboardHTTPTest(TestCase):
    """Tests de integración HTTP para las vistas con KPIs"""

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user("test_kpi", password="pass")
        self.client.force_login(self.user)

    def test_hub_index_incluye_kpis(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("kpis", resp.context)

    def test_seguimiento_oc_incluye_kpis(self):
        session = self.client.session
        session["supplyhub_route"] = "/hub/seguimiento-oc/"
        session.save()
        resp = self.client.get("/hub/seguimiento-oc/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("kpis", resp.context)

    def test_rfq_incluye_stats(self):
        session = self.client.session
        session["supplyhub_route"] = "/hub/rfq-capex/"
        session.save()
        resp = self.client.get("/hub/rfq-capex/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("stats", resp.context)
        self.assertIn("con_oc", resp.context["stats"])
        self.assertIn("sin_comparativa", resp.context["stats"])
