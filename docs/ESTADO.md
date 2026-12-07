# Estado de la entrega — 7 de diciembre de 2026

Rama de entrega: `feat/consolidacion-integral` (Fases A–F), lista para fusión hacia `main`.

## Implementado

- Cinco submódulos completos: Usuarios, Perfiles, Módulos, Supplier Sites y ErrorLog; búsquedas, formularios, estados, paginación y guards. ErrorLog es solo lectura y exclusivo TI.
- Servicios centrales derivados de la implementación real local de DataAnalytics, preservando asignaciones por método, jerarquía y transacciones. Catálogos Dev aislados de producción.
- Menú central por nombres/rutas/orden y permisos; siembra idempotente de rutas.
- NoNomina resuelta desde la asignación, no desde IdUsuario. Revocación de sesiones corporativas al cambiar la asignación.
- Correcciones heredadas de Feat 5–8, proveedor seleccionado CAPEX y auditoría de estado en importación; creador original preservado.
- OC con filtros por comprador/proveedor/plantas, asociación de Supplier Site e importación MIN–MAX por planta/artículo.
- Edición de seguimiento mediante una corrección que conserva el original; anulación lógica con motivo/actor/fecha; conservación de fuente y fecha_interaccion; recálculo desde entradas activas.
- Cola diaria de recordatorios, aprobación humana, SMTP opt-in y ejecutor programable; consulta Gmail periódica opt-in.
- Migración 0009 aditiva, prueba de compatibilidad con el esquema divergente de auditoría y workflow de CI.

- **FASE F (Hardening final):**
  - `Otros/config/settings.py`: `DEBUG` por defecto en `"False"`, `DJANGO_SECRET_KEY` obligatorio cuando `DEBUG=False` (`ImproperlyConfigured` si falta), `AD_LDAP_TLS_VALIDATE` por defecto en `"required"`, y headers SSL/HSTS (`SECURE_SSL_REDIRECT`, `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, `SECURE_HSTS_SECONDS=31536000`, `SECURE_HSTS_INCLUDE_SUBDOMAINS`, `SECURE_HSTS_PRELOAD`) activos por defecto cuando `DEBUG=False`.
  - Validación regex (`validate_sp_name` en `Modelos/supplyhub/security/env.py`) aplicada antes de cada `EXEC` de Stored Procedures en `payroll_connection.py`, `dataanalytics_access_service.py` y `dataanalytics_permissions_service.py`, con comportamiento fail-closed y pruebas en `tests/test_security_hardening.py`.

## Validación

Suite final completa: **191/191 pruebas aprobadas** en SQLite (187 existentes + 4 de hardening SP), `manage.py check --deploy` sin incidencias (`0 silenced`) con variables de producción y `makemigrations --check --dry-run` sin cambios pendientes.

Los tests usan SQLite y ejemplos sintéticos; Google/SMTP/DataAnalytics se simulan. Se verifican permisos, CSRF, aislamiento por dueño, importaciones, transacciones con rollback, historial, recordatorios e integridad de migración. La referencia corporativa y sources no se modificaron.

## Límites reales

- No se ejecutaron SP ni modificaciones en DataAnalytics corporativo. Se necesita validar conexión, esquema y privilegios reales.
- No se conectaron buzones Google ni se enviaron correos reales. La consulta Gmail sigue limitada a 30 días/250 mensajes y no usa historyId.
- Forms automático, integración directa Oracle y adjuntos no están implementados; quedan los adaptadores de texto/Excel y Gmail de proveedores documentados.
- La tarea del sistema, HTTPS, plataforma de hosting y despliegue no se instalaron. El ejecutor está listo para programarse tras validar el ambiente.
- Navegador: se intentó acceder al servidor temporal en localhost, pero el navegador automatizable no pudo alcanzarlo y no había Chrome conectado. Se verifican respuestas HTML de las pantallas mediante Django; no se afirma validación visual.
- Concurrencia real y un SMTP con respuesta incierta requieren pruebas operativas; no se promete entrega exactamente una vez ante interrupciones de red.

Ver PLAN.md, ARQUITECTURA.md, DESPLIEGUE.md y RAMAS_REVISADAS.md.
