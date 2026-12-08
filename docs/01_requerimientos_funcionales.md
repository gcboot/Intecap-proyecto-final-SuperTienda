# Requerimientos Funcionales — Supertienda

## 1. Gestión de Inventario (Productos)
* **RF-01:** El sistema permite registrar, consultar, actualizar y desactivar productos con código único, nombre, marca, presentación, costo de compra, precio de venta, existencias (stock), estado disponible/activo e imagen.
* **RF-02:** El sistema impide la eliminación de cualquier producto que esté relacionado con algún detalle de venta o registro de producto agotado (`PROTECT`).

## 2. Gestión de Personas (Clientes y Vendedores)
* **RF-03:** El sistema permite gestionar la cartera de clientes registrando DPI único de exactamente 13 dígitos numéricos, nombres, apellidos, teléfonos, email, dirección y estado activo.
* **RF-04:** El sistema permite gestionar la cartera de vendedores con los mismos atributos de identificación y contacto (DPI único de 13 dígitos, nombres, apellidos, teléfonos, email, dirección y estado activo).
* **RF-05:** El sistema impide la eliminación de cualquier cliente o vendedor que tenga ventas o registros relacionados (`PROTECT`).

## 3. Procedimientos de Ventas y Control de Productos Agotados
* **RF-06:** El sistema permite registrar ventas indicando fecha y hora, vendedor y cliente, junto con uno o más detalles de venta (producto, cantidad y precio actual).
* **RF-07:** Al seleccionar un producto en el detalle de venta, el sistema autocompleta el campo de precio actual con el precio de venta vigente del producto, permitiendo editarlo si la venta requiere una variación de precio, y descuenta el inventario de forma atómica.
* **RF-08:** El sistema calcula y muestra el subtotal por cada detalle de venta (`cantidad × precio actual`) y el total por cada venta en Quetzales (`Q`).
* **RF-09:** El sistema impide la eliminación de una venta si posee detalles o registros asociados, así como de cualquier registro con dependencias activas (`PROTECT`).
* **RF-10:** El sistema permite seleccionar cualquier producto activo al registrar un pedido aun cuando su stock sea `0` o parcial; al guardar la venta, notifica al usuario que el producto está agotado, factura únicamente las unidades disponibles y registra internamente las unidades faltantes junto con su precio unitario y monto de venta perdida (`unidades × precio`) en el módulo **Productos agotados** (sin cobrarlos al cliente).

## 4. Roles, Permisos y Seguridad Administrativa
* **RF-11:** El rol **Supervisores** puede crear, ver, editar y eliminar todos los registros del sitio administrativo (respetando la integridad referencial `PROTECT`) y personalizar los temas visuales.
* **RF-12:** El rol **Vendedores** tiene únicamente los siguientes permisos:
  * Ver y crear ventas (sin editar ni eliminar).
  * Ver, crear y editar detalles de ventas (sin eliminar).
  * Ver, crear y editar clientes (sin eliminar).
  * Ver vendedores (sin crear, editar ni eliminar).
  * Ver comentarios (sin crear, editar ni eliminar).
* **RF-13:** Tanto **Supervisores** como **Vendedores** pueden generar documentos PDF de facturas individuales e informes consolidados de ventas seleccionadas.

## 5. Generación de Informes PDF
* **RF-14:** El sitio administrativo incluye un botón directo en cada venta para generar su factura en PDF con datos del cliente, vendedor, fecha y hora, tabla de productos (cantidad, precio unitario, subtotal) y total en Quetzales (`Q`). Si el pedido incluyó productos agotados, estos se muestran en la factura etiquetados como **AGOTADO** con cantidad `0` y cobro `Q 0.00` para informar al cliente sin sumarlos al total.
* **RF-15:** El sitio administrativo ofrece una acción masiva para generar un informe PDF consolidado de todas las ventas seleccionadas con su gran total en Quetzales (`Q`).
* **RF-16:** El módulo **Productos agotados** ofrece un botón directo y una acción masiva para generar un **Informe PDF mensual de ventas perdidas**, agrupado por mes y por producto, detallando unidades solicitadas, precio unitario (`Q`), monto perdido (`Q`) y participación porcentual mensual.

## 6. Personalización Visual del Sitio Administrativo
* **RF-17:** Los supervisores pueden personalizar desde el panel administrativo los títulos del sitio, títulos de las páginas y la paleta de colores de las plantillas del Admin.

## 7. Páginas Públicas y Navegación
* **RF-18:** El sistema expone páginas públicas accesibles sin iniciar sesión: página principal con información relevante y enlaces a las demás secciones y al panel administrativo, catálogo de productos, listado de comentarios recibidos y formulario para enviar comentarios (con nombre opcional, fecha automática y calificación de 1 a 5 estrellas).
* **RF-19:** Toda la navegación del sistema (sitio público y panel administrativo) funciona mediante enlaces y botones, sin requerir escribir URLs manualmente.
