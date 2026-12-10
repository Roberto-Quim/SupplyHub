from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from supplyhub.services.dataanalytics_access_service import (
    METODO_NOMINA,
    TIPO_NOMINA,
    authorize_and_log,
    validate_user,
)


class DataAnalyticsAccessTests(SimpleTestCase):
    @override_settings(DATAANALYTICS_ENABLED=False)
    def test_dataanalytics_desactivado_es_passthrough_para_desarrollo(self):
        allowed, id_usuario, id_perfil = authorize_and_log(
            1,
            no_nomina="demo",
            metodo_acceso=3,
        )
        self.assertTrue(allowed)
        self.assertEqual(id_usuario, 0)
        self.assertEqual(id_perfil, 0)

    @override_settings(DATAANALYTICS_ENABLED=True)
    @patch("supplyhub.services.dataanalytics_access_service.log_access", return_value=True)
    @patch("supplyhub.services.dataanalytics_access_service.validate_user", return_value=(15, 2))
    def test_authorize_and_log_registra_acceso_exitoso(self, mock_validate, mock_log):
        allowed, id_usuario, id_perfil = authorize_and_log(
            TIPO_NOMINA,
            no_nomina="738210",
            metodo_acceso=METODO_NOMINA,
        )
        self.assertTrue(allowed)
        self.assertEqual((id_usuario, id_perfil), (15, 2))
        mock_validate.assert_called_once_with(
            TIPO_NOMINA,
            no_nomina="738210",
            correo=None,
            metodo_acceso=METODO_NOMINA,
        )
        mock_log.assert_called_once_with(
            id_usuario=15,
            no_nomina="738210",
            correo=None,
            acceso=True,
        )

    @override_settings(DATAANALYTICS_ENABLED=True)
    @patch("supplyhub.services.dataanalytics_access_service.log_access", return_value=True)
    @patch("supplyhub.services.dataanalytics_access_service.validate_user", return_value=(0, 0))
    def test_authorize_and_log_registra_acceso_denegado_con_id_cero(self, _mock_validate, mock_log):
        allowed, id_usuario, id_perfil = authorize_and_log(
            TIPO_NOMINA,
            no_nomina="999999",
            metodo_acceso=METODO_NOMINA,
        )
        self.assertFalse(allowed)
        self.assertEqual((id_usuario, id_perfil), (0, 0))
        mock_log.assert_called_once_with(
            id_usuario=0,
            no_nomina="999999",
            correo=None,
            acceso=False,
        )

    @override_settings(DATAANALYTICS_ENABLED=True)
    @patch("supplyhub.services.dataanalytics_access_service.log_access", return_value=True)
    def test_metodo_acceso_invalido_falla_cerrado(self, mock_log):
        self.assertEqual(validate_user(TIPO_NOMINA, no_nomina="738210", metodo_acceso=99), (0, 0))
        allowed, id_usuario, id_perfil = authorize_and_log(
            TIPO_NOMINA,
            no_nomina="738210",
            metodo_acceso=99,
        )
        self.assertFalse(allowed)
        self.assertEqual((id_usuario, id_perfil), (0, 0))
        mock_log.assert_called_once_with(
            id_usuario=0,
            no_nomina="738210",
            correo=None,
            acceso=False,
        )
