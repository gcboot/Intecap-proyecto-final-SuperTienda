# Caso: Registro de ventas para Supertienda

La tienda y abarrotería **"Supertienda"** le contrata para elaborar una aplicación que les permita a los vendedores y a los supervisores contar con registros para: cartera de clientes y vendedores, catálogo de productos, registro de ventas y generación de informes PDF tipo facturas para cada venta. Por lo tanto, se le solicita:

1. **Considerar los registros manejados en los procedimientos de ventas:**
   * **1.1. Productos:** Código, Nombre, Marca, Presentación, Costo de compra, Precio de venta, Activo, Imagen.
   * **1.2. Clientes:** DPI (número de 13 dígitos), Nombres, Apellidos, Teléfonos, Email, Dirección, Activo.
   * **1.3. Vendedores:** DPI (número de 13 dígitos), Nombres, Apellidos, Teléfonos, Email, Dirección, Activo.
   * **1.4. Ventas:** Fecha y hora, Vendedor, Cliente.
   * **1.5. Detalle de venta:** Venta, Productos (muchos), Cantidad y Precio actual.
   * **1.6. Comentarios:** Fecha, Nombre (Opcional), Contenido.

2. **Elaborar un documento que contenga requerimientos funcionales**, en donde plasme en oraciones resumidas lo que el cliente requiere de la aplicación a desarrollar.

3. **Elaborar un documento que contenga las especificaciones técnicas de la aplicación**, como:
   * **3.1.** Lenguaje de programación
   * **3.2.** Marco de trabajo
   * **3.3.** Gestor de base de datos
   * **3.4.** Módulos agregados (no nativos)
   * **3.5.** Plataforma o infraestructura de despliegue

4. **Elaborar un Diagrama de Entidad-Relación** que muestre las entidades con sus atributos y las relaciones entre las entidades. Usar la nomenclatura (estilo) de su preferencia, pero, justificar su elección.

5. **Trasladar las entidades con sus atributos y relaciones a modelos de Django**, usando gestor de base de datos PostgreSQL, considerando la separación en estas Django Apps sugeridas:
   * **5.1. Personas**
     * **5.1.1.** Clientes
     * **5.1.2.** Vendedores
   * **5.2. Inventario**
     * **5.2.1.** Productos
   * **5.3. Procedimientos**
     * **5.3.1.** Ventas
     * **5.3.2.** Detalles de ventas

   > **IMPORTANTE:** No se debe permitir la eliminación de **NINGÚN** registro que esté relacionado con otro actualmente. Por ejemplo: no se debe permitir la eliminación de un cliente, vendedor o producto, que aparezca en alguna venta o detalle de venta.

6. **Registrar las Django Apps en el sitio administrativo (Django Admin)**, para que el personal o staff de la tienda pueda gestionar los registros, según su rol:
   * **6.1. Supervisores pueden:**
     * **6.1.1.** Crear, ver, editar y eliminar todos los registros.
   * **6.2. Vendedores pueden:**
     * **6.2.1.** Ver y crear, pero, no editar ni eliminar ventas.
     * **6.2.2.** Ver, crear y editar, pero, no eliminar detalles de ventas.
     * **6.2.3.** Ver, crear y editar, pero, no eliminar clientes.
     * **6.2.4.** Ver, pero, no crear, editar ni eliminar vendedores.
     * **6.2.5.** Ver, pero, no crear, editar ni eliminar comentarios.
   * **6.3.** Tanto los supervisores como los vendedores deben poder generar documentos PDF tipo factura.

7. **Mostrar en la lista de ventas el total por cada venta (en Quetzales)**, así como el subtotal en cada detalle de venta (cantidad multiplicada por precio unitario).

8. **Agregar funcionalidad al sitio administrativo para que se pueda generar informe en documento PDF de cada venta (tipo factura)** que incluya los datos del cliente, vendedor, fecha y hora, así como una tabla con el detalle de venta asociado, que incluya: producto, cantidad, precio unitario, subtotal por producto y total por toda la venta.

9. **Agregar funcionalidad al sitio administrativo para generar informe en documento PDF de todas las ventas seleccionadas.**

10. **Agregar funcionalidad al sitio administrativo para personalizar los temas visuales** por medio de títulos del sitio, de las páginas y colores de las plantillas.

11. **Implementar estas páginas públicas** (accesibles sin iniciar sesión en el sitio administrativo):
    * **11.1.** Página principal con información relevante al público y enlaces al sitio administrativo y a las demás páginas.
    * **11.2.** Listado de comentarios recibidos.
    * **11.3.** Formulario para enviar comentarios.
    * **11.4.** Catálogo de productos.

12. **Desplegar la aplicación web en el entorno o infraestructura de su elección**, justificado en el inciso 3.5.

13. **Elaborar una guía rápida (ilustrada) para uso de la aplicación.**

> **IMPORTANTE:** Toda la aplicación web debe funcionar por medio de enlaces en forma de botones, y **NO** debe usarse obligatoriamente escribiendo ninguna URL manualmente.

Presentar su aplicación web funcional por el medio y forma que se le requiera.