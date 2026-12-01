# Consolidación Integral — Rama `feat/consolidacion-integral`

**Fecha:** 30 de noviembre de 2026  
**Base:** `fix/audit-85-demo` (`b35accd`)  
**Funcionalidad integrada desde:** `feat/supplyhub-desarrollo-integral` (`ac0c6ce`)

---

## 1. Qué se consolidó

Se unificaron ambas líneas activas de desarrollo sin modificar `main`, `fix/audit-85-demo` ni `feat/supplyhub-desarrollo-integral`:

### Desde `fix/audit-85-demo` (base)
- Administración central integrada con DataAnalytics (`services/da_admin/`, scripts SQL `015`–`020` y `028`), Usuarios, Perfiles, Módulos, Supplier Sites y ErrorLog.
- Integración Gmail `gmail.readonly`, cola/aprobación/envío SMTP opt-in de recordatorios (`process_supplyhub_jobs`) e importación MIN–MAX (`importar_min_max_view`).
- Correcciones de seguridad y migración aditiva `0009` con anulación lógica de historial (`HistorialSeguimiento`).
- Dependencias en `requirements.txt` (`pandas`, `openpyxl`, `requests`) y CI en `.github/workflows/tests.yml`.

### Desde `feat/supplyhub-desarrollo-integral` (portado y adaptado)
- **Vista previa en 2 pasos para RFQ/CAPEX (FASE A.1):**
  - `Modelos/supplyhub/services/prevision_rfq_service.py` (`previsualizar_rfq_excel`, `validar_registro_rfq`).
  - Flujo de previsualización + re-subida de confirmación en `Controladores/rfq_capex_controller.py` (`rfq_capex_import`).
  - Plantillas `Vistas/rfq_capex/importar.html` e `importar_previa.html`, más acceso directo desde `Vistas/rfq_capex/index.html`.
- **Vista previa en 2 pasos para Órdenes de Compra Oracle QES (FASE A.2):**
  - `Modelos/supplyhub/services/prevision_oc_service.py` (`previsualizar_oracle_open_po`, `validar_linea_oc`).
  - Flujo de previsualización (`importar_oc_view`) + confirmación (`importar_oc_confirmar`) en `Controladores/seguimiento_oc_controller.py` y ruta `supplyhub:importar_oc_confirmar` en `Modelos/supplyhub/urls.py`.
  - Plantillas `Vistas/seguimiento_oc/importar_previa.html` y `Vistas/seguimiento_oc/importar.html` unificada para soportar tanto vista previa QES Open PO como carga directa MIN–MAX.
- **Validaciones extendidas de negocio (FASE B.1) y pruebas:**
  - `tests/test_importacion_rfq_preview.py`
  - `tests/test_importacion_oc_preview.py`
  - `tests/test_validaciones_rfq.py`
  - `tests/test_validaciones_oc.py`
  - `tests/test_step56_integration.py` actualizado para validar end-to-end el flujo HTTP de 2 pasos (vista previa + confirmación e idempotencia con Release).

---

## 2. Validación ejecutada

```powershell
.venv\Scripts\python.exe Otros\manage.py check
.venv\Scripts\python.exe Otros\manage.py makemigrations --check --dry-run
.venv\Scripts\python.exe Otros\manage.py test tests --noinput
```

- `manage.py check`: sin incidencias (`0 silenced`).
- `makemigrations --check --dry-run`: `No changes detected`.
- Suite completa: **126/126 tests OK** (`48.691s`).

---

## 3. Limpieza de archivos corporativos y pendientes

- Se retiraron del control de versiones (`git rm --cached`, conservando copia local en disco) los 11 archivos corporativos de `Compras Directas/` y `Compras Indirectas/` (Excel reales, PDF, capturas y transcripciones de chat), manteniendo `Compras Indirectas/PLAN.md`.
- Se actualizó `.gitignore` para excluir `Compras Directas/`, `Compras Indirectas/*` (excepto `PLAN.md`), `*.xlsx`, `*.xls` y `*.pdf`.
- Nota de seguridad: los commits históricos de ramas previas aún conservan esos archivos; si el repositorio remoto se comparte fuera de TI/Questum, conviene limpiar el historial (`git filter-repo`) antes de publicar.
- Pendientes de ambiente: revisar y confirmar commit en `feat/consolidacion-integral`, y validar credenciales reales de DataAnalytics, Nómina, AD/Google OAuth y SMTP en ambiente autorizado.
