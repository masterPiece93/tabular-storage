import uuid
from django.db import migrations, models


def assign_upload_ids(apps, schema_editor):
    """Give every existing FileUpload a unique UUID."""
    FileUpload = apps.get_model('core', 'FileUpload')
    for obj in FileUpload.objects.all():
        obj.upload_id = uuid.uuid4()
        obj.save(update_fields=['upload_id'])


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0001_initial'),
    ]

    operations = [
        # Step 1: add column without UNIQUE so existing rows can be populated
        migrations.AddField(
            model_name='fileupload',
            name='upload_id',
            field=models.UUIDField(default=uuid.uuid4, editable=False, null=True),
        ),
        # Step 2: backfill unique UUIDs for existing rows
        migrations.RunPython(assign_upload_ids, migrations.RunPython.noop),
        # Step 3: now enforce UNIQUE + NOT NULL + index
        migrations.AlterField(
            model_name='fileupload',
            name='upload_id',
            field=models.UUIDField(default=uuid.uuid4, editable=False, unique=True, db_index=True),
        ),
    ]
