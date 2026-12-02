from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0005_remove_avatar'),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            state_operations=[
                migrations.AlterField(
                    model_name='auditlog',
                    name='tool_slug',
                    field=models.CharField(db_index=True, max_length=64),
                ),
            ],
            database_operations=[
                migrations.RunSQL(
                    sql='CREATE INDEX IF NOT EXISTS accounts_auditlog_tool_slug ON audit_logs (tool_slug);',
                    reverse_sql='DROP INDEX IF EXISTS accounts_auditlog_tool_slug;',
                ),
            ],
        ),
    ]
