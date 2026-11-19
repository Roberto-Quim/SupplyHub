# SupplyHub — Informe FASE A.1 Completada
**Fecha:** 10 de noviembre de 2026  
**Rama:** `feat/supplyhub-desarrollo-integral`  
**Commit:** 564fda9

---

## Resumen Ejecutivo

✅ **FASE A.1 — Vista Previa Importación RFQ/CAPEX** completada exitosamente.

**Tests:** 25/25 OK (18 anteriores + 7 nuevos)  
**Archivos modificados:** 4  
**Archivos nuevos:** 3 servicios + 2 templates + 1 archivo tests  

---

## Funcionalidades Implementadas

### 1. Servicio de Previsualización
**Archivo:** `Modelos/supplyhub/services/prevision_rfq_service.py`

```python
def previsualizar_rfq_excel(archivo_excel) -> dict
```

**Capacidades:**
- ✅ Lee Excel sin modificar base de datos
- ✅ Detecta columnas en múltiples formatos (RFQ, PEDIDO, Request #)
- ✅ Normaliza plantas automáticamente (Tenango / MAQ RA)
- ✅ Clasifica cada registro:
  - **Nuevo:** RFQ no existe en BD
  - **Actualizar:** RFQ existe con cambios en campos principales
  - **Duplicado:** RFQ existe sin cambios (omitir)
  - **Error:** Fila con datos inválidos
- ✅ Retorna resumen con contadores por categoría
- ✅ Preserva trazabilidad (número de fila Excel)

**Lógica de Comparación:**
```python
# Normaliza '' como igual a ausencia de dato
# Compara solo campos principales: descripcion, solicitante, planta, clave_capex
# Ignora cambios en campos secundarios para evitar falsos positivos
```

---

### 2. Controlador de Importación (2 Pasos)
**Archivo:** `Controladores/rfq_capex_controller.py`

**Función:** `rfq_capex_import(request)`

**Flujo:**

```
┌─────────────────────────────────────────────────────────┐
│  PASO 1: Carga Archivo                                  │
│  GET /hub/rfq-capex/importar/                          │
│  → Template: importar.html                              │
│  → Usuario sube archivo Excel                           │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│  PASO 2: Vista Previa                                   │
│  POST /hub/rfq-capex/importar/ (sin confirmar)         │
│  → Ejecuta previsualizar_rfq_excel()                    │
│  → Template: importar_previa.html                       │
│  → Usuario revisa: nuevos, actualizar, duplicados       │
│  → Usuario decide: confirmar o cancelar                 │
└─────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────┐
│  PASO 3: Confirmación                                   │
│  POST /hub/rfq-capex/importar/ (confirmar=1)           │
│  → Usuario re-sube archivo (seguridad)                  │
│  → Ejecuta importar_rfq_capex_excel()                   │
│  → Guarda cambios en BD                                 │
│  → Redirect a listado con mensaje de éxito             │
└─────────────────────────────────────────────────────────┘
```

**Seguridad:** Re-upload obligatorio en confirmación evita ataques de replay.

---

### 3. Templates UI

#### `importar.html`
- Formulario de carga con drag&drop visual
- Instrucciones de formato esperado
- Explicación proceso de 3 pasos
- Validación client-side (accept=".xlsx,.xls")

#### `importar_previa.html`
- **KPI Cards:** Total, Nuevos (verde), Actualizar (ámbar), Duplicados (gris), Errores (rojo)
- **Tabla Revisable:** Scroll vertical con sticky header
- **Semáforo Visual:**
  - Fila verde: Nuevo
  - Fila ámbar: Actualizar
  - Fila gris: Duplicado (sin cambios)
  - Fila roja: Error
- **Alerta de Errores:** Panel destacado si hay errores con lista detallada
- **Formulario de Confirmación:** Re-upload + botón confirmar
- **Botón deshabilitado** si solo hay errores (0 registros válidos)

---

## Tests Implementados

**Archivo:** `tests/test_importacion_rfq_preview.py`

### Suite de 7 Tests

| # | Test | Objetivo |
|---|------|----------|
| 1 | `test_prevision_detecta_nuevos_rfq` | Identifica RFQ nuevos correctamente |
| 2 | `test_prevision_detecta_actualizaciones` | Detecta cambios en RFQ existentes |
| 3 | `test_prevision_detecta_duplicados_sin_cambios` | Identifica duplicados exactos |
| 4 | `test_idempotencia_importacion_misma_data` | Mismo Excel 2x = 1 insert + 1 update |
| 5 | `test_normalizacion_plantas_en_prevision` | Normaliza "Tenango" y "MAQ RA" |
| 6 | `test_prevision_http_endpoint_requiere_login` | Protección autenticación |
| 7 | `test_prevision_http_endpoint_retorna_template` | Endpoint funcional |

**Todos los tests pasan:** ✅ 25/25 OK

---

## Cambios en Archivos Existentes

### `Controladores/rfq_capex_controller.py`
**Antes:**
```python
@supplyhub_route_required(RFQ_ROUTE)
def rfq_capex_import(request):
    if request.method == "POST" and request.FILES.get("archivo"):
        resumen = importar_rfq_capex_excel(...)
        messages.success(...)
        return redirect("supplyhub:rfq_capex_index")
    return render(request, "rfq_capex/importar.html")
```

**Después:**
- Flujo de 2 pasos (previa + confirmar)
- Validación condicional: `if not request.POST.get("confirmar")`
- Renderiza template de previsualización antes de confirmar
- Manejo de errores mejorado con try/except

---

## Validaciones Verificadas

### Idempotencia
✅ **Mismo archivo importado 2 veces:**
- 1ª vez: 1 registro insertado
- 2ª vez: 0 insertados, 1 actualizado (sin cambios reales)
- Total en BD: 1 único registro (no duplicados)

### Normalización de Plantas
✅ **Variantes detectadas:**
- "Questum Macimex Tenango" → `MACIMEX_TENANGO`
- "Tenango" → `MACIMEX_TENANGO`
- "MAQ RA" → `MAQ_RA`
- "Maquinados Ramos Arizpe" → `MAQ_RA` (fallback)
- Preserva valor original en `planta_origen`

### Detección de Duplicados
✅ **Comparación inteligente:**
- Campos principales: descripcion, solicitante, planta, clave_capex
- Trata `''` como equivalente a campo vacío
- Ignora campos secundarios (comparativa, proveedor_seleccionado, fechas)

---

## Problemas Resueltos Durante Desarrollo

### Bug #1: Contador de Duplicados
**Error:** `resumen[estado + ("s" if estado == "nuevo" else "")] += 1`  
**Problema:** Para "duplicado" generaba `resumen["duplicado"]` en vez de `resumen["duplicados"]`  
**Solución:** Reemplazar con `if/elif` explícito por estado

### Bug #2: Comparación de Campos Vacíos
**Error:** `rfq_existente.clave_capex != proyecto` fallaba con `None != ''`  
**Problema:** Django devuelve `''` para CharField, pero comparación directa no normaliza  
**Solución:** Normalizar con `campo or ''` antes de comparar

---

## Próximas Acciones (FASE A.2)

**Objetivo:** Vista Previa Importación de Órdenes de Compra

Tareas pendientes:
- [ ] Servicio `previsualizar_oracle_open_po()`
- [ ] Validación clave única `(numero_oc, sistema_origen)` para OC
- [ ] Validación clave única `(orden, release, numero_linea)` para LineaOC
- [ ] Template `seguimiento_oc/importar_previa.html`
- [ ] Test idempotencia Oracle QES
- [ ] Test parsing columna Release

---

## Estado Global del Proyecto

**Tests:** 25/25 ✅  
**Commits en rama:** 2 (correcciones bugs + FASE A.1)  
**Módulos:**
- RFQ/CAPEX: ✅ Funcional + Vista Previa
- Seguimiento OC: ⚠️ Funcional, falta Vista Previa
- Mínimos/Máximos: ❌ No iniciado
- Correo: ❌ No iniciado

**Siguiente sesión:** Iniciar FASE A.2 (Vista Previa OC) o pausa para revisión.
