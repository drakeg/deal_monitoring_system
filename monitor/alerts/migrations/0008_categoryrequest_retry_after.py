from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('alerts', '0007_category_request')]
    operations = [migrations.AddField(model_name='categoryrequest', name='retry_after', field=models.DateTimeField(null=True, blank=True))]
