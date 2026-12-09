# Manual de Usuario — Perfil Usuario

**Sistema:** Sistema Interno · Data Analytics (Questum)  
**Alcance:** Guía de acceso y consulta de información para colaboradores con el perfil **Usuario** (ID 3).

---

## 1. Descripción del Perfil

El perfil **Usuario** está orientado a la **consulta operativa (solo lectura)** de los tableros de indicadores asignados.  
En la configuración estándar del sistema, este perfil cuenta con acceso a **2 submódulos** dentro del menú **Dashboards**:

1. **Sistema de Gestión de Auditorías** (`/auditorias/`)
2. **Sistema de Trazabilidad de Producto Terminado (TPT)** (`/tpt/`)

> [!NOTE]
> El perfil **Usuario** no tiene acceso al menú de **Administración** (`Usuarios`, `Perfiles`, `Módulos`, `Log de Errores`) ni a dashboards técnicos exclusivos de TI (`Trabajadores Questum`, `Metrología`). Si intenta ingresar directamente por URL a una sección no autorizada, el sistema mostrará una pantalla de **Acceso denegado (403)**.

---

## 2. Cómo Iniciar Sesión

El sistema ofrece tres formas de ingreso en la pantalla de inicio (`/login/`). Debes utilizar **únicamente el método que te haya sido asignado** por TI o Administrador:

### Opción A: Por Número de Nómina (Base de Datos)
1. Ingresa a la pantalla principal de inicio de sesión (`/login/`).
2. Captura tu **Número Nómina** y tu **Contraseña**.
3. Haz clic en **Entrar**.

### Opción B: Por Correo Corporativo (Google)
1. En la sección **Opciones corporativas**, haz clic en **Entrar con Google**.
2. Selecciona tu cuenta de correo corporativo autorizada.

### Opción C: Por Active Directory (Usuario de red)
1. Ingresa a la opción de **Directorio Activo** (`/ad-login/`).
2. Captura tu usuario de red y contraseña corporativa.

> [!IMPORTANT]
> Si el sistema muestra el mensaje **`Usuario sin permiso en DataAnalytics.`**, significa que tu usuario aún no está dado de alta, está inactivo o intentaste entrar con un método distinto al que tienes autorizado. Contacta a **TI** o a un **Administrador** para revisar tu asignación.

---

## 3. Navegación Principal

Al iniciar sesión, llegarás a la **Portada** (`/`) del sistema:

- **Barra superior izquierda (`Dashboards`):** Despliega los tableros habilitados para tu perfil (**Sistema de Gestión de Auditorías** y **Sistema de Trazabilidad de Producto Terminado**).
- **Barra superior derecha:** Muestra tu identificador de usuario, la insignia de tu perfil (**Usuario**), el método con el que iniciaste sesión y el botón **Cerrar sesión**.

---

## 4. Uso de los Dashboards

Ambos módulos son de **solo lectura**, por lo que puedes consultar, filtrar y analizar información sin riesgo de modificar datos operativos.

### 4.1 Sistema de Gestión de Auditorías (`/auditorias/`)
Permite dar seguimiento al estado de las auditorías y hallazgos mediante cuatro secciones de navegación interna:

- **Cumplimiento:** Indicadores clave (KPIs), cumplimiento por tipo de auditoría, auditorías vencidas por responsable, distribución por planta, canceladas por tipo y serie por periodos.
- **Efectividad:** KPIs de efectividad, serie por periodos, desglose por planta/línea y por tipo, distribución de efectividad y listado de auditorías con menor efectividad.
- **Hallazgos:** KPIs de hallazgos, estatus agrupados y reales, clasificación por tipo, responsables con hallazgos abiertos, desglose por línea y serie por periodos.
- **CAPAs:** Resumen general, KPIs, distribución, cumplimiento, efectividad, serie por periodos y desglose por planta y tipo.

En cada sección puedes utilizar los **filtros disponibles** (como planta, tipo o periodo) para acotar los resultados mostrados en las tarjetas y gráficas.

### 4.2 Sistema de Trazabilidad de Producto Terminado (`/tpt/`)
Permite consultar la información de trazabilidad de producto terminado:

1. Selecciona los **filtros** deseados (las opciones se actualizan dinámicamente según tu selección).
2. Visualiza los indicadores, tablas y gráficas generadas para la consulta.
3. Si requieres trabajar con la información fuera del sistema, utiliza la opción de **Exportar** (`/tpt/export/`) para descargar los datos filtrados.

---

## 5. Cerrar Sesión

Cuando termines tu consulta, especialmente en equipos compartidos:
1. Haz clic en el botón **Cerrar sesión** ubicado en la esquina superior derecha.
2. El sistema limpiará los datos de tu sesión y te llevará de regreso a la pantalla de inicio de sesión.

---

## 6. Preguntas Frecuentes

- **¿Por qué no veo el menú "Administración"?**  
  Es el comportamiento normal del perfil **Usuario**; la administración de cuentas, perfiles y módulos está reservada para **Administrador** y **TI**.
- **¿Por qué no puedo entrar con Google si normalmente entro con Nómina (o viceversa)?**  
  Cada acceso está ligado a un método específico. Si necesitas usar otro método de inicio de sesión, solicita a **TI** o **Administrador** que te habilite la asignación correspondiente.
- **¿Puedo modificar registros en Auditorías o TPT?**  
  No. Todos los tableros de consulta son de **solo lectura**.
