# SupplyHub — Estado Actual y Plan de Desarrollo
**Fecha:** 10 de noviembre de 2026  
**Rama:** `feat/supplyhub-desarrollo-integral`  
**Base:** `main` (commit 878ef3f)  

---

## 1. Estado Actual (Post-Correcciones)

### 1.1 Correcciones Aplicadas ✅
- **Bug #1:** Campo `release` duplicado en LineaOC → eliminada declaración redundante
- **Bug #2:** `importar_oc_excel` → `importar_oracle_open_po` (función correcta)
- **Bug #3:** `linea_oc=linea` → `linea=linea` en HistorialSeguimiento
- **Bug #4:** `pandas==3.0.6` y `openpyxl==3.1.5` añadidos a requirements.txt

**Tests:** 18/18 OK | **Django check:** limpio | **Commit:** 9abf682

---

### 1.2 Módulos Implementados

#### RFQ / CAPEX (Edith) — ✅ Funcional
| Componente | Estado |
|---|---|
| Modelo `RFQCapex` con estados/decisiones | ✅ |
| Historial append-only auditado | ✅ |
| Crear/editar/detalle con formularios | ✅ |
| Filtros: estado, planta, decisión, búsqueda | ✅ |
| Importación Excel (pandas) | ✅ |
| Parser regex Form Approvals | ✅ Implementado |
| Normalización plantas (Tenango/MAQ RA) | ✅ |
| **Pendiente:** Vista previa Excel antes de import | ❌ |
| **Pendiente:** Validación duplicados en UI | ❌ |

#### Seguimiento OC (Jacqueline) — ⚠️ Parcial
| Componente | Estado |
|---|---|
| Modelo OrdenCompra/LineaOC con Release | ✅ |
| Importación Oracle QES | ✅ Corregido |
| Listado con filtro plantas (sin Tenango) | ✅ |
| Detalle de OC con semáforo vencimientos | ✅ |
| Registro respuestas proveedor | ✅ Corregido |
| Historial de seguimiento | ✅ |
| **Pendiente:** Vista previa importación | ❌ |
| **Pendiente:** Idempotencia verificada con tests | ❌ |
| **Pendiente:** Validación clave OC/Release/Línea | ❌ |
| **Pendiente:** Recordatorios programados | ❌ |

#### Mínimos y Máximos — ❌ No iniciado
| Componente | Estado |
|---|---|
| Análisis archivo `XXGQ_INV_DIA___MIN_MAX` | ❌ |
| Modelo y campos | ❌ |
| Importación | ❌ |
| Relación con LineaOC | ❌ |

#### Integración Correo — ❌ No iniciado
| Componente | Estado |
|---|---|
| Gmail API / OAuth 2.0 | ❌ |
| Extracción Form Approvals | ❌ Parser existe, no integrado |
| Borradores revisables | ❌ |
| Diagnóstico HTTP 403 | ❌ |

---

## 2. Archivos Fuente Reales Identificados

### Edith (Compras Directas)
1. `Control y seguimiento de RFQ de CAPEX (1).xlsx` — maestro de seguimiento
2. `RFQ CAPEX Interno - Solicitud de Cotizacion (respuestas).xlsx` — respuestas Form
3. `Captura de pantalla (173).png` — evidencia UI
4. Confirmaciones chat:
   - RFQ = número de PEDIDO (ej: #228)
   - Criterio: "Luis me dice cuáles cotizar" → **no hay filtro automático claro**
   - Fuente: correos Form Approvals → Google Sheet → Excel export

### Jacqueline (Compras Indirectas)
1. `QES_Open_Purchase_Order_Report__by_Buyer__463363_2026_9_11_6h1m54s.xlsx` — reporte Oracle
2. `XXGQ_INV_DIA___MIN_MAX_463362_2026_9_11_6h0m12s.xlsx` — mínimos/máximos
3. `CAMPOS.png` + `Respuesta en Hoja de Calculo.png` — capturas UI
4. `proyecto jaki (1).pdf` — documento de requerimientos
5. Confirmaciones chat:
   - Filtra por compradores pero "solo ve a Tannia"
   - Necesita Release (columna R)
   - Plantillas rápidas de respuesta
   - Seguimiento por línea

---

## 3. Plan de Desarrollo Priorizado

### FASE A — Estabilización y Vista Previa (Actual) 🔴
**Objetivo:** Completar importaciones con vista previa, validación y tests

#### A.1 Vista Previa Importación RFQ/CAPEX
- [ ] Endpoint `/hub/rfq-capex/importar/previa/` (POST archivo → JSON)
- [ ] Servicio `previsualizar_rfq_excel()` retorna: pendientes crear, actualizar, duplicados, errores
- [ ] Template `rfq_capex/importar_previa.html` con tabla revisable
- [ ] Confirmación humana antes de `importar_rfq_capex_excel()`
- [ ] Test unitario idempotencia: mismo Excel 2x = 0 cambios segunda vez

#### A.2 Vista Previa Importación OC
- [ ] Endpoint `/hub/seguimiento-oc/importar/previa/`
- [ ] Servicio `previsualizar_oracle_open_po()` con validaciones:
  - Clave única: `(numero_oc, sistema_origen)` para OC
  - Clave única: `(orden, release, numero_linea)` para LineaOC
  - Detectar registros idénticos vs modificados
- [ ] Template `seguimiento_oc/importar_previa.html`
- [ ] Test idempotencia Oracle QES

#### A.3 Tests de Integración
- [ ] `test_import_rfq_preview_and_confirm()`
- [ ] `test_import_oc_idempotent()`
- [ ] `test_import_oc_release_column_parsing()`
- [ ] `test_seguimiento_linea_post_creates_historial()`

**Entregable:** Importaciones robustas con validación humana y tests 18→25+

---

### FASE B — RFQ/CAPEX Completitud
**Objetivo:** Validar datos reales y cerrar brechas funcionales

#### B.1 Análisis Archivo Excel Real
- [ ] Leer `Control y seguimiento de RFQ de CAPEX (1).xlsx`
- [ ] Mapear columnas reales vs modelo `RFQCapex`
- [ ] Identificar campos faltantes en modelo
- [ ] Confirmar interpretación PEDIDO vs Request # con Edith

#### B.2 Validaciones
- [ ] Detección duplicados por `rfq` (número pedido)
- [ ] Normalización plantas automática con preservación origen
- [ ] Estados obligatorios según flujo Questum
- [ ] Validación correo_solicitante formato

#### B.3 Parser Form Approvals (Integrar)
- [ ] Endpoint `/hub/rfq-capex/parsear-correo/` (POST texto → JSON)
- [ ] Formulario con textarea + botón "Pegar Correo"
- [ ] Preview campos extraídos antes de guardar
- [ ] Test con ejemplos reales anonimizados

**Entregable:** Módulo RFQ/CAPEX validado con datos reales de Edith

---

### FASE C — Seguimiento OC Extensión
**Objetivo:** Columna Release, estados dinámicos y preparación recordatorios

#### C.1 Análisis Reporte Oracle Real
- [ ] Leer `QES_Open_Purchase_Order_Report__by_Buyer` completo
- [ ] Mapear todas las columnas vs modelo LineaOC
- [ ] Identificar campos faltantes (Supplier Site, etc.)
- [ ] Confirmar Release parsing (columna R)

#### C.2 Estados Dinámicos OC
- [ ] Calcular estado OC basado en todas sus líneas
- [ ] Lógica: OC cerrada si todas líneas entregadas/canceladas
- [ ] Semáforo visual mejorado: al día / próximo a vencer / vencido

#### C.3 Recordatorios (Modelo + Lógica)
- [ ] Modelo `RecordatorioOC` ya existe ✅
- [ ] Servicio `programar_recordatorio_linea(linea, intervalo=24h)`
- [ ] Lógica: no duplicar, cancelar si entregado
- [ ] **NO enviar correos automáticamente** — solo registrar
- [ ] Test programación y cancelación

**Entregable:** Módulo Seguimiento OC con Release completo y recordatorios programables

---

### FASE D — Mínimos y Máximos
**Objetivo:** Implementar seguimiento de inventario mín/máx

#### D.1 Análisis Archivo
- [ ] Leer `XXGQ_INV_DIA___MIN_MAX_463362_2026_9_11_6h0m12s.xlsx`
- [ ] Identificar columnas: artículo, planta, stock, mínimo, máximo
- [ ] Determinar relación con LineaOC (por código artículo?)

#### D.2 Implementación
- [ ] Modelo `MinMax` con campos identificados
- [ ] Importación Excel con validación
- [ ] Vista comparativa vs stock actual
- [ ] Historial de cambios mín/máx

**Entregable:** Módulo Mínimos/Máximos operativo

---

### FASE E — Integración Correo (Diagnóstico)
**Objetivo:** Auditar bloqueos Gmail API, no implementar envío automático

#### E.1 Diagnóstico HTTP 403
- [ ] Revisar permisos Google Workspace de cuenta corporativa
- [ ] Identificar si TI bloquea Gmail API para apps externas
- [ ] Documentar restricciones corporativas
- [ ] Proponer alternativa: adaptador de prueba con borradores locales

#### E.2 Extractor Form Approvals (Stand-alone)
- [ ] Servicio `parser_rfq_service.py` ya existe ✅
- [ ] Crear endpoint `/hub/rfq-capex/extraer-correo/` (POST texto → JSON)
- [ ] UI: pegar correo → vista previa campos → confirmar → crear RFQ
- [ ] **NO leer buzón automáticamente** sin permisos corporativos

**Entregable:** Diagnóstico documentado + extractor manual funcional

---

### FASE F — Documentación y Preparación Deploy
**Objetivo:** Actualizar docs con lo realmente implementado

#### F.1 Actualizar Documentación
- [ ] README.md: arquitectura real, comandos actualizados
- [ ] MD050 Diseño Funcional: funciones verificadas vs propuestas
- [ ] Memoria Técnica: decisiones técnicas, limitaciones conocidas
- [ ] Documento de Montaje: pasos deploy, dependencias, migraciones

#### F.2 Preparación Deploy
- [ ] `.env.example` actualizado con todas las variables
- [ ] Verificar `requirements.txt` completo
- [ ] Script de verificación pre-deploy
- [ ] Checklist permisos corporativos necesarios

**Entregable:** Documentación completa y checklist de despliegue

---

## 4. Criterios de Éxito

### Por Fase
- **Fase A:** Tests 18→25+, importaciones con vista previa funcionan
- **Fase B:** Datos reales de Edith mapean correctamente
- **Fase C:** Release column funciona, recordatorios programables
- **Fase D:** Mín/máx importa y relaciona con OC
- **Fase E:** HTTP 403 diagnosticado, extractor manual funciona
- **Fase F:** Docs completos, checklist deploy verificado

### Global
- Suite de tests >30 casos, todos en verde
- Importaciones idempotentes verificadas
- Sin datos confidenciales en Git
- Permisos corporativos documentados
- README refleja sistema real, no propuestas

---

## 5. Riesgos Identificados

| Riesgo | Mitigación |
|---|---|
| Columnas Oracle reales ≠ asumidas | Analizar archivo real antes de programar |
| Permisos Gmail bloqueados por TI | Adaptador local + diagnóstico documentado |
| Criterio filtro RFQ Edith no claro | Implementar todos, flag manual decisión Luis |
| Duplicados OC por importaciones múltiples | Validación clave única + tests idempotencia |
| Recordatorios sin scheduler configurado | Solo modelo + lógica, no cron automático |

---

## 6. Siguiente Acción Inmediata

**Iniciar FASE A.1** — Vista Previa Importación RFQ/CAPEX

1. Crear servicio `previsualizar_rfq_excel()`
2. Endpoint `/hub/rfq-capex/importar/previa/`
3. Template con tabla revisable
4. Test unitario idempotencia

**Autorización para continuar?**
