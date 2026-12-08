# Especificaciones Técnicas — Supertienda

*(Corresponde al Inciso 3 del caso de estudio)*

## 3.1. Lenguaje de Programación
* **Python 3.13 / 3.14** con tipado estático (`type hints`) y principios de Clean Code.

## 3.2. Marco de Trabajo (Framework)
* **Django 6.1.3** bajo una arquitectura **MVT (Model-View-Template) extendida con Capa de Servicios (`services.py`), Selectores (`selectors.py`) y Estrategias de Reportes (`reports.py`)**.
* Interfaz pública estilizada con **Tailwind CSS v4** y formularios con **django-crispy-forms**.
* Interfaz interna gestionada mediante **Django Admin** con control de acceso basado en roles (RBAC) y mixins de protección contra borrado referencial.

## 3.3. Gestor de Base de Datos
* **PostgreSQL 16** (conector `psycopg2-binary`), utilizando:
  * Integridad referencial estricta (`ON DELETE RESTRICT / PROTECT` desde Django).
  * Restricciones de dominio (`CheckConstraint` en cantidades y precios, `UNIQUE` en códigos y DPIs).
  * Índices compuestos para consultas analíticas y listados sin problema N+1 (`select_related`, `prefetch_related`, `annotate`).
  * Transacciones atómicas (`@transaction.atomic`) y bloqueo pesimista (`select_for_update`) para el control concurrente de inventario.

## 3.4. Módulos Agregados (No Nativos)
| Paquete | Versión | Propósito |
| :--- | :--- | :--- |
| `psycopg2-binary` | `2.9.13` | Adaptador de alto rendimiento para PostgreSQL. |
| `pillow` | `13.0.0` | Procesamiento y almacenamiento de imágenes de productos (`ImageField`). |
| `reportlab` | `5.1.3` | Generación programática de facturas individuales e informes PDF consolidados en Python puro. |
| `django-admin-interface` | `0.33.1` | Personalización dinámica de títulos, encabezados y paleta de colores del Django Admin (Inciso 10). |
| `django-colorfield` | `0.14.0` | Selector visual de colores requerido por `django-admin-interface`. |
| `django-crispy-forms` | `2.7` | Renderizado estructurado y reutilizable de formularios Django. |
| `crispy-tailwind` | `1.0.3` | Paquete de plantillas Tailwind CSS para Crispy Forms. |
| `dotenv` | `0.9.9` | Carga segura de variables de entorno desde `.env`. |
| `gunicorn` | `27.0.1` | Servidor WSGI de producción multiproceso. |
| `whitenoise` | `6.12.0` | Servicio eficiente de archivos estáticos comprimidos directamente desde el contenedor WSGI. |

## 3.5. Plataforma o Infraestructura de Despliegue
* **VPS con Nginx principal + Contenedores Docker (`Dockerfile` + `docker-compose.yml`) sin contenedor de base de datos:**
  * **Nginx principal de la VPS (`intecap-super-tienda.vmcunp.blog`):** Terminación TLS/SSL (Let's Encrypt) y proxy inverso hacia `http://127.0.0.1:8000`.
  * **Servicio `nginx` (contenedor separado `nginx:1.27-alpine`):** Balancea la carga dinámicamente entre las réplicas del servicio `web` y sirve `/static/` y `/media/` directamente desde volúmenes compartidos (`:ro`), publicado únicamente en `127.0.0.1:8000` para evitar conflictos con los puertos `80`/`443` de la VPS.
  * **Servicio `web` (`python:3.13-slim` + Gunicorn):** Ejecuta `entrypoint.sh` (verificación de PostgreSQL externo, migraciones, `setup_roles`, `setup_admin_theme`, `collectstatic`) y corre Gunicorn escalable horizontalmente (`--scale web=2`).
  * **Base de datos PostgreSQL externa:** Gestionada fuera del contenedor (en el host de la VPS o servidor dedicado), conectada de forma segura mediante variables de entorno (`.env`).
  * **Justificación:** Permite aislar y escalar la aplicación de forma independiente, equilibrar carga con Nginx separado y reutilizar el Nginx y PostgreSQL existentes en la VPS sin duplicar infraestructura.
