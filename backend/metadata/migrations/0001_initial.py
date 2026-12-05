import uuid

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="Proposal",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("dataset_id", models.PositiveBigIntegerField(db_index=True)),
                ("dataset_title", models.CharField(max_length=512)),
                ("author_id", models.PositiveBigIntegerField()),
                ("reviewer_id", models.PositiveBigIntegerField(null=True)),
                ("idempotency_key", models.UUIDField()),
                ("correlation_id", models.UUIDField(null=True)),
                ("original", models.JSONField()),
                ("changes", models.JSONField()),
                ("source_version", models.CharField(max_length=64)),
                ("decision", models.CharField(choices=[("pending", "Pendente"), ("approved", "Aprovada"), ("rejected", "Rejeitada")], default="pending", max_length=10)),
                ("publication", models.CharField(blank=True, choices=[
                    ("queued", "Na fila"), ("applying", "Em publicação"), ("published", "Publicada"),
                    ("failed", "Falhou"), ("uncertain", "A confirmar"), ("conflict", "Em conflito"),
                ], default="", max_length=10)),
                ("comment", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("reviewed_at", models.DateTimeField(null=True)),
            ],
            options={
                "ordering": ["-created_at", "-id"],
                "indexes": [models.Index(fields=["publication", "created_at"], name="proposal_pub_created_idx")],
                "constraints": [models.UniqueConstraint(fields=("author_id", "idempotency_key"), name="proposal_author_key")],
            },
        ),
        migrations.CreateModel(
            name="AuditEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("actor_id", models.PositiveBigIntegerField(null=True)),
                ("action", models.CharField(max_length=24)),
                ("result", models.CharField(max_length=24)),
                ("timestamp", models.DateTimeField(auto_now_add=True)),
                ("correlation_id", models.UUIDField()),
                ("proposal", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="history", to="metadata.proposal")),
            ],
        ),
    ]
