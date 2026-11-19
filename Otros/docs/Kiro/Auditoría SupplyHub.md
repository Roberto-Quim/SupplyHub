# Auditoría SupplyHub — Informe de Estado
**Fecha:** 10 de noviembre de 2026  
**Rama actual:** `docs/md050-diseno-funcional`  
**Commits revisados:** a9d7c5e (HEAD), 110eae9, b4832bf, 878ef3f (main), 7bb05af

---

## 1. Arquitectura Real Mapeada

```
Request HTTP
    └── Otros/config/urls.py          (rutas raíz: login, logout, include supplyhub)
         └── Modelos/supplyhub/urls.py (app_name="supplyhub")
              ├── Controladores/auth_controller.py
              ├── Controladores/hub_controller.py
              ├── Controladores/rfq_capex_controller.py     ← importa services
              ├── Controladores/seguimiento_oc_controller.py ← importa services
              └── Controladores/administracion_controller.py

Servicios (Modelos/supplyhub/services/)
    ├── rfq_capex_service.py        (create/update/change_status/change_decision)
    ├── importacion_rfq_service.py  (pandas/Excel → RFQCapex)
    ├── importacion_oc_service.py   (pandas/Excel → OrdenCompra/LineaOC)
    ├── seguimiento_oc_service.py   (evaluar_estado_linea, normalizar_planta, registrar_interaccion)
    ├── parser_rfq_service.py       (regex desde correos Form Approvals)
    ├── permission_guard.py         (decorator @supplyhub_route_required)
    └── dataanalytics_permissions_service.py

Modelos ORM
    ├── RFQCapex              (rfq_capex.py)
    ├── HistorialEstadoRFQ    (rfq_capex.py)
    ├── HistorialDecisionRFQ  (rfq_capex.py)
    ├── OrdenCompra           (models.py)
    ├── LineaOC               (models.py)
    ├── HistorialSeguimiento  (models.py)
    └── RecordatorioOC        (models.py)

Plantillas (Vistas/)
    ├── base.html, hub/, auth/, shared/
    ├── rfq_capex/  → index, form, nuevo, detail
    └── seguimiento_oc/ → index, detalle, importar

Base de datos: SQLite (db.sqlite3) — 6 migraciones aplicadas
Autenticación: Local (dev) + AD LDAP (opt-in) + Nómina (opt-in) + Google OAuth (opt-in)
```

---

## 2. Estado por Módulo

### 2.1 RFQ / CAPEX (Flujo Edith) — ✅ Estable
| Función | Estado |
|---|---|
| Listado con filtros (estado, planta, decisión, búsqueda) | ✅ Funcional |
| Crear/editar RFQ con formulario | ✅ Funcional |
| Detalle con historial de estados y decisiones | ✅ Funcional |
| Cambio de estado (append-only, auditado) | ✅ Funcional |
| Cambio de decisión de seguimiento | ✅ Funcional |
| Importación Excel | ✅ Funcional (pandas instalado) |
| Parser de correo Form Approvals (regex) | ✅ Servicio existe, autocompletado en form.html |
| 5 tests pasan (18/18 total OK) | ✅ |

### 2.2 Seguimiento OC (Flujo Jacqueline) — ⚠️ Parcialmente funcional
| Función | Estado |
|---|---|
| Listado de OC (excluyendo Tenango) | ✅ Funcional |
| Importación Excel Oracle QES | ⚠️ **Bug — ver sección 3** |
| Detalle de OC con líneas y semáforo | ⚠️ **Bug — ver sección 3** |
| Registrar respuesta de proveedor | ⚠️ **Bug — ver sección 3** |
| Historial de seguimiento | ✅ Lógica correcta en service |
| Evaluación de vencimientos | ✅ Funcional |
| Recordatorios programados | ⚠️ Modelo existe, lógica de disparo no implementada |

### 2.3 Autenticación — ✅ Funcional en modo local
| Función | Estado |
|---|---|
| Login local (usuario/contraseña Django) | ✅ |
| Active Directory LDAP | ✅ Implementado, opt-in por `.env` |
| Google OAuth | ✅ Implementado, opt-in por `.env` |
| Autenticación por nómina | ✅ Implementado, opt-in por `.env` |
| Permission guard por rutas | ✅ Funcional (DataAnalytics desactivado = passthrough) |

### 2.4 Administración — ⚠️ Incompleta
Rutas declaradas (`usuarios`, `perfiles`, `módulos`, `supplier-sites`, `catálogos`) pero el contenido real del `administracion_controller.py` no fue inspeccionado a detalle — pendiente de revisar.

---

## 3. Bugs Verificados (Hechos, no hipótesis)

### BUG #1 — CRÍTICO: Campo `release` duplicado en `LineaOC` (models.py)
**Archivo:** `Modelos/supplyhub/models.py`, líneas 65 y 80  
```python
# Línea 65 (declaración original)
release = models.CharField(max_length=50, blank=True, default="")
# ...
# Línea 80 (declaración duplicada con comentario "# Columna R")
release = models.CharField(max_length=50, blank=True, default='')
```
**Efecto real:** Python toma la segunda declaración. En la DB el campo existe una sola vez (confirmado por `LineaOC._meta.get_fields()`), por lo que no hay crash. Sin embargo, el modelo tiene código redundante y confuso. Riesgo latente si se edita una declaración sin la otra.

---

### BUG #2 — CRÍTICO: Función de importación OC nunca es encontrada por el controlador
**Archivo:** `Controladores/seguimiento_oc_controller.py`, líneas 122-126  
```python
fn_importar = getattr(
    imp_service, 
    'importar_oc_excel',           # ← NO EXISTE
    getattr(imp_service, 'importar_ordenes_compra', None)  # ← NO EXISTE
)
```
**Nombre real de la función** en `importacion_oc_service.py`: `importar_oracle_open_po`  
**Efecto:** `fn_importar` siempre es `None`. El controlador muestra `"Servicio de importación no encontrado."` en cada intento de importación. **La importación de Oracle QES está rota.**

---

### BUG #3 — CRÍTICO: Campo `linea_oc` inexistente en `HistorialSeguimiento`
**Archivo:** `Controladores/seguimiento_oc_controller.py`, línea 64  
```python
HistorialSeguimiento.objects.create(
    linea_oc=linea,   # ← el campo se llama "linea", NO "linea_oc"
    ...
)
```
**Campo real** (confirmado en modelo y migración): `linea`  
**Efecto:** Lanzará `TypeError: HistorialSeguimiento() got an unexpected keyword argument 'linea_oc'` en cada POST al formulario de seguimiento. **El registro de respuestas del proveedor está roto.**

---

### BUG #4 — MENOR: `pandas` y `openpyxl` instalados pero no declarados en `requirements.txt`
**Archivo:** `requirements.txt`  
Los paquetes `pandas` (3.0.6) y `openpyxl` (3.1.5) están instalados en el `.venv` pero no aparecen en `requirements.txt`. Cualquier instalación limpia fallará en la importación Excel.

---

### BUG #5 — MENOR: Duplicado de ruta `rfq_capex` en `urls.py`
**Archivo:** `Modelos/supplyhub/urls.py`, líneas 23-24  
```python
path("hub/rfq-capex/", rfq_capex_index, name="rfq_capex"),
path("hub/rfq-capex/", rfq_capex_index, name="rfq_capex_index"),  # mismo path
```
Django registra ambos nombres apuntando al mismo path. No causa crash, pero `reverse("supplyhub:rfq_capex")` y `reverse("supplyhub:rfq_capex_index")` generan la misma URL. Funciona, pero es confuso.

---

### BUG #6 — MENOR: `views.py` importa `seguimiento_oc_index` del módulo incorrecto
**Archivo:** `Modelos/supplyhub/views.py`, línea 13  
```python
from Controladores.modules_controller import seguimiento_oc_index
```
Este `seguimiento_oc_index` es el **stub placeholder** del Step 3, no la implementación real de Jacqueline. Sin embargo, las URLs sí importan directamente del controlador correcto (`seguimiento_oc_controller.py`), por lo que las rutas funcionan bien. El `__all__` en `views.py` exporta la versión placeholder, que podría usarse erróneamente si otra vista llama `views.seguimiento_oc_index`.

---

### HIPÓTESIS (pendiente de confirmar): Contador de resumen de importación OC incompleto
El resumen de `importar_oracle_open_po` retorna `insertados_oc`, `insertados_linea` y `actualizados`, pero el controlador sólo accede a `.get('insertados', 0)` y `.get('actualizados', 0)`. El campo `insertados` no existe en el dict. El mensaje de éxito siempre mostraría "0 órdenes creadas" aunque insertara correctamente. (El BUG #2 impide llegar a este punto actualmente.)

---

## 4. Dependencias y Seguridad

| Aspecto | Estado |
|---|---|
| `pandas`, `openpyxl` instalados pero no en requirements.txt | ⚠️ Riesgo de deploy |
| `.env` con secretos — no en Git (`.gitignore` lo cubre) | ✅ |
| `db.sqlite3` no en Git | ✅ |
| `DEBUG=True` en desarrollo | ✅ Esperado |
| `DJANGO_SECRET_KEY` tomado de `.env` | ✅ |
| Credenciales OAuth/LDAP opt-in, desactivadas por defecto | ✅ |
| Correo automático | ✅ No implementado (sólo borradores conceptuales) |
| Migraciones destructivas pendientes | ✅ Ninguna identificada |

---

## 5. Plan de Correcciones Priorizado

### P1 — Estabilización (bloqueante, corregir primero)

| # | Archivo | Cambio | Impacto |
|---|---|---|---|
| 1 | `Controladores/seguimiento_oc_controller.py` | Renombrar `'importar_oc_excel'` → `'importar_oracle_open_po'` | Desbloquea importación OC |
| 2 | `Controladores/seguimiento_oc_controller.py` | Renombrar kwarg `linea_oc=` → `linea=` en `HistorialSeguimiento.objects.create()` | Desbloquea registro de respuestas |
| 3 | `requirements.txt` | Añadir `pandas==3.0.6` y `openpyxl==3.1.5` | Cierra brecha de deploy |
| 4 | `Modelos/supplyhub/models.py` | Eliminar declaración duplicada de `release` en `LineaOC` (línea 80) | Limpieza de código |

### P2 — Mejoras de seguimiento OC

| # | Tarea |
|---|---|
| 5 | Corregir mensaje de resumen de importación (clave `insertados_oc` vs `insertados`) |
| 6 | Añadir test de integración para `importar_oracle_open_po` con fixture de Excel |
| 7 | Añadir test HTTP para el POST de seguimiento por línea |
| 8 | Limpiar `views.py` para que exporte `seguimiento_oc_index` del controlador correcto |
| 9 | Implementar lógica de disparo de recordatorios (modelo existe, scheduler no) |

### P3 — Correo y producción (requiere coordinación con IT/Questum)

| # | Tarea |
|---|---|
| 10 | Auditar Google OAuth HTTP 403 (diagnóstico, no corrección ciega) |
| 11 | Configurar `STATIC_ROOT` / `whitenoise` para evitar warning en tests |

---

## 6. Primera Tarea Propuesta (pequeña y verificable)

**Corregir BUG #2 y BUG #3 en `seguimiento_oc_controller.py`**  

Son dos líneas de cambio, en el mismo archivo, con impacto directo en funcionalidad real sin riesgo de regresión en RFQ/CAPEX:

1. `'importar_oc_excel'` → `'importar_oracle_open_po'`  
2. `linea_oc=linea` → `linea=linea`

Después de la corrección se pueden añadir tests HTTP mínimos para ambos flujos y verificar que los 18 tests existentes siguen en verde.

**¿Autorización para proceder?**

---

## 7. Distinción Hechos / Hipótesis

**Hechos verificados:**
- 18/18 tests pasan en la suite actual
- `django check` sin issues
- Bug #1 (campo duplicado): visible en models.py + confirmado por `_meta.get_fields()` (1 sola instancia en DB)
- Bug #2 (nombre de función): `importar_oracle_open_po` es el nombre real, `importar_oc_excel` no existe
- Bug #3 (campo `linea_oc`): el campo del FK se llama `linea` en modelo y migración; el controlador usa `linea_oc`
- `pandas` y `openpyxl` instalados pero ausentes de `requirements.txt`

**Hipótesis (no verificadas en ejecución):**
- El contador `insertados` en el resumen de importación OC nunca coincide (el BUG #2 bloquea llegar ahí)
- El administracion_controller podría tener stubs sin implementar (no inspeccionado en detalle)
- El parser de correo Form Approvals funciona en servicio, pero no fue verificado integrado con el formulario HTML
