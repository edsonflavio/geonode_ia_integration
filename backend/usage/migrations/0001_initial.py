from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="UsageEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("timestamp", models.DateTimeField(auto_now_add=True)),
                ("actor_id", models.BigIntegerField(null=True)),
                ("source", models.CharField(max_length=16)),
                ("action", models.CharField(choices=[("list", "Listar"), ("create", "Criar"), ("update", "Alterar"), ("delete", "Excluir")], max_length=6)),
                ("resource", models.CharField(max_length=100)),
                ("resource_id", models.CharField(blank=True, max_length=128)),
                ("result", models.CharField(max_length=24)),
                ("status_code", models.PositiveSmallIntegerField(null=True)),
                ("correlation_id", models.UUIDField(db_index=True)),
            ],
            options={"ordering": ["-timestamp"], "indexes": [
                models.Index(fields=["timestamp"], name="usage_timestamp_idx"),
                models.Index(fields=["actor_id", "timestamp"], name="usage_actor_timestamp_idx"),
                models.Index(fields=["action", "timestamp"], name="usage_action_timestamp_idx"),
            ]},
        ),
    ]
