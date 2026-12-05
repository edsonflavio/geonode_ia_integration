import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL), ("auth", "0012_alter_user_first_name_max_length")]
    operations = [
        migrations.CreateModel(
            name="DatasetGrant",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("dataset_id", models.PositiveBigIntegerField()),
                ("can_edit", models.BooleanField(default=False)),
                ("can_review", models.BooleanField(default=False)),
                ("user", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
                ("group", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, to="auth.group")),
            ],
            options={"constraints": [
                models.CheckConstraint(condition=(models.Q(user__isnull=False, group__isnull=True)
                                                  | models.Q(user__isnull=True, group__isnull=False)), name="grant_one_principal"),
                models.UniqueConstraint(fields=("dataset_id", "user"), name="unique_dataset_user"),
                models.UniqueConstraint(fields=("dataset_id", "group"), name="unique_dataset_group"),
            ]},
        ),
    ]
