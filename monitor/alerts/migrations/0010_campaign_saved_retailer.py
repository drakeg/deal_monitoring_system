from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [('alerts', '0009_retailer')]
    operations = [migrations.AddField(model_name='campaign', name='saved_retailer', field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='alerts.retailer'))]
