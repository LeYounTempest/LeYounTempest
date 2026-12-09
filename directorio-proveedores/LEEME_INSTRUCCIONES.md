# Directorio de Proveedores (Excel + VBA)

Sistema de gestión de proveedores con interfaz propia, 100 % mediante macros VBA.
Guarda **solo dos datos**: nombre y número de teléfono. Capacidad: **50 proveedores**.

| Archivo | Contenido |
|---|---|
| `Directorio_Proveedores.xlsm` | **El sistema** (libro con macros, base de datos vacía) |
| `vba/` | Código VBA completo (`modDirectorio.bas`, `shSistema.cls`, `ThisWorkbook.cls`, `shBaseDatos.cls`) |
| `build/` | Generador del `.xlsm` y pruebas automáticas de las macros |

---

## 1. Cómo habilitar las macros

1. Copie el archivo a una carpeta local (Documentos, Escritorio…), **no lo ejecute desde el correo ni desde un ZIP**.
2. Si Windows lo marcó como descargado: clic derecho sobre el archivo → **Propiedades** → casilla **Desbloquear** → Aceptar.
3. Ábralo con Excel. Si aparece la barra amarilla:
   - **Vista protegida** → botón **Habilitar edición**.
   - **Advertencia de seguridad: las macros se han deshabilitado** → botón **Habilitar contenido**.
4. Verá la pantalla **SISTEMA** con los botones. Si los botones no responden, las macros siguen deshabilitadas: repita el paso 3.

**Para que no vuelva a preguntar (opcional):** *Archivo → Opciones → Centro de confianza → Configuración del Centro de confianza → Ubicaciones de confianza → Agregar nueva ubicación* y elija la carpeta donde guarda el archivo.

> En Excel para Mac las macros VBA funcionan, pero la tipografía *Segoe UI* no existe: el diseño se verá con otra fuente.

---

## 2. Cómo usar el sistema

La hoja **SISTEMA** tiene tres zonas: formulario (arriba izquierda), buscador (abajo izquierda) y resultados (derecha).

| Acción | Cómo hacerlo |
|---|---|
| **Agregar** | Escriba *Nombre* y *Teléfono* en el formulario → **AGREGAR**. El proveedor aparece en la lista de resultados. |
| **Buscar** | Escriba el nombre completo o solo algunas letras (sin importar mayúsculas ni acentos) → **BUSCAR**. Se muestran **nombre y teléfono** en la tarjeta grande y todas las coincidencias en la lista. También encuentra por parte del teléfono (3 o más dígitos). Con el buscador vacío lista todos los proveedores. Si no existe, muestra el mensaje *"no existe en el directorio"*. |
| **Editar** | **BUSCAR** → haga **clic sobre la fila** del proveedor (se resalta en turquesa y sus datos pasan al formulario) → cambie el nombre y/o el teléfono → **EDITAR**. |
| **Eliminar** | **BUSCAR** → clic sobre la fila → **ELIMINAR** → confirme en el cuadro de diálogo (por defecto queda marcado *No*). |
| **Ordenar A-Z** | **ORDENAR A-Z** ordena toda la base alfabéticamente (ignora mayúsculas y acentos) y muestra la lista ordenada. |
| **Limpiar** | **LIMPIAR** vacía el buscador, el formulario, la tarjeta y la lista de resultados. |

Cada alta, edición, eliminación u orden **guarda el archivo automáticamente** (no se pierde nada al cerrar y volver a abrir). El panel *Estado del directorio* y el contador del encabezado muestran cuántos registros hay y cuántos espacios quedan.

### Reglas y validaciones
- Nombre y teléfono son **obligatorios**. Nombre: 2–80 caracteres. Teléfono: solo dígitos, espacios y `+ - ( ) . /`, entre 6 y 20 dígitos.
- **Sin duplicados:** se rechaza un nombre ya existente (ignorando mayúsculas/acentos/espacios de más) o un teléfono ya registrado (aunque cambie el formato, p. ej. `022 345 678` = `022345678`).
- **Ceros iniciales conservados:** las celdas de teléfono son de tipo *Texto*, `0991234567` se guarda tal cual.
- **Máximo 50 registros:** el 51.º se rechaza con aviso.
- Los errores inesperados muestran un mensaje con el detalle en lugar de cerrar Excel.

### Hoja BASE DE DATOS
Columna A = nombre, columna B = teléfono (filas 4 a 53). Las macros la reescriben compactada (sin filas vacías intermedias). Puede consultarla, pero conviene **no editarla a mano ni renombrar las hojas** (el sistema las localiza por nombre: `SISTEMA` y `BASE DE DATOS`).

La hoja SISTEMA está protegida sin contraseña (solo se editan los 3 campos de entrada). Para modificar el diseño: *Revisar → Desproteger hoja*.

---

## 3. Si algo no funciona

- **Los botones no hacen nada** → macros deshabilitadas (sección 1).
- **"No se puede ejecutar la macro…"** → el archivo se abrió desde una ubicación bloqueada; use *Desbloquear* (sección 1, paso 2).
- **Alternativa (reconstruir las macros a mano):** cree un libro nuevo, renombre hojas a `SISTEMA` y `BASE DE DATOS`, abra el editor VBA (Alt+F11) → *Archivo → Importar archivo…* y cargue `vba/modDirectorio.bas`; pegue `vba/shSistema.cls` en el módulo de la hoja SISTEMA y `vba/ThisWorkbook.cls` en *ThisWorkbook*. Luego asigne cada macro a su botón (clic derecho → *Asignar macro*): `AgregarProveedor`, `EditarProveedor`, `EliminarProveedor`, `BuscarProveedor`, `OrdenarProveedores`, `LimpiarPantalla`.
- **Regenerar el `.xlsm`** (por si cambia el código): `python3 build/build_xlsm.py` (requiere `xlsxwriter`).

---

## 4. Arquitectura (resumen técnico)

- `modDirectorio`: toda la lógica. Cada operación sigue el ciclo *leer tabla → validar → modificar en memoria → reescribir compactada → guardar → repintar la vista*, por lo que la base nunca queda con huecos ni estados intermedios.
- Selección de registro: `shSistema` captura `Worksheet_SelectionChange` sobre la lista de resultados y guarda el índice del registro en `B11`; el resaltado turquesa es un formato condicional (sin código).
- Búsqueda y duplicados usan una normalización común (`Normalizar`: minúsculas, sin acentos, espacios simples).
- Los botones son formas con macro asignada, no controles ActiveX (más ligeros y sin problemas de versión).
- Pruebas: `python3 build/test_macros_libreoffice.py` ejecuta 30 comprobaciones de las macros en LibreOffice headless.
