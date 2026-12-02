from django.db import migrations, models
import django_mongodb_backend.fields


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name='ToolRoleConfig',
            fields=[
                ('id', django_mongodb_backend.fields.ObjectIdAutoField(primary_key=True, serialize=False)),
                ('slug', models.CharField(max_length=64, unique=True)),
                ('roles', django_mongodb_backend.fields.ArrayField(
                    models.CharField(max_length=16), blank=True, default=list
                )),
            ],
            options={
                'db_table': 'tool_role_configs',
                'app_label': 'tools',
            },
        ),
    ]
