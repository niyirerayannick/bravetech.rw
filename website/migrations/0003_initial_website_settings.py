from django.db import migrations


def create_default_settings(apps, schema_editor):
    WebsiteSettings = apps.get_model('website', 'WebsiteSettings')
    WebsiteSettings.objects.using(schema_editor.connection.alias).get_or_create(pk=1)


class Migration(migrations.Migration):
    dependencies = [('website', '0002_websitecacheentry_websitesettings')]
    operations = [migrations.RunPython(create_default_settings, migrations.RunPython.noop)]
