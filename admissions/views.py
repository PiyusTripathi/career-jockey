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
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_safe, require_http_methods

from .intake import Invalid, LIMIT, validate
from .models import Enquiry, Lead

log = logging.getLogger(__name__)


@require_safe
def home(request):
    return render(request, "index.html")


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


@never_cache
@require_http_methods(["GET", "POST"])
def enquiries(request):
    if settings.ENVIRONMENT == "preview":
        if request.method == "GET":
            return JsonResponse({"preview": True})
        return JsonResponse({"error": "Client preview only. Enquiries are not collected."}, status=503)
    if request.method == "GET":
        return JsonResponse({"csrf": get_token(request), "siteKey": settings.TURNSTILE_SITE_KEY})
    if request.content_type != "application/json":
        return JsonResponse({"error": "Expected JSON."}, status=415)
    try:
        if len(request.body) > LIMIT:
            raise RequestDataTooBig()
        data = json.loads(request.body)
        info = validate(data)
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

    with transaction.atomic():
        lead, _ = Lead.objects.get_or_create(phone=info.pop("phone"))
        entry = Enquiry.objects.create(lead=lead, **info)
        transaction.on_commit(lambda: notify(entry.reference))
    return JsonResponse({"reference": entry.reference}, status=201)
