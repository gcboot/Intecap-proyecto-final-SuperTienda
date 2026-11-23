from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("products", "0001_initial"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.RunSQL(
                    sql='ALTER TABLE "products_product" DROP COLUMN IF EXISTS "lost_sale_attempts";',
                    reverse_sql=migrations.RunSQL.noop,
                ),
            ],
            state_operations=[
                migrations.AddField(
                    model_name="product",
                    name="lost_sale_attempts",
                    field=models.PositiveIntegerField(default=0, verbose_name="Intentos de venta perdida"),
                ),
                migrations.RemoveField(
                    model_name="product",
                    name="lost_sale_attempts",
                ),
            ],
        ),
    ]
