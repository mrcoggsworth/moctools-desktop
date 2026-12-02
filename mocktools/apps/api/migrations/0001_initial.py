"""
api — Initial migration
Creates the api_tokens collection for ApiToken.
"""
import apps.api.models
import django.db.models.deletion
import django.utils.timezone
import django_mongodb_backend.fields
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='ApiToken',
            fields=[
                ('id', django_mongodb_backend.fields.ObjectIdAutoField(
                    primary_key=True, serialize=False,
                )),
                ('key', models.CharField(
                    default=apps.api.models._new_token_key,
                    max_length=40,
                    unique=True,
                )),
                ('user', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='api_tokens',
                    to=settings.AUTH_USER_MODEL,
                )),
                ('created_at', models.DateTimeField(default=django.utils.timezone.now)),
            ],
            options={
                'db_table': 'api_tokens',
                'app_label': 'api',
            },
        ),
    ]
