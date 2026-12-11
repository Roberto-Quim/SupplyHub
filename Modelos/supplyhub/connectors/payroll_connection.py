"""Conector de autenticación por nómina.

Los nombres de SP se dejan configurables porque son infraestructura corporativa.
Soporta tanto SPs con parámetros OUTPUT (GetLoginTrabajadorTPTsp y
GetTrabajadorDatosSSOsp) como SPs con SELECT.
"""
from __future__ import annotations

import logging

from supplyhub.security.env import get_env_bool, get_env_int, get_env_value, validate_sp_name

logger = logging.getLogger("supplyhub")


def _connection(database_override: str = ""):
    import pyodbc

    server = get_env_value("PAYROLL_DB_SERVER", "")
    port = get_env_int("PAYROLL_DB_PORT", 0)
    database = (database_override or get_env_value("PAYROLL_DB_NAME", "")).strip()
    user = get_env_value("PAYROLL_DB_USER", "")
    password = get_env_value("PAYROLL_DB_PASSWORD", "", strip=False)
    driver = get_env_value("PAYROLL_DB_DRIVER", "ODBC Driver 18 for SQL Server")
    encrypt = "yes" if get_env_bool("PAYROLL_DB_ENCRYPT", "True") else "no"
    trust = "yes" if get_env_bool("PAYROLL_DB_TRUST_SERVER_CERTIFICATE", "False") else "no"

    if not server or not database or not user or not password:
        raise RuntimeError("Configuración PAYROLL_DB_* incompleta.")

    host = f"{server},{port}" if port else server
    conn_string = (
        f"DRIVER={{{driver}}};SERVER={host};DATABASE={database};"
        f"UID={user};PWD={password};Encrypt={encrypt};TrustServerCertificate={trust};"
    )
    return pyodbc.connect(conn_string, autocommit=False)


def validate_payroll_login(employee_number: str, password: str) -> str | None:
    sp = (
        get_env_value("PAYROLL_SP_VALIDATE", "")
        or get_env_value("PAYROLL_SP_LOGIN", "")
    ).strip()
    if not sp:
        logger.error("PAYROLL_AUTH_ENABLED sin PAYROLL_SP_VALIDATE configurado.")
        return None

    conn = None
    try:
        sp = validate_sp_name(sp)
        conn = _connection()
        cur = conn.cursor()
        # Contraseña enviada como parámetro; nunca se concatena ni se registra.
        try:
            sql_login = f"""
                SET NOCOUNT ON;
                DECLARE @Resultado nvarchar(100);
                EXEC {sp} ?, ?, @Resultado = @Resultado OUTPUT;
                SELECT @Resultado;
            """
            cur.execute(sql_login, (employee_number, password))
        except Exception:
            cur.execute(f"EXEC {sp} ?, ?", (employee_number, password))

        row = cur.fetchone()
        if not row or row[0] is None:
            return None

        val = str(row[0]).strip()
        if not val or val.upper() in {"0", "FALSE", "NO", "ERROR", "INVALIDO", "DENIED"}:
            return None
        if val.upper() in {"1", "TRUE", "OK", "VALIDO", "SUCCESS"}:
            return str(employee_number).strip()
        return val
    except Exception:
        logger.exception("Error validando login por nómina; credenciales omitidas.")
        return None
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def get_payroll_worker_data(employee_number: str) -> dict:
    sp = get_env_value("PAYROLL_SP_WORKER_DATA", "").strip()
    if not sp:
        return {}

    worker_db = get_env_value("PAYROLL_WORKER_DB_NAME", "").strip()
    conn = None
    try:
        sp = validate_sp_name(sp)
        conn = _connection(database_override=worker_db)
        cur = conn.cursor()
        try:
            sql_sso = f"""
                SET NOCOUNT ON;
                DECLARE @Nombre nvarchar(250),
                        @Correo nvarchar(150),
                        @Planta varchar(100),
                        @Area varchar(100),
                        @Departamento varchar(150),
                        @Puesto varchar(150),
                        @Clase varchar(100),
                        @FechaIngreso varchar(50);
                EXEC {sp}
                    @NoNomina = ?,
                    @Nombre = @Nombre OUTPUT,
                    @Correo = @Correo OUTPUT,
                    @Planta = @Planta OUTPUT,
                    @Area = @Area OUTPUT,
                    @Departamento = @Departamento OUTPUT,
                    @Puesto = @Puesto OUTPUT,
                    @Clase = @Clase OUTPUT,
                    @FechaIngreso = @FechaIngreso OUTPUT;
                SELECT @Nombre AS NOMBRE,
                       @Correo AS CORREO,
                       @Planta AS PLANTA,
                       @Area AS AREA,
                       @Departamento AS DEPARTAMENTO,
                       @Puesto AS PUESTO,
                       @Clase AS CLASE,
                       @FechaIngreso AS FECHAINGRESO;
            """
            cur.execute(sql_sso, (int(str(employee_number).strip()),))
        except Exception:
            cur.execute(f"EXEC {sp} ?", (employee_number,))

        row = cur.fetchone()
        if row is None:
            return {}
        columns = [str(col[0]) for col in cur.description or []]
        data = dict(zip(columns, row))
        if not any(v is not None for v in data.values()):
            return {}
        return data
    except Exception:
        logger.exception("Error consultando datos de trabajador por nómina.")
        return {}
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass