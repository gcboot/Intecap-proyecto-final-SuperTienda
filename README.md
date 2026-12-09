# Super Tienda — Sistema de Registro de Ventas e Inventario

Aplicación web desarrollada en **Django** y **PostgreSQL** para la gestión comercial de **Super Tienda**: catálogo público de productos, reseñas y comentarios de clientes, administración de cartera de clientes y vendedores, registro transaccional de ventas, control de productos agotados (ventas perdidas) y generación de informes en PDF.

* **URL de producción:** `https://intecap-super-tienda.vmcunp.blog`

---

## Módulos Principales

* **Sitio Público (sin inicio de sesión):**
  * Página principal con accesos directos mediante botones a todas las secciones.
  * Catálogo público de productos con imagen, presentación, precio en Quetzales (`Q`) y disponibilidad.
  * Listado de comentarios recibidos con calificación promedio y formulario público para enviar comentarios (nombre opcional).
* **Panel Administrativo (Django Admin con tema personalizable):**
  * **Personas (`apps.people`):** Clientes y Vendedores con validación de DPI único de 13 dígitos.
  * **Inventario (`apps.products`):** Productos con código único, marca, presentación, costos, precios en `Q`, existencias e imagen.
  * **Procedimientos (`apps.sales`):**
    * Ventas y detalles de venta con autocompletado del precio actual (editable si varía), descuento atómico de stock, subtotales y totales en Quetzales (`Q`).
    * Control de **Productos agotados**: permite incluir artículos sin stock al registrar un pedido, avisa al usuario, los muestra en la **Factura PDF del cliente en cantidad `0` y cobro `Q 0.00`** sin sumarlos al total, y registra unidades, precio unitario y monto perdido para análisis mensual.
  * **Seguridad RBAC (`setup_roles`):** Grupos **Supervisores** (CRUD total y temas visuales) y **Vendedores** (permisos delimitados por modelo + generación de PDFs).
  * **Integridad Referencial (`PROTECT`):** Impide eliminar cualquier registro relacionado con ventas o detalles.
  * **Reportes PDF (ReportLab):**
    * Factura individual por venta (botón directo).
    * Informe consolidado de ventas seleccionadas (acción masiva).
    * Informe mensual de productos agotados y ventas perdidas (botón directo y acción masiva).

---

## Documentación Técnica

1. [Requerimientos Funcionales](docs/01_requerimientos_funcionales.md)
2. [Especificaciones Técnicas](docs/02_especificaciones_tecnicas.md)
3. [Diagrama de Entidad-Relación](docs/03_diagrama_entidad_relacion.md)
4. [Guía Rápida de Uso](docs/04_guia_rapida_uso.md)

---

## Despliegue en Producción (Docker + Nginx Balanceador + VPS)

```bash
cp .env.example .env
# Configurar una base exclusiva, credenciales de PostgreSQL y DJANGO_SECRET_KEY

docker compose -p supertienda up -d --build --scale web=1
```

El servicio `balancer` expone la aplicación en `http://127.0.0.1:8000` y usa el alias `supertienda-proxy` en la red Docker externa `infraestructura-net`. Esto permite integrarlo con un Nginx principal en Docker sin publicar otro puerto web ni colisionar con nombres de servicios existentes. Crea el registro DNS A del dominio hacia la IP pública de la VPS y configura TLS en el proxy después de que el DNS resuelva.

## Desarrollo Local y Pruebas

```bash
.venv/bin/python manage.py migrate
.venv/bin/python manage.py setup_roles
.venv/bin/python manage.py setup_admin_theme
.venv/bin/python manage.py test
.venv/bin/python manage.py runserver
```
