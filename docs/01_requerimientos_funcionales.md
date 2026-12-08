# Requerimientos Funcionales — Supertienda

*(Corresponde al Inciso 2 del caso de estudio)*

## 1. Gestión de Inventario (Productos)
* **RF-01:** El sistema debe permitir registrar, consultar, actualizar y desactivar productos con código único, nombre, marca, presentación, costo de compra, precio de venta, existencias (stock), estado activo/disponible e imagen.
* **RF-02:** El sistema debe impedir la eliminación de cualquier producto que aparezca en al menos un detalle de venta o intento de producto agotado registrado.

## 2. Gestión de Personas (Clientes y Vendedores)
* **RF-03:** El sistema debe permitir gestionar la cartera de clientes registrando DPI único de exactamente 13 dígitos numéricos, nombres, apellidos, teléfonos, email, dirección y estado activo.
* **RF-04:** El sistema debe permitir gestionar la cartera de vendedores con los mismos datos de identificación y contacto (DPI único de 13 dígitos, nombres, apellidos, teléfonos, email, dirección y estado activo).
* **RF-05:** El sistema debe impedir la eliminación de cualquier cliente o vendedor que tenga ventas o registros relacionados.

## 3. Procedimientos de Ventas y Control de Agotados
* **RF-06:** El sistema debe permitir registrar ventas indicando fecha y hora, vendedor y cliente, junto con uno o más detalles de venta (producto, cantidad y precio actual).
* **RF-07:** Si el precio actual se omite en un detalle de venta, el sistema debe tomar automáticamente el precio de venta vigente del producto y descontar el inventario de forma atómica.
* **RF-08:** El sistema debe calcular y mostrar el subtotal por cada detalle de venta (`cantidad × precio actual`) y el total por cada venta en Quetzales (`Q`).
* **RF-09:** El sistema debe impedir la eliminación de una venta si posee detalles asociados, así como de cualquier registro con dependencias activas (`PROTECT`).
* **RF-10:** El sistema debe permitir seleccionar cualquier producto activo en el detalle del pedido aun cuando su stock sea `0`; al intentar enviar/guardar el pedido, debe informar al usuario que el producto está agotado y registrar automáticamente el intento en el módulo de procedimientos (`Intentos de productos agotados`) para conocer cuántos intentos de compra acumula cada producto.

## 4. Roles, Permisos y Seguridad Administrativa
* **RF-11:** El rol **Supervisores** debe poder crear, ver, editar y eliminar todos los registros del sitio administrativo (respetando la protección referencial) y personalizar los temas visuales.
* **RF-12:** El rol **Vendedores** debe poder únicamente:
  * Ver y crear ventas (sin editar ni eliminar).
  * Ver, crear y editar detalles de ventas (sin eliminar).
  * Ver, crear y editar clientes (sin eliminar).
  * Ver vendedores (sin crear, editar ni eliminar).
  * Ver comentarios (sin crear, editar ni eliminar).
* **RF-13:** Tanto **Supervisores** como **Vendedores** deben poder generar informes PDF de facturas individuales y de ventas seleccionadas.

## 5. Generación de Informes PDF
* **RF-14:** El sitio administrativo debe ofrecer un botón directo en cada venta para generar su factura en PDF con datos del cliente, vendedor, fecha y hora, tabla de productos (cantidad, precio unitario, subtotal) y total de la venta en Quetzales.
* **RF-15:** El sitio administrativo debe ofrecer una acción masiva para generar un informe PDF consolidado de todas las ventas seleccionadas con su gran total en Quetzales.

## 6. Personalización Visual del Sitio Administrativo
* **RF-16:** Los supervisores deben poder personalizar desde el panel administrativo los títulos del sitio, títulos de páginas y la paleta de colores de las plantillas del Admin.

## 7. Páginas Públicas y Navegación
* **RF-17:** El sistema debe exponer páginas públicas accesibles sin iniciar sesión: página principal con enlaces al panel administrativo y demás secciones, catálogo de productos, listado de comentarios recibidos y formulario para enviar comentarios (con nombre opcional, fecha automática y calificación).
* **RF-18:** Toda la navegación del sistema (sitio público y panel administrativo) debe operar mediante enlaces y botones, sin requerir que el usuario escriba URLs manualmente.
