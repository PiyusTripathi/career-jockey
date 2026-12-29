from django.db import models
from .intake import reference


class Lead(models.Model):
    phone = models.CharField(max_length=10, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=24, default="New", choices=[
        (s, s) for s in ("New", "Called", "Interested", "Counselling booked", "Admitted", "Closed")
    ])

    def __str__(self):
        return self.phone


class Enquiry(models.Model):
    lead = models.ForeignKey(Lead, on_delete=models.PROTECT, related_name="enquiries")
    created_at = models.DateTimeField(auto_now_add=True)
    reference = models.CharField(max_length=15, default=reference, unique=True, editable=False)
    name = models.CharField(max_length=100)
    email = models.EmailField()
    city = models.CharField(max_length=80)
    course = models.CharField(max_length=150)
    kind = models.CharField(max_length=24)
    college = models.CharField(max_length=180, blank=True)
    shortlist = models.TextField(blank=True)
    message = models.TextField(max_length=1200, blank=True)
    consent = models.BooleanField()
    utm_source = models.CharField(max_length=120)
    utm_medium = models.CharField(max_length=120, blank=True)
    utm_campaign = models.CharField(max_length=120, blank=True)

    def __str__(self):
        return self.reference
