# Guía Rápida de Uso — Supertienda

## 1. Puesta en Marcha

### Opción A: Producción en VPS (Docker + Nginx Balanceador + Nginx Principal)
1. **DNS:** Crear un registro `A` para `intecap-super-tienda.vmcunp.blog` apuntando a la IP del servidor VPS.
2. **Variables de entorno:** Copiar `.env.example` a `.env` y configurar las credenciales del servidor PostgreSQL externo (`DATABASE_HOST`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`) y `DJANGO_SECRET_KEY`.
   * *Nota:* Si PostgreSQL se ejecuta en el mismo host de la VPS, verificar que `listen_addresses` y `pg_hba.conf` permitan conexiones desde la subred de Docker.
3. **Levantar los contenedores (con Nginx balanceador en `http://localhost:8000`):**
   ```bash
   docker compose up --build -d --scale web=2
   ```
4. **Configurar el Nginx principal del servidor:**
   ```bash
   sudo cp deploy/nginx/intecap-super-tienda.vmcunp.blog.conf /etc/nginx/sites-available/
   sudo ln -s /etc/nginx/sites-available/intecap-super-tienda.vmcunp.blog.conf /etc/nginx/sites-enabled/
   sudo nginx -t && sudo systemctl reload nginx
   ```
5. **Activar HTTPS con Let's Encrypt:**
   ```bash
   sudo certbot --nginx -d intecap-super-tienda.vmcunp.blog
   ```
   Luego cambiar `DJANGO_SECURE_COOKIES=True` en `.env` y reiniciar con `docker compose up -d`.
6. **Crear superusuario inicial (si aún no existe en la BD externa):**
   ```bash
   docker compose exec web python manage.py createsuperuser
   ```
7. Abrir `https://intecap-super-tienda.vmcunp.blog/` (o internamente en la VPS `http://localhost:8000`).

### Opción B: Entorno Local (`.venv` + PostgreSQL)
```bash
.venv/bin/python manage.py migrate
.venv/bin/python manage.py setup_roles
.venv/bin/python manage.py setup_admin_theme
.venv/bin/python manage.py runserver
```

---

## 2. Mapa de Navegación (100% por Botones y Enlaces)

```mermaid
flowchart LR
    Home["Página Principal (/)"] --> Catalog["Catálogo de Productos"]
    Home --> Comments["Comentarios Recibidos"]
    Home --> NewComment["Enviar Comentario"]
    Home --> Admin["Acceso Administrativo (/admin/)"]

    Admin --> People["Personas: Clientes y Vendedores"]
    Admin --> Inventory["Inventario: Productos"]
    Admin --> Sales["Procedimientos: Ventas, Detalles y Productos Agotados"]
    Admin --> CommentsAdm["Comentarios"]
    Admin --> Theme["Admin Interface: Temas Visuales"]

    Sales --> InvoicePDF["Botón: Factura PDF (Individual)"]
    Sales --> BulkPDF["Acción: Informe PDF de Ventas Seleccionadas"]
    Sales --> MonthlyOOSPDF["Botón / Acción: Informe PDF de Agotados por Mes"]
```

---

## 3. Uso del Sitio Público (Sin Iniciar Sesión)
1. **Página principal:** Presenta información de horarios, garantía y botones directos hacia el catálogo, comentarios, formulario de comentarios y enlace discreto de **Acceso administrativo** en el pie de página.
2. **Catálogo de productos:** Muestra cada producto con imagen, código, marca, presentación, precio en Quetzales (`Q`) y estado de disponibilidad.
3. **Comentarios recibidos y envío de comentarios:** Permite consultar el promedio de calificaciones y enviar un nuevo comentario (el nombre es opcional; si se deja vacío aparece como *Anónimo*).

---

## 4. Uso del Sitio Administrativo por Rol

### Credenciales para Evaluación

| Rol | Usuario | Contraseña |
| :--- | :--- | :--- |
| Supervisor | `ingsup` | `Ventas1234@` |
| Vendedor | `vendedor` | `Ventas1234@` |

### Configuración de Usuarios
1. Ingrese al panel administrativo mediante el enlace **Acceso administrativo** y autentíquese como administrador/supervisor.
2. Vaya a **Autenticación y autorización -> Usuarios** y asigne al usuario:
   * Marca **Estado de staff** (`is_staff = True`).
   * Grupo **Supervisores** o grupo **Vendedores** (creados automáticamente por `setup_roles`).

### Flujo de Registro de Ventas y Control de Productos Agotados
1. Ingrese a **Procedimientos -> Ventas** y haga clic en **Añadir venta**.
2. Seleccione **Fecha y hora**, **Vendedor** y **Cliente**.
3. En la sección inferior **Detalles de ventas**, al seleccionar el **Producto** el campo **Precio actual** se completa automáticamente con el precio vigente del producto, pudiendo modificarlo si la venta varía.
4. **Si el producto tiene existencias suficientes:**
   * Al pulsar **Guardar**, se crea la venta, se descuentan las unidades del stock y se calculan automáticamente los **Subtotales** y el **Total en Quetzales (Q)**.
5. **Si el producto está agotado (`stock = 0`) o solo hay stock parcial:**
   * El formulario **sí permite seleccionar el producto**; al pulsar **Guardar**, el sistema avisa claramente que el producto está agotado, factura únicamente las unidades disponibles y **no cobra** las unidades agotadas.
   * En la **Factura PDF del cliente**, el producto agotado aparece listado dentro de la tabla con etiqueta **AGOTADO**, cantidad **`0`**, precio **`Q 0.00`** y subtotal **`Q 0.00`** para que el cliente sepa que sí se tomó en cuenta en su pedido y no se le cobró.
   * Internamente, las unidades faltantes con su precio unitario y monto perdido (`unidades × precio`) quedan registradas en **Procedimientos -> Productos agotados** para el análisis mensual.

### Informe PDF Mensual de Productos Agotados y Ventas Perdidas
* Ingrese a **Procedimientos -> Productos agotados**.
* Puede filtrar por año/mes en la barra superior o seleccionar registros específicos, y luego:
  * Presionar el botón superior **Informe PDF de agotados por mes** (genera el reporte agrupado por mes con resumen comparativo de unidades, monto perdido y `%`, más el desglose por producto con **Unidades**, **Precio Unit. (Q)** y **Venta perdida (Q)**), o
  * Elegir la acción masiva **"Generar informe PDF mensual de ventas perdidas (seleccionados)"** y presionar **Ir**.

### Generación de Informes PDF (Supervisores y Vendedores)
* **Factura individual de una venta:** En el listado de **Ventas**, presione el botón **Factura PDF** en la fila de la venta deseada (o dentro del detalle de la venta).
* **Informe consolidado de varias ventas:** En el listado de **Ventas**, marque las casillas de las ventas requeridas, elija la acción **"Generar informe PDF de las ventas seleccionadas"** y presione **Ir**.

### Personalización de Temas Visuales (Solo Supervisores)
1. Ingrese a **Admin Interface -> Themes -> Super Tienda**.
2. Modifique el **Título**, colores del encabezado, módulos y botones de guardado/eliminación.
3. Presione **Guardar** para aplicar los cambios visualmente en todo el panel administrativo.

### Regla de Integridad Referencial
Si intenta eliminar un **Cliente**, **Vendedor**, **Producto** o **Venta** que tenga registros asociados, el sistema bloqueará la eliminación automáticamente (`PROTECT`) y mostrará un aviso explicativo sin pérdida de datos.

---

## 5. Capturas de Pantalla de Referencia



| Sección | Archivo sugerido |
| :--- | :--- |
| Página principal pública | ![Página principal pública](img/01_inicio.png) |
| Catálogo público de productos | ![Catálogo público de productos](img/02_catalogo_productos.png) |
| Listado y formulario de comentarios | ![Listado y formulario de comentarios](img/03_comentarios.png) |
| Panel administrativo (tema personalizado) | ![Panel administrativo](img/04_admin_panel.png) |
| Registro de venta con producto agotado | ![Registro de venta con producto agotado](img/05_registro_venta.png) |
| Factura PDF individual (incluyendo agotado en Q 0.00) | ![Factura PDF individual](img/06_factura_pdf.png) |
| Informe PDF de ventas seleccionadas | ![Informe PDF de ventas seleccionadas](img/07_ventas_seleccionadas_pdf.png) |
| Informe PDF mensual de productos agotados | ![Informe PDF mensual de productos agotados](img/08_agotados_mensual_pdf.png) |
