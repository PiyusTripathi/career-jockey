import json
import logging
from urllib.parse import urlencode
from urllib.request import urlopen

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import RequestDataTooBig, ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import transaction
from datetime import datetime, timezone as tz
from django.utils import timezone
from . import catalog
from .models import Slot, Note
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.gzip import gzip_page
from django.views.decorators.http import require_safe, require_http_methods

from .intake import Invalid, LIMIT, validate
from .models import Enquiry, Lead

log = logging.getLogger(__name__)


@require_safe
@gzip_page
def home(request):
    live = settings.ENVIRONMENT != "preview"
    return render(request, "index.html", {"live_catalogue": live,
                                         "schools": list(catalog.catalogue()) if live else []})


def challenge_valid(token, hostname):
    if settings.ENVIRONMENT == "development":
        return True
    if not isinstance(token, str) or not token or len(token) > 2048:
        return False
    params = urlencode({"secret": settings.TURNSTILE_SECRET_KEY, "response": token})
    try:
        with urlopen("https://challenges.cloudflare.com/turnstile/v0/siteverify",
                     params.encode(), timeout=5) as response:
            result = json.load(response)
    except (OSError, ValueError):
        log.warning("Form verification service unavailable")
        return False
    return (result.get("success") is True and result.get("action") == "enquiry"
            and result.get("hostname") == hostname)


def notify(number):
    try:
        send_mail(f"New Career Jockey enquiry {number}",
                  f"Open the admissions admin and search for {number} to review this enquiry.",
                  settings.DEFAULT_FROM_EMAIL, [settings.TEAM_EMAIL])
    except Exception:
        # Saving the request and alerting the team are independent operations.
        log.exception("Notification failed for %s", number)


def open_slots():
    return Slot.objects.filter(state="Available", starts__gt=timezone.now(),
        counsellor__is_active=True, counsellor__is_staff=True, enquiry__isnull=True)


class SlotTaken(Exception):
    pass


@transaction.atomic
def record(info, slot_id):
    lead, _ = Lead.objects.get_or_create(phone=info.pop("phone"))
    entry = Enquiry.objects.create(lead=lead, **info)
    result = {"reference": entry.reference}
    if slot_id:
        lead = Lead.objects.select_for_update().get(pk=lead.pk)
        starts = datetime.fromtimestamp(int(slot_id),tz.utc)
        options = open_slots().filter(starts=starts)
        if lead.assigned_to_id:
            options = options.filter(counsellor_id=lead.assigned_to_id)
        slot = options.order_by("pk").first()
        if not slot or Slot.objects.filter(state="Booked", enquiry__lead=lead, starts__gte=timezone.now()).exists():
            raise SlotTaken
        claimed = Slot.objects.filter(pk=slot.pk, state="Available", enquiry__isnull=True,
            starts=slot.starts, counsellor_id=slot.counsellor_id).update(state="Booked", enquiry=entry)
        if not claimed:
            raise SlotTaken
        lead.assigned_to_id = slot.counsellor_id
        if lead.status not in ("Admitted","Closed"):
            lead.status = "Counselling booked"
        lead.save(update_fields=["assigned_to","status"])
        result["appointment"] = str(slot)
        Note.objects.create(lead=lead,text=f"Appointment booked for {slot}.")
    transaction.on_commit(lambda: notify(entry.reference))
    return result


@never_cache
@require_http_methods(["GET", "POST"])
def enquiries(request):
    if settings.ENVIRONMENT == "preview":
        if request.method == "GET":
            return JsonResponse({"preview": True})
        return JsonResponse({"error": "Client preview only. Enquiries are not collected."}, status=503)
    if request.method == "GET":
        times = open_slots().order_by("starts").values_list("starts",flat=True).distinct()[:80]
        slots = [{"id":str(int(t.timestamp())),"label":str(Slot(starts=t))} for t in times]
        return JsonResponse({"csrf": get_token(request), "siteKey": settings.TURNSTILE_SITE_KEY, "slots": slots})
    if request.content_type != "application/json":
        return JsonResponse({"error": "Expected JSON."}, status=415)
    try:
        if len(request.body) > LIMIT:
            raise RequestDataTooBig()
        data = json.loads(request.body)
        programmes = {code:(college,title) for code,college,title in
                      catalog.available().values_list("code","college__name","title")}
        info = validate(data, programmes)
        slot_id = data.get("slot","")
        if slot_id and (not isinstance(slot_id,str) or not slot_id.isascii() or not slot_id.isdigit() or len(slot_id)>10):
            raise Invalid("Please select an available appointment.")
        if data.get("brochure") and (not isinstance(data.get("programme"),str) or
                not catalog.available().filter(code=data["programme"],brochure__isnull=False).exists()):
            raise Invalid("This brochure is no longer available.")
        validate_email(info["email"])
    except RequestDataTooBig:
        return JsonResponse({"error": "Please shorten the message."}, status=413)
    except Invalid as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    except (ValueError, RecursionError, ValidationError):
        return JsonResponse({"error": "Please check your details and email address."}, status=400)

    # A per-worker safety net. Configure a shared limit at the public reverse proxy.
    key = "admissions:" + request.META.get("REMOTE_ADDR", "local")
    cache.add(key, 0, timeout=60)
    try:
        attempts = cache.incr(key)
    except ValueError:
        attempts = 1
        cache.set(key, attempts, timeout=60)
    if attempts > 15:
        return JsonResponse({"error": "Please wait a minute and try again."}, status=429)
    if not challenge_valid(data.get("cf-turnstile-response"), request.get_host().split(":")[0]):
        return JsonResponse({"error": "Please complete the verification again."}, status=400)

    try:
        result = record(info, slot_id)
    except SlotTaken:
        return JsonResponse({"error":"This time cannot be reserved for this number. Choose another time or request a callback without a slot."},status=409)
    if data.get("brochure"):
        result["brochure"] = catalog.brochure_url(data["programme"])
    return JsonResponse(result,status=201)
