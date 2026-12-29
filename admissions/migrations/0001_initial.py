import admissions.intake
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name="Lead",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("phone", models.CharField(max_length=10, unique=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("status", models.CharField(choices=[("New", "New"), ("Called", "Called"),
                     ("Interested", "Interested"), ("Counselling booked", "Counselling booked"),
                     ("Admitted", "Admitted"), ("Closed", "Closed")], default="New", max_length=24)),
            ],
        ),
        migrations.CreateModel(
            name="Enquiry",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("reference", models.CharField(default=admissions.intake.reference, editable=False, max_length=15, unique=True)),
                ("name", models.CharField(max_length=100)),
                ("email", models.EmailField(max_length=254)),
                ("city", models.CharField(max_length=80)),
                ("course", models.CharField(max_length=150)),
                ("kind", models.CharField(max_length=24)),
                ("college", models.CharField(blank=True, max_length=180)),
                ("shortlist", models.TextField(blank=True)),
                ("message", models.TextField(blank=True, max_length=1200)),
                ("consent", models.BooleanField()),
                ("utm_source", models.CharField(max_length=120)),
                ("utm_medium", models.CharField(blank=True, max_length=120)),
                ("utm_campaign", models.CharField(blank=True, max_length=120)),
                ("lead", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT,
                                           related_name="enquiries", to="admissions.lead")),
            ],
        ),
    ]
