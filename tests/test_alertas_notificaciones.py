"""
Tests para FASE E: Notificaciones y Alertas.
Verifica la clasificación de urgencia, el impacto del REMINDER_ADVANCE_DAYS
en generate_reminders, y las vistas de alertas.
"""
from datetime import date, timedelta
from unittest.mock import patch

from django.test import Client, TestCase
from django.contrib.auth.models import User
from django.utils import timezone

from supplyhub.models import LineaOC, OrdenCompra, RecordatorioOC
from supplyhub.services.alertas_service import (
    URGENCIA_ALTA,
    URGENCIA_BAJA,
    URGENCIA_CRITICA,
    URGENCIA_INFO,
    URGENCIA_MEDIA,
    alertas_lineas_oc,
    clasificar_urgencia,
    resumen_alertas,
)
from supplyhub.services.operacion_service import generate_reminders


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _orden(numero="OC-A01", planta=OrdenCompra.PlantaNormalizada.MAQ_RA):
    return OrdenCompra.objects.create(
        numero_oc=numero, sistema_origen="ORACLE_QES",
        proveedor="Test Proveedor", planta_normalizada=planta,
    )


def _linea(orden, numero="1", dias_fecha=None, fecha_tipo="original", **kwargs):
    """
    dias_fecha: int (positivo = futuro, negativo = pasado, None = sin fecha)
    fecha_tipo: "original", "comprometida", "revisada"
    """
    hoy = date.today()
    defaults = dict(
        orden=orden, release="1", numero_linea=numero,
        descripcion="Artículo test", cantidad_solicitada=100,
        cantidad_pendiente=50, cantidad_recibida=50,
    )
    if dias_fecha is not None:
        valor_fecha = hoy + timedelta(days=dias_fecha)
        defaults[f"fecha_{fecha_tipo}"] = valor_fecha
    defaults.update(kwargs)
    return LineaOC.objects.create(**defaults)


# ─── clasificar_urgencia ──────────────────────────────────────────────────────

class ClasificarUrgenciaTest(TestCase):

    def setUp(self):
        self.hoy = date.today()
        self.orden = _orden()

    def test_sin_fecha_es_info(self):
        linea = _linea(self.orden, dias_fecha=None)
        urgencia, dias = clasificar_urgencia(linea, self.hoy)
        self.assertEqual(urgencia, URGENCIA_INFO)
        self.assertIsNone(dias)

    def test_vencida_mas_15_dias_es_critica(self):
        linea = _linea(self.orden, dias_fecha=-20)
        urgencia, dias = clasificar_urgencia(linea, self.hoy)
        self.assertEqual(urgencia, URGENCIA_CRITICA)
        self.assertEqual(dias, -20)

    def test_vencida_1_a_15_dias_es_alta(self):
        linea = _linea(self.orden, dias_fecha=-5)
        urgencia, dias = clasificar_urgencia(linea, self.hoy)
        self.assertEqual(urgencia, URGENCIA_ALTA)
        self.assertEqual(dias, -5)

    def test_vence_hoy_es_media(self):
        linea = _linea(self.orden, dias_fecha=0)
        urgencia, dias = clasificar_urgencia(linea, self.hoy)
        self.assertEqual(urgencia, URGENCIA_MEDIA)
        self.assertEqual(dias, 0)

    def test_vence_en_3_dias_es_media(self):
        linea = _linea(self.orden, dias_fecha=3)
        urgencia, dias = clasificar_urgencia(linea, self.hoy)
        self.assertEqual(urgencia, URGENCIA_MEDIA)

    def test_vence_en_4_a_7_dias_es_baja(self):
        linea = _linea(self.orden, dias_fecha=5)
        urgencia, dias = clasificar_urgencia(linea, self.hoy)
        self.assertEqual(urgencia, URGENCIA_BAJA)

    def test_vence_mas_de_7_dias_es_info(self):
        linea = _linea(self.orden, dias_fecha=10)
        urgencia, dias = clasificar_urgencia(linea, self.hoy)
        self.assertEqual(urgencia, URGENCIA_INFO)

    def test_fecha_revisada_tiene_prioridad_sobre_original(self):
        linea = _linea(self.orden, dias_fecha=-20, fecha_tipo="original")
        # Revisada en 5 días → no es crítica
        linea.fecha_revisada = self.hoy + timedelta(days=5)
        linea.save(update_fields=["fecha_revisada"])
        urgencia, dias = clasificar_urgencia(linea, self.hoy)
        self.assertEqual(urgencia, URGENCIA_BAJA)
        self.assertEqual(dias, 5)


# ─── alertas_lineas_oc ────────────────────────────────────────────────────────

class AlertasLineasOCTest(TestCase):

    def setUp(self):
        self.orden = _orden()

    def test_vacia_sin_lineas(self):
        resultado = alertas_lineas_oc()
        self.assertEqual(resultado, [])

    def test_excluye_macimex_tenango(self):
        orden_ten = _orden("OC-TEN", planta=OrdenCompra.PlantaNormalizada.MACIMEX_TENANGO)
        _linea(orden_ten, dias_fecha=-30)
        resultado = alertas_lineas_oc()
        self.assertEqual(resultado, [])

    def test_excluye_lineas_entregadas(self):
        linea = _linea(self.orden, dias_fecha=-5)
        linea.estado_entrega = LineaOC.EstadoEntrega.ENTREGADA
        linea.save(update_fields=["estado_entrega"])
        resultado = alertas_lineas_oc()
        self.assertEqual(resultado, [])

    def test_excluye_sin_cantidad_pendiente(self):
        _linea(self.orden, dias_fecha=-5, cantidad_pendiente=0, cantidad_recibida=100)
        resultado = alertas_lineas_oc()
        self.assertEqual(resultado, [])

    def test_orden_por_urgencia_critica_primero(self):
        _linea(self.orden, numero="1", dias_fecha=5)         # baja
        _linea(self.orden, numero="2", dias_fecha=-20)       # crítica
        _linea(self.orden, numero="3", dias_fecha=-3)        # alta
        resultado = alertas_lineas_oc()
        urgencias = [r["urgencia"] for r in resultado]
        self.assertEqual(urgencias[0], URGENCIA_CRITICA)
        self.assertEqual(urgencias[-1], URGENCIA_BAJA)

    def test_etiqueta_vencida_pluraliza(self):
        _linea(self.orden, dias_fecha=-3)
        resultado = alertas_lineas_oc()
        self.assertIn("3 días", resultado[0]["etiqueta"])

    def test_etiqueta_vence_hoy(self):
        _linea(self.orden, dias_fecha=0)
        resultado = alertas_lineas_oc()
        self.assertEqual(resultado[0]["etiqueta"], "Vence hoy")

    def test_correo_ok_detecta_valido(self):
        linea = _linea(self.orden, dias_fecha=-1)
        linea.correo_proveedor = "proveedor@empresa.com"
        linea.save(update_fields=["correo_proveedor"])
        resultado = alertas_lineas_oc()
        self.assertTrue(resultado[0]["correo_ok"])

    def test_correo_ok_false_sin_correo(self):
        _linea(self.orden, dias_fecha=-1, correo_proveedor="")
        resultado = alertas_lineas_oc()
        self.assertFalse(resultado[0]["correo_ok"])

    def test_limite_respetado(self):
        for i in range(10):
            _linea(self.orden, numero=str(i), dias_fecha=-5)
        resultado = alertas_lineas_oc(limite=3)
        self.assertEqual(len(resultado), 3)


# ─── resumen_alertas ──────────────────────────────────────────────────────────

class ResumenAlertasTest(TestCase):

    def test_estructura_resumen(self):
        resumen = resumen_alertas()
        for key in ["critica", "alta", "media", "baja", "total_urgentes"]:
            self.assertIn(key, resumen)

    def test_total_urgentes_suma_critica_alta_media(self):
        orden = _orden()
        _linea(orden, numero="1", dias_fecha=-20)   # crítica
        _linea(orden, numero="2", dias_fecha=-3)    # alta
        _linea(orden, numero="3", dias_fecha=2)     # media
        _linea(orden, numero="4", dias_fecha=6)     # baja (no cuenta en urgentes)
        resumen = resumen_alertas()
        self.assertEqual(resumen["total_urgentes"], 3)
        self.assertEqual(resumen["critica"], 1)
        self.assertEqual(resumen["alta"], 1)
        self.assertEqual(resumen["media"], 1)
        self.assertEqual(resumen["baja"], 1)


# ─── generate_reminders con advance_days ──────────────────────────────────────

class GenerateRemindersAdvanceTest(TestCase):

    def setUp(self):
        self.orden = _orden()

    def test_advance_days_genera_recordatorio_antes_de_vencer(self):
        """Con advance_days=3, una línea que vence en 2 días genera recordatorio."""
        linea = _linea(self.orden, dias_fecha=2, fecha_tipo="comprometida",
                       cantidad_pendiente=50)
        now = timezone.now()
        with self.settings(REMINDER_ADVANCE_DAYS=3):
            count = generate_reminders(now=now)
        self.assertEqual(count, 1)
        self.assertEqual(RecordatorioOC.objects.filter(linea=linea).count(), 1)

    def test_advance_days_0_no_genera_anticipado(self):
        """Con advance_days=0, una línea que vence en 2 días NO genera recordatorio."""
        linea = _linea(self.orden, dias_fecha=2, fecha_tipo="comprometida",
                       cantidad_pendiente=50)
        now = timezone.now()
        # Sin ultima_interaccion y proximo_recordatorio → due = now → se genera
        # Pero la clave es que NO se genera por advance_days
        # Para aislar, ponemos proximo_recordatorio en el futuro (ventana no vencida)
        linea.proximo_recordatorio = now + timedelta(hours=48)
        linea.save(update_fields=["proximo_recordatorio"])
        with self.settings(REMINDER_ADVANCE_DAYS=0):
            count = generate_reminders(now=now)
        self.assertEqual(count, 0)

    def test_idempotencia_con_advance_days(self):
        """Correr generate_reminders dos veces el mismo día produce solo 1 recordatorio."""
        _linea(self.orden, dias_fecha=1, fecha_tipo="comprometida",
               cantidad_pendiente=50)
        now = timezone.now()
        with self.settings(REMINDER_ADVANCE_DAYS=3):
            c1 = generate_reminders(now=now)
            c2 = generate_reminders(now=now)
        self.assertEqual(c1, 1)
        self.assertEqual(c2, 0)
        self.assertEqual(RecordatorioOC.objects.count(), 1)

    def test_macimex_tenango_excluido(self):
        orden_ten = _orden("OC-TEN-R", planta=OrdenCompra.PlantaNormalizada.MACIMEX_TENANGO)
        _linea(orden_ten, dias_fecha=1, fecha_tipo="comprometida", cantidad_pendiente=50)
        with self.settings(REMINDER_ADVANCE_DAYS=3):
            count = generate_reminders(now=timezone.now())
        self.assertEqual(count, 0)


# ─── Vista HTTP de alertas ────────────────────────────────────────────────────

class AlertasHTTPTest(TestCase):

    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user("alerta_user", password="pass")
        self.client.force_login(self.user)
        session = self.client.session
        session["supplyhub_route"] = "/hub/seguimiento-oc/"
        session.save()

    def test_vista_alertas_devuelve_200(self):
        resp = self.client.get("/hub/seguimiento-oc/alertas/")
        self.assertEqual(resp.status_code, 200)

    def test_contexto_contiene_alertas_y_resumen(self):
        resp = self.client.get("/hub/seguimiento-oc/alertas/")
        self.assertIn("alertas", resp.context)
        self.assertIn("resumen", resp.context)

    def test_sin_login_redirige(self):
        anon = Client()
        resp = anon.get("/hub/seguimiento-oc/alertas/")
        self.assertIn(resp.status_code, [302, 403])
