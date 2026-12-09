# Manual de Usuario — Perfiles TI, Administrador y Test

**Sistema:** Sistema Interno · Data Analytics (Questum)  
**Alcance:** Guía de operación, permisos y restricciones para los perfiles **TI**, **Administrador** y **Test**.

---

## 1. Acceso al Sistema (Inicio de Sesión)

El sistema cuenta con tres métodos de autenticación en la pantalla de inicio de sesión (`/login/`). Cada usuario solo puede ingresar mediante el **método de acceso** (`IdAcceso`) que tenga asignado y activo en la plataforma:

| Método de Acceso | Cómo ingresar | Dónde se valida |
| :--- | :--- | :--- |
| **Base de Datos (Nómina)** | Ingresar **Número de Nómina** y **Contraseña** en el formulario principal. | Validación de nómina y autorización en Data Analytics (`IdAcceso = 3`). |
| **Correo Electrónico (Google)** | Seleccionar **Entrar con Google** usando la cuenta corporativa autorizada. | OAuth de Google y autorización por correo en Data Analytics (`IdAcceso = 1`). |
| **Directorio Activo (LDAPS)** | Ingresar usuario de red y contraseña en `/ad-login/`. | Autenticación LDAPS y autorización en Data Analytics (`IdAcceso = 2`). |

> [!IMPORTANT]
> Para que el acceso sea concedido, deben cumplirse cuatro condiciones:
> 1. Credenciales válidas en el método correspondiente.
> 2. Asignación activa del usuario para ese método exacto (`Usuarios.Activo = 1`).
> 3. El método de acceso activo (`Acceso.Activo = 1`).
> 4. El **perfil asignado activo** (`Perfiles.Activo = 1`).
>
> Si alguna condición falla, el sistema mostrará el mensaje `Usuario sin permiso en DataAnalytics.` y registrará el intento fallido en auditoría.

---

## 2. Interfaz Principal y Barra de Navegación

Al iniciar sesión correctamente, el sistema muestra la **Portada** (`/`) con la barra superior de navegación:

- **Menú izquierdo:** Desplegables dinámicos generados según los permisos del perfil (`Administración`, `Dashboards`).
- **Zona derecha:**
  - Identificador del usuario autenticado (correo o nombre y nómina).
  - Insignia del **Perfil** activo (`TI`, `Administrador`, `Test`).
  - Insignia del **Método de acceso** utilizado (`Correo Electrónico`, `Directorio Activo`, `Base de Datos`).
  - Botón **Cerrar sesión** (limpia la identidad de sesión y redirige al login).

---

## 3. Matriz Comparativa de Perfiles (TI, Administrador y Test)

El sistema aplica una jerarquía estricta de seguridad en backend (`Controladores/`) independiente de la visibilidad del menú:

| Característica / Módulo | TI (ID 1) | Administrador (ID 2) | Test (ID 4) |
| :--- | :---: | :---: | :---: |
| **Estado habitual** | Activo | Activo | **Inactivo** (para pruebas) |
| **Submódulos asignados (ref.)** | 8 | 3 | 4 |
| **Administrar Usuarios (`/usuarios/`)** | Total (incluye usuarios TI) | Parcial (solo no-TI) | Sin acceso (HTTP 403) |
| **Administrar Perfiles (`/perfiles/`)** | Total (incluye perfil TI) | Parcial (no edita/asigna TI) | Sin acceso (HTTP 403) |
| **Administrar Módulos (`/modulos/`)** | Total | Permitido si está asignado | Sin acceso (HTTP 403) |
| **Log de Errores (`/error-logs/`)** | **Exclusivo TI** | Sin acceso (HTTP 403) | Sin acceso (HTTP 403) |
| **Gestión de Auditorías (`/auditorias/`)** | Según asignación | Según asignación | Según asignación (si está activo) |
| **Trazabilidad TPT (`/tpt/`)** | Según asignación | Según asignación | Según asignación (si está activo) |
| **Trabajadores Questum (`/trabajadores-questum/`)** | **Exclusivo TI** | Sin acceso (HTTP 403) | Sin acceso (HTTP 403) |
| **Metrología (`/metrologia/`)** | **Exclusivo TI** | Sin acceso (HTTP 403) | Sin acceso (HTTP 403) |

---

## 4. Detalle por Perfil

### 4.1 Perfil TI
Es el perfil de mayor privilegio técnico y operativo del sistema.
- **Gestión completa de seguridad:** Puede crear, editar, activar y desactivar usuarios de cualquier perfil (incluido `TI`), asignar el perfil `TI` y modificar los permisos del perfil `TI`.
- **Auto-permiso en submódulos:** Al crear un nuevo submódulo desde `/modulos/`, el sistema puede asignarlo automáticamente al perfil `TI`.
- **Módulos exclusivos:**
  - **Log de Errores (`/error-logs/`):** Consulta técnica de solo lectura con detalle de excepciones y *stacktrace*.
  - **Trabajadores Questum (`/trabajadores-questum/`):** Dashboard de solo lectura conectado a la vista SSO.
  - **Metrología (`/metrologia/`):** Dashboard de inspección de piezas (acceso provisional exclusivo para `TI`).

### 4.2 Perfil Administrador
Es el perfil operativo de administración funcional del negocio.
- **Qué puede hacer:**
  - Gestionar usuarios de perfiles `Administrador`, `Usuario` y otros perfiles no-TI (`Test`, etc.), incluyendo asignación de método de acceso y plantas.
  - Crear, editar y activar/desactivar perfiles no-TI y asignarles submódulos.
  - Administrar módulos y submódulos si tiene asignado el submódulo `/modulos/`.
  - Consultar los dashboards que tenga habilitados en `PerfilModulos`.
- **Restricciones de jerarquía:**
  - **No** puede crear, editar, activar ni desactivar usuarios con perfil `TI`.
  - **No** puede asignar el perfil `TI` a ningún usuario.
  - **No** puede editar, activar, desactivar ni modificar los permisos del perfil `TI`.
  - **No** tiene acceso a `Log de Errores`, `Trabajadores Questum` ni `Metrología` (si intenta acceder por URL directa, el sistema responde `403`).

### 4.3 Perfil Test
Es un perfil auxiliar diseñado para pruebas controladas de visualización y permisos.
- **Comportamiento cuando está Inactivo:** Mientras su estado en `/perfiles/` sea **Inactivo**, **ningún usuario asignado a `Test` podrá iniciar sesión**. El sistema denegará el acceso en el login.
- **Comportamiento al activarse:** Si un usuario `TI` o `Administrador` activa el perfil `Test`, el usuario podrá iniciar sesión y verá únicamente los submódulos marcados en su configuración (por ejemplo, dashboards de prueba).
- **Límites de seguridad:** Aunque se le asignaran rutas administrativas en base de datos, el backend bloquea el acceso de `Test` a `Usuarios`, `Perfiles`, `Módulos`, `Log de Errores`, `Trabajadores Questum` y `Metrología`, ya que dichos controladores exigen explícitamente perfil `TI` o `Administrador`.

---

## 5. Guía de Módulos de Administración

### 5.1 Administración de Usuarios (`/usuarios/`)
Disponible para **TI** y **Administrador**.
1. **Buscar candidato:** Permite localizar colaboradores por **Número de Nómina** o **Correo electrónico** (`/usuarios/buscar/`).
2. **Crear asignación:** Se define identificador, **Perfil**, **Método de acceso** (`Correo Electrónico`, `Directorio Activo` o `Base de Datos`) y **Plantas** autorizadas.
   - Una misma persona puede tener asignaciones independientes por método de acceso (por ejemplo, una por Nómina y otra por Correo).
3. **Editar / Activar / Desactivar:** Permite cambiar el perfil o método, actualizar plantas asignadas (`/usuarios/<id>/plantas/`) o habilitar/inhabilitar el acceso del usuario.

### 5.2 Administración de Perfiles (`/perfiles/`)
Disponible para **TI** y **Administrador**.
- Muestra el listado con columnas: `#`, `PERFIL`, `SUBMÓDULOS` (cantidad asignada), `ESTADO` (`Activo` / `Inactivo`) y `ACCIONES` (editar y activar/desactivar).
- **Nuevo perfil / Editar:** Permite definir el nombre del perfil y marcar mediante casillas los submódulos a los que tendrá acceso.
- **Activar / Desactivar:** Cambia el estado del perfil; desactivar un perfil impide el inicio de sesión de todos los usuarios vinculados a él.

### 5.3 Administración de Módulos (`/modulos/`)
Disponible para **TI** y **Administrador** (con permiso `/modulos/`).
- Permite administrar **Módulos padre** (ej. `Administración`, `Dashboards`, ruta técnica `#`) y **Submódulos** (nombre, ruta, orden, estado).
- Los submódulos base del sistema están protegidos y no muestran opción de eliminación física para evitar rupturas de navegación.

### 5.4 Log de Errores (`/error-logs/`) — Solo TI
- Pantalla de **solo lectura** (sin creación, edición ni borrado).
- Permite filtrar errores registrados por **rango de fechas** y revisar el detalle técnico (*stacktrace*) para diagnóstico.

---

## 6. Guía de Dashboards Disponibles

Todos los dashboards son de **solo lectura**:

1. **Sistema de Gestión de Auditorías (`/auditorias/`):**
   - Presenta secciones de navegación interna: **Cumplimiento**, **Efectividad**, **Hallazgos** y **CAPAs**, con KPIs, gráficas y filtros por planta, tipo y periodo.
2. **Sistema de Trazabilidad de Producto Terminado (`/tpt/`):**
   - Consulta de trazabilidad con filtros dinámicos (`/tpt/opciones/`) y exportación de datos (`/tpt/export/`).
3. **Trabajadores Questum (`/trabajadores-questum/`) — Solo TI:**
   - Consulta de plantilla de trabajadores desde vista SSO, con filtros por `planta`, búsqueda libre (`q`), `area`, `departamento`, `puesto`, `genero`, `tipo` y `nivel`, gráficas y exportación (`/trabajadores-questum/export/`).
4. **Metrología (`/metrologia/`) — Solo TI (provisional):**
   - Inspección de piezas limitada a las plantas **Ramos** y **Tenango**, con filtros por rango de fechas, planta, línea, modelo, operación, estatus y prioridad.

---

## 7. Solución de Problemas Frecuentes

- **"Usuario sin permiso en DataAnalytics." al iniciar sesión:**
  - Verificar que el usuario exista en `/usuarios/`, esté **Activo**, tenga seleccionado el **método de acceso exacto** con el que intenta entrar y que su **Perfil** esté **Activo** en `/perfiles/`.
- **Error 403 ("Permiso denegado") al abrir una URL:**
  - El perfil no tiene asignado ese submódulo o la ruta está restringida a `TI` / `Administrador`.
- **Un Administrador no puede editar un usuario o perfil:**
  - Confirmar si el registro objetivo pertenece al perfil `TI`; solo otro usuario `TI` puede modificarlo.
