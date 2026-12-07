from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase, override_settings

from supplyhub.connectors.payroll_connection import (
    get_payroll_worker_data,
    validate_payroll_login,
)
from supplyhub.security.env import validate_sp_name
from supplyhub.services.dataanalytics_access_service import log_access, validate_user
from supplyhub.services.dataanalytics_permissions_service import get_allowed_routes


class StoredProcedureValidationTests(SimpleTestCase):
    def test_validate_sp_name_acepta_identificadores_validos(self):
        self.assertEqual(
            validate_sp_name("  dbo.GetValidaUsuarioDAsp  "),
            "dbo.GetValidaUsuarioDAsp",
        )
        self.assertEqual(validate_sp_name("GetValidaUsuarioDAsp"), "GetValidaUsuarioDAsp")
        self.assertEqual(validate_sp_name("DataAnalytics.dbo.sp_1"), "DataAnalytics.dbo.sp_1")

    def test_validate_sp_name_rechaza_inyeccion_o_formato_invalido(self):
        invalidos = [
            "",
            "   ",
            "dbo.sp; DROP TABLE Usuarios",
            "dbo.sp -- comentario",
            "dbo.sp()",
            "1dbo.sp",
            "dbo..sp",
            "a.b.c.d",
        ]
        for sp in invalidos:
            with self.subTest(sp=sp), self.assertRaises(ValueError):
                validate_sp_name(sp)

    @override_settings(
        DATAANALYTICS_ENABLED=True,
        DATAANALYTICS_SP_VALIDATE="dbo.sp; DROP TABLE X",
        DATAANALYTICS_SP_ADD_ACCESS="dbo.sp --",
        DATAANALYTICS_SP_ALLOWED_ROUTES="dbo.sp()",
    )
    def test_servicios_dataanalytics_fallan_cerrado_con_sp_invalido(self):
        mock_conn = MagicMock()
        with patch(
            "supplyhub.connectors.dataanalytics_connection.get_dataanalytics_conn",
            return_value=mock_conn,
        ):
            self.assertEqual(validate_user(1, no_nomina="1234"), (0, 0))
            self.assertFalse(log_access(id_usuario=1, no_nomina="1234", acceso=True))
            self.assertEqual(get_allowed_routes(1), set())
        mock_conn.cursor.return_value.execute.assert_not_called()

    def test_conectores_nomina_fallan_cerrado_con_sp_invalido(self):
        with patch.dict(
            "os.environ",
            {
                "PAYROLL_SP_VALIDATE": "dbo.sp; SELECT 1",
                "PAYROLL_SP_WORKER_DATA": "dbo.sp --",
            },
        ), patch("supplyhub.connectors.payroll_connection._connection") as mock_conn:
            self.assertIsNone(validate_payroll_login("1234", "secret"))
            self.assertEqual(get_payroll_worker_data("1234"), {})
        mock_conn.assert_not_called()
