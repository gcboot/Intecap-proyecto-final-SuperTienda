# Diagrama de Entidad-Relación — Supertienda

## Justificación de la Nomenclatura Elegida
Se eligió la **notación Crow's Foot (Pata de Gallo)** por las siguientes razones técnicas:
1. **Legibilidad inmediata de cardinalidad y opcionalidad:** Permite distinguir visualmente relaciones `1:N` obligatorias (`||--o{`) frente a opcionales (`|o--o{`) de un solo vistazo.
2. **Alineación directa con bases de datos relacionales (PostgreSQL) y Django ORM:** Cada entidad se traduce 1 a 1 a una tabla con llaves primarias (`PK`), llaves foráneas (`FK`) y restricciones de unicidad (`UK`).
3. **Estándar industrial en documentación técnica moderna:** Es la notación nativa en herramientas de ingeniería de software y diagramado versionable en texto plano (Mermaid), evitando desactualizaciones respecto al código.

## Diagrama Entidad-Relación (Crow's Foot)

```mermaid
erDiagram
    CUSTOMER ||--o{ SALE : "realiza (PROTECT)"
    SELLER ||--o{ SALE : "atiende (PROTECT)"
    SALE ||--o{ SALE_DETAIL : "contiene (PROTECT)"
    PRODUCT ||--o{ SALE_DETAIL : "se vende en (PROTECT)"

    PRODUCT ||--o{ OUT_OF_STOCK_ATTEMPT : "registra agotado (PROTECT)"
    SALE |o--o{ OUT_OF_STOCK_ATTEMPT : "incluye en Q 0.00 (PROTECT)"
    SELLER |o--o{ OUT_OF_STOCK_ATTEMPT : "atiende (PROTECT)"
    CUSTOMER |o--o{ OUT_OF_STOCK_ATTEMPT : "solicita (PROTECT)"

    AUTH_USER |o--o{ PRODUCT : "crea (SET_NULL)"
    AUTH_USER |o--o{ OUT_OF_STOCK_ATTEMPT : "registra (SET_NULL)"

    CUSTOMER {
        bigint id PK
        varchar_13 dpi UK "13 dígitos numéricos"
        varchar_100 first_name
        varchar_100 last_name
        varchar_100 phones
        varchar_254 email
        text address
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }

    SELLER {
        bigint id PK
        varchar_13 dpi UK "13 dígitos numéricos"
        varchar_100 first_name
        varchar_100 last_name
        varchar_100 phones
        varchar_254 email
        text address
        boolean is_active
        timestamp created_at
        timestamp updated_at
    }

    PRODUCT {
        bigint id PK
        varchar_20 code UK
        varchar_100 name
        varchar_100 brand
        varchar_100 presentation
        decimal_10_2 purchase_cost
        decimal_10_2 sale_price
        integer stock
        boolean available
        varchar_100 image
        bigint created_by_id FK
        timestamp created_at
        timestamp updated_at
    }

    SALE {
        bigint id PK
        timestamp date_time
        bigint seller_id FK "PROTECT"
        bigint customer_id FK "PROTECT"
        timestamp created_at
        timestamp updated_at
    }

    SALE_DETAIL {
        bigint id PK
        bigint sale_id FK "PROTECT"
        bigint product_id FK "PROTECT"
        integer quantity "CHECK >= 1"
        decimal_10_2 unit_price "CHECK >= 0"
        timestamp created_at
        timestamp updated_at
    }

    OUT_OF_STOCK_ATTEMPT {
        bigint id PK
        bigint sale_id FK "Nullable, PROTECT"
        bigint product_id FK "PROTECT"
        bigint seller_id FK "Nullable, PROTECT"
        bigint customer_id FK "Nullable, PROTECT"
        integer requested_quantity "CHECK >= 1"
        integer available_stock
        decimal_10_2 unit_price "CHECK >= 0"
        decimal_12_2 lost_amount "CHECK >= 0"
        bigint attempted_by_id FK "Nullable, SET_NULL"
        timestamp attempted_at
    }

    COMMENT {
        bigint id PK
        varchar_100 author_name "Opcional"
        smallint rating "1..5"
        text content
        timestamp created_at
    }

    AUTH_USER {
        bigint id PK
        varchar_150 username UK
        boolean is_staff
        boolean is_superuser
    }
```

## Notas de Integridad Referencial
* **Protección contra borrado (`on_delete=models.PROTECT`):** Aplicada en todas las relaciones de negocio (`SALE.customer_id`, `SALE.seller_id`, `SALE_DETAIL.sale_id`, `SALE_DETAIL.product_id`, y las referencias de negocio en `OUT_OF_STOCK_ATTEMPT`). Ningún registro relacionado puede ser eliminado.
* **Separación de responsabilidades:** Los productos agotados y ventas perdidas (unidades solicitadas, precio unitario y monto perdido) se almacenan en `OUT_OF_STOCK_ATTEMPT` dentro de la app `Procedimientos` (`apps.sales`) y **no** como un campo en `PRODUCT`, preservando la normalización, el análisis mensual y su inclusión informativa en `Q 0.00` en la factura de cada venta.
