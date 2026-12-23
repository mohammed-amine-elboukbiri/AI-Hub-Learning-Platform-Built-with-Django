from django.db import migrations


def create_columns(apps, schema_editor):
    """Create the columns of the files imported before DatasetColumn existed."""
    UploadedFile = apps.get_model('core', 'UploadedFile')
    DatasetColumn = apps.get_model('core', 'DatasetColumn')
    for f in UploadedFile.objects.filter(dataset_columns=None):
        DatasetColumn.objects.bulk_create(
            DatasetColumn(file=f, position=i, name=name[:255], dtype=dtype)
            for i, (name, dtype) in enumerate((f.column_info or {}).items(), 1))


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0004_comptes_et_colonnes'),
    ]

    operations = [
        migrations.RunPython(create_columns, migrations.RunPython.noop),
    ]
