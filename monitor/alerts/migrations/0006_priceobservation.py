from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [("alerts", "0005_scan_status")]
    operations = [
        migrations.CreateModel(name="PriceObservation", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("price", models.DecimalField(max_digits=12, decimal_places=2)),
            ("reference_price", models.DecimalField(max_digits=12, decimal_places=2)),
            ("observed_at", models.DateTimeField()),
            ("source", models.CharField(max_length=20)),
            ("deal", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="observations", to="alerts.deal")),
        ], options={"ordering": ["-observed_at", "-pk"]}),
    ]
