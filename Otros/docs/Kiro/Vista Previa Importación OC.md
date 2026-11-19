# FASE A.2: Vista Previa Importación OC — COMPLETADA ✅

**Fecha:** 10 de noviembre, 2026  
**Módulo:** Seguimiento de Órdenes de Compra (Jacqueline - Compras Indirectas)  
**Commit:** `ceb5645`  
**Tests:** 7 nuevos, 32/32 pasando  

---

## 🎯 Objetivo Completado

Implementar sistema de previsualización de 2 pasos para importación de Órdenes de Compra desde Oracle QES, equivalente a FASE A.1 pero para el módulo de Jacqueline.

---

## 📦 Componentes Implementados

### 1. Servicio de Previsualización
**Archivo:** `Modelos/supplyhub/services/prevision_oc_service.py`

```python
def previsualizar_oracle_open_po(archivo_excel) -> dict
```

**Funcionalidad:**
- Lee archivo Excel QES Open Purchase Order Report
- Clasifica cada línea como:
  - **nuevo**: OC nueva o línea nueva que se insertará
  - **actualizar**: línea existente con cambios detectados
  - **duplicado**: línea idéntica ya existente (sin cambios)
  - **error**: problema de validación (OC sin número, campos faltantes)

**Validaciones:**
- Campos obligatorios: `Po Number`, `Release Number`, `Line Number`
- Comparación de campos de texto: código artículo, descripción, unidad medida, estatus, correo
- Comparación de cantidades: solicitada, pendiente, recibida, precio unitario
- Comparación de fechas: fecha original (Need By Date)

**Normalización:**
- Valores vacíos (`""`, `None`, `"nan"`) se consideran iguales
- Conversión `Decimal` → `float` para comparaciones consistentes
- Normalización de texto: `.strip()` y validación de "nan"

---

### 2. Controladores Actualizados
**Archivo:** `Controladores/seguimiento_oc_controller.py`

#### `importar_oc_view` (Paso 1)
- Recibe archivo Excel
- Llama a `previsualizar_oracle_open_po()`
- Renderiza vista previa con KPIs y tabla clasificada
- Guarda nombre de archivo en sesión para referencia

#### `importar_oc_confirmar` (Paso 2)
- Re-subida obligatoria del archivo (seguridad)
- Llama a `importar_oracle_open_po()` (función existente)
- Muestra resumen de importación (OCs creadas, líneas creadas/actualizadas)
- Limpia sesión y redirige a listado

**Ruta Nueva:**
- `hub/seguimiento-oc/importar/confirmar/` → `importar_oc_confirmar`

---

### 3. Vistas HTML

#### `Vistas/seguimiento_oc/importar.html` (actualizada)
- Formulario de subida de archivo Excel
- Botón: "Previsualizar Importación"
- Instrucciones claras sobre formato requerido (QES Open PO Report)
- Sección de ayuda con columnas requeridas

#### `Vistas/seguimiento_oc/importar_previa.html` (nueva)
- **KPI Cards:** 4 tarjetas con contadores por estado
  - Verde: Líneas Nuevas
  - Naranja: Actualizaciones
  - Gris: Duplicados
  - Rojo: Errores

- **Tabla de Registros:**
  - Columnas: Fila, OC #, Release, Línea, Descripción, Proveedor, Planta, Estado, Razón
  - Filas con color según estado:
    - `#f0fdf4` (verde claro): nuevo
    - `#fffbeb` (naranja claro): actualizar
    - `#f9fafb` (gris claro): duplicado
    - `#fef2f2` (rojo claro): error

- **Formulario de Confirmación:**
  - Re-subida obligatoria del archivo
  - Botón: "✓ Confirmar e Importar" (verde)
  - Advertencia: "Vuelve a subir el mismo archivo"

---

## 🧪 Tests Implementados

**Archivo:** `tests/test_importacion_oc_preview.py`  
**Total:** 7 tests, 100% pasando

### Test 1: `test_previa_registros_nuevos`
- Detecta correctamente OCs y líneas completamente nuevas
- Verifica estado `"nuevo"` y razón descriptiva

### Test 2: `test_previa_registros_duplicados`
- Identifica líneas existentes sin cambios
- Verifica estado `"duplicado"` y razón

### Test 3: `test_previa_registros_actualizar`
- Detecta cambios en cantidades (pendiente, recibida)
- Verifica estado `"actualizar"` con lista de campos modificados

### Test 4: `test_previa_errores_validacion`
- Valida campos obligatorios faltantes
- Detecta OCs sin número o inválidos

### Test 5: `test_idempotencia_importacion`
- Importar mismo archivo 2 veces no duplica registros
- Segunda ejecución: 0 insertados, 1 actualizado
- Confirma que BD solo tiene 1 OC y 1 línea

### Test 6: `test_linea_nueva_para_oc_existente`
- Agregar líneas nuevas a OC existente
- Línea 1 (existente) → duplicado
- Línea 2 (nueva) → nuevo

### Test 7: `test_normalizacion_valores_vacios`
- Valores vacíos (`""`, `None`, `NaN`) se normalizan como iguales
- Línea con correo vacío en BD vs NaN en archivo → duplicado

---

## 🔑 Decisiones de Diseño

### Comparación de Campos
**Campos comparados para detectar cambios:**
1. **Texto:** codigo_articulo, descripcion, unidad_medida, estatus_necesidad, correo_proveedor
2. **Cantidades:** cantidad_solicitada, cantidad_pendiente, cantidad_recibida, precio_unitario
3. **Fechas:** fecha_original (Need By Date)

**Campos NO comparados (no afectan duplicados):**
- `fecha_creacion_po`: timestamp de auditoría
- `ubicacion_entrega`: derivado de planta
- `fecha_comprometida`: inicialmente igual a fecha_original
- Campos calculados: `dias_tarde`, `comentarios` (no vienen en archivo)

### Normalización de Valores Vacíos
**Problema:** pandas devuelve `NaN`, Django guarda `""` o `None`

**Solución:**
```python
def normalizar(val):
    if val is None or val == "" or (isinstance(val, str) and val.lower() == "nan"):
        return ""
    return str(val).strip()
```

### Conversión Decimal → Float
**Problema:** Django `DecimalField` devuelve `Decimal('200.0000')`, pandas devuelve `int(200)`

**Solución:**
```python
cant_sol_actual = float(linea_existente.cantidad_solicitada) if linea_existente.cantidad_solicitada else 0.0
cant_sol_nueva = float(cant_sol) if pd.notnull(cant_sol) else 0.0
```

---

## 🔒 Seguridad

### Re-subida de Archivo
- **NO se guarda archivo en sesión** (evita vulnerabilidades de inyección)
- Usuario debe **re-subir el mismo archivo** en paso 2
- Garantiza que datos importados sean exactamente los revisados

### Validación en Ambos Pasos
- Paso 1: Previsualización con validación completa
- Paso 2: Importación con misma lógica de validación
- No hay bypass posible

---

## 📊 Resultados de Tests

```
Found 32 test(s).
System check identified no issues (0 silenced).
................................
----------------------------------------------------------------------
Ran 32 tests in 23.168s

OK
```

**Desglose:**
- 18 tests originales (auditoría, auth, models)
- 7 tests FASE A.1 (RFQ/CAPEX preview)
- 7 tests FASE A.2 (OC preview)

---

## 🚀 Próximos Pasos

### FASE B: Validaciones Extendidas
- B.1: Validación de integridad referencial (proveedores, plantas)
- B.2: Validación de reglas de negocio (cantidades negativas, fechas pasadas)
- B.3: Alertas de cambios significativos (precio unitario >20% diferencia)

### FASE C: Auditoría y Trazabilidad
- C.1: Registro de importaciones con timestamp y usuario
- C.2: Log de cambios por importación (antes/después)
- C.3: Historial de importaciones por módulo

### FASE D: Manejo de Errores Robusto
- D.1: Continuar importación con errores parciales
- D.2: Exportar registros con error para corrección
- D.3: Re-intentar solo registros fallidos

---

## 📁 Archivos Modificados/Creados

### Nuevos:
- `Modelos/supplyhub/services/prevision_oc_service.py` (278 líneas)
- `Vistas/seguimiento_oc/importar_previa.html` (168 líneas)
- `tests/test_importacion_oc_preview.py` (409 líneas)

### Modificados:
- `Controladores/seguimiento_oc_controller.py` (+32 líneas)
- `Modelos/supplyhub/urls.py` (+2 líneas - nueva ruta)
- `Vistas/seguimiento_oc/importar.html` (actualizado con instrucciones)

**Total:** +855 líneas, 32/32 tests OK

---

## ✅ Checklist de Completitud FASE A.2

- [x] Servicio de previsualización creado
- [x] Controlador de 2 pasos implementado
- [x] Ruta de confirmación agregada
- [x] Vista de subida actualizada
- [x] Vista de previsualización con KPIs creada
- [x] Validación de campos obligatorios
- [x] Detección de registros nuevos
- [x] Detección de actualizaciones
- [x] Detección de duplicados
- [x] Detección de errores
- [x] Normalización de valores vacíos
- [x] Comparación de cantidades Decimal/int
- [x] Tests de previsualización (7/7 OK)
- [x] Tests de idempotencia (1/1 OK)
- [x] Integración con importación existente
- [x] Re-subida de archivo en confirmación
- [x] Sin almacenamiento en sesión
- [x] Commit creado: `ceb5645`

---

**Estado:** FASE A.2 COMPLETADA ✅  
**Siguiente:** FASE B o según instrucciones del usuario
