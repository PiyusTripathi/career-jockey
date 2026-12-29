from django.core import mail
from django.core.cache import cache
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from tests.test_local import SAMPLE
from .models import Lead, Enquiry


@override_settings(ENVIRONMENT="development", EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class EnquiryTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client = Client(enforce_csrf_checks=True)
        self.url = reverse("enquiries")

    def test_home(self):
        self.assertContains(self.client.get("/"), "Career Jockey")

    def test_csrf(self):
        self.assertEqual(self.client.post(self.url, SAMPLE, content_type="application/json").status_code, 403)

    def test_submission(self):
        for number in ["+91 90000 00000", "9000000000"]:
            token = self.client.get(self.url).json()["csrf"]
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(self.url, {**SAMPLE, "phone": number},
                                            content_type="application/json", HTTP_X_CSRFTOKEN=token)
            self.assertEqual(response.status_code, 201)
            self.assertTrue(Enquiry.objects.filter(reference=response.json()["reference"]).exists())
        self.assertEqual(Lead.objects.count(), 1)
        self.assertEqual(Enquiry.objects.count(), 2)
        self.assertEqual(len(mail.outbox), 2)

    @override_settings(ENVIRONMENT="production")
    def test_missing_challenge(self):
        token = self.client.get(self.url).json()["csrf"]
        response = self.client.post(self.url, SAMPLE, content_type="application/json", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Lead.objects.exists())
