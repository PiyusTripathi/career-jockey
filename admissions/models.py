from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.db import models
from django.utils import timezone
import uuid


def public_id():
    return uuid.uuid4().hex


from .intake import reference


class Lead(models.Model):
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, blank=True, null=True,
        on_delete=models.SET_NULL, limit_choices_to={"is_staff": True, "is_active": True})
    follow_up = models.DateTimeField(null=True, blank=True, db_index=True, help_text="Next follow-up in India time")
    phone = models.CharField(max_length=10, unique=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    status = models.CharField(max_length=24, db_index=True, default="New", choices=[
        (s, s) for s in ("New", "Called", "Interested", "Counselling booked", "Admitted", "Closed")
    ])

    def __str__(self):
        return self.phone


class Enquiry(models.Model):
    lead = models.ForeignKey(Lead, on_delete=models.PROTECT, related_name="enquiries")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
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
    utm_source = models.CharField(max_length=120, db_index=True)
    utm_medium = models.CharField(max_length=120, blank=True)
    utm_campaign = models.CharField(max_length=120, blank=True)

    def __str__(self):
        return self.reference


class Note(models.Model):
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="notes")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    text = models.TextField(max_length=2000)

    class Meta:
        ordering = ["-created_at"]


class Slot(models.Model):
    counsellor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        limit_choices_to={"is_staff": True, "is_active": True})
    starts = models.DateTimeField(db_index=True, help_text="30 minutes, starting at :00 or :30 IST")
    enquiry = models.OneToOneField(Enquiry, null=True, blank=True, on_delete=models.PROTECT, related_name="booking")
    state = models.CharField(max_length=12, default="Available", db_index=True,
        choices=[(s,s) for s in ("Available","Booked","Completed","Cancelled")])

    class Meta:
        ordering = ["starts"]
        verbose_name = "counselling slot"
        constraints = [models.UniqueConstraint(fields=["counsellor","starts"], name="staff_time_unique"),
            models.CheckConstraint(condition=(models.Q(state="Available", enquiry__isnull=True) |
                models.Q(state__in=["Booked","Completed"], enquiry__isnull=False) | models.Q(state="Cancelled")), name="slot_state_valid")]

    def clean(self):
        if self.starts:
            local = timezone.localtime(self.starts)
            if local.minute not in (0,30) or local.second or local.microsecond:
                raise ValidationError({"starts":"Choose a half-hour boundary."})
            if self.state == "Available" and self.starts <= timezone.now():
                raise ValidationError({"starts":"Choose a future time."})
        if self.state == "Available" and self.enquiry_id:
            raise ValidationError("Cancel this booking and create a new slot instead.")
        if self.state in ("Booked","Completed") and not self.enquiry_id:
            raise ValidationError("Only a student enquiry can reserve an open slot.")

    def __str__(self):
        return timezone.localtime(self.starts).strftime("%d %b %Y, %H:%M IST")


class College(models.Model):
    code = models.SlugField(max_length=64, unique=True, default=public_id, editable=False)
    name = models.CharField(max_length=180, unique=True)
    city = models.CharField(max_length=80)
    keywords = models.CharField(max_length=500, blank=True)
    published = models.BooleanField(default=True)
    original_image = models.CharField(max_length=200, blank=True, editable=False)
    image = models.BinaryField(null=True)
    updated = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class Programme(models.Model):
    college = models.ForeignKey(College, on_delete=models.CASCADE, related_name="programmes")
    code = models.SlugField(max_length=64, unique=True, default=public_id, editable=False)
    title = models.CharField(max_length=150)
    stream = models.CharField(max_length=50, choices=[(v,v) for v in
        ("Engineering","Management","Medical","Law","Commerce","Computer Applications")])
    mode = models.CharField(max_length=12, choices=[("Regular","On campus"),("Online","Online")])
    duration = models.CharField(max_length=80, blank=True)
    fees = models.CharField(max_length=150, blank=True, help_text="Include currency and fee period.")
    eligibility = models.TextField(max_length=800, blank=True)
    about = models.TextField(max_length=1500)
    keywords = models.CharField(max_length=500, blank=True)
    source = models.URLField(max_length=500, validators=[URLValidator(schemes=["https"])])
    brochure = models.BinaryField(null=True)
    published = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["college","title","mode"], name="unique_course_mode")]

    def __str__(self):
        return f"{self.college} / {self.title}"
