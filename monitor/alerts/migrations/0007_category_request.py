from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("alerts", "0006_price_observation")]
    operations = [migrations.CreateModel(name="CategoryRequest", fields=[
        ("source_key", models.CharField(max_length=64, primary_key=True, serialize=False)),
        ("attempted_at", models.DateTimeField()),
    ])]
