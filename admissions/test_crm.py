from datetime import timedelta
from io import BytesIO
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.forms.models import model_to_dict
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from openpyxl import Workbook, load_workbook
from PIL import Image
from tests.test_local import SAMPLE
from .models import College, Programme, Lead, Enquiry, Slot
from .sheets import COLUMNS


def admin_url(key,*args):
    return reverse("admin:"+key,args=args)


@override_settings(ENVIRONMENT="development")
class CRMTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.manager,cls.staff,cls.other=[get_user_model().objects.create(username=name,
            is_staff=True,is_superuser=name=="manager") for name in ("manager","first","second")]

    def setUp(self):
        cache.clear()
        self.client.force_login(self.manager)

    def submit(self,**kw):
        return self.client.post(reverse("enquiries"),{**SAMPLE,**kw},content_type="application/json")

    def test_manager(self):
        self.assertEqual(self.submit().status_code,201)
        for page in ("index","crm_counsellor","crm_import","admissions_enquiry_changelist",
                     "admissions_slot_add","admissions_college_changelist","admissions_programme_changelist"):
            self.assertEqual(self.client.get(admin_url(page)).status_code,200,page)
        self.assertContains(self.client.get(admin_url("admissions_lead_changelist")),"Export filtered leads")
        lead=Lead.objects.get()
        url=admin_url("admissions_lead_change",lead.pk)
        self.assertContains(self.client.get(url),"new_note")
        response=self.client.post(url,dict(assigned_to=self.staff.pk,status="Called",new_note="Call back",
            follow_up_0="2025-01-02",follow_up_1="10:00:00"))
        self.assertEqual(response.status_code,302)
        lead.refresh_from_db()
        self.assertEqual(lead.assigned_to,self.staff)
        self.assertEqual(lead.notes.count(),2)
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(admin_url("index")),"1 due")
        self.assertEqual(self.client.post(url,dict(status="Interested",new_note="Interested in MBA",
            assigned_to=self.other.pk)).status_code,302)
        lead.refresh_from_db()
        self.assertEqual(lead.assigned_to,self.staff)
        self.assertEqual(lead.status,"Interested")
        self.client.force_login(self.other)
        for page in ("index","admissions_lead_changelist","admissions_enquiry_changelist"):
            self.assertNotContains(self.client.get(admin_url(page)),SAMPLE["name"])
        self.assertIn(self.client.get(url).status_code,[302,403,404])
        for page in ("crm_import","crm_export","crm_counsellor","admissions_college_changelist"):
            self.assertEqual(self.client.get(admin_url(page)).status_code,403)

    def test_booking(self):
        starts=(timezone.now()+timedelta(days=2)).replace(minute=0,second=0,microsecond=0)
        slot=Slot.objects.create(starts=starts,counsellor=self.staff)
        api=reverse("enquiries")
        self.assertEqual(len(self.client.get(api).json()["slots"]),1)
        self.assertEqual(self.submit(slot=str(int(starts.timestamp()))).status_code,201)
        self.assertEqual(self.client.get(api).json()["slots"],[])
        self.assertEqual(self.submit(slot=str(int(starts.timestamp())),phone="9888800000").status_code,409)
        self.assertEqual(Lead.objects.get().assigned_to,self.staff)
        self.assertEqual(Enquiry.objects.count(),1)
        self.client.force_login(self.staff)
        url=admin_url("admissions_slot_change",slot.pk)
        self.assertEqual(self.client.post(url,{"state":"Completed"}).status_code,302)
        self.assertEqual(Slot.objects.get().state,"Completed")
        self.assertEqual(Lead.objects.get().status,"Called")

    def test_catalogue_and_files(self):
        with self.assertNumQueries(2):
            self.assertContains(self.client.get("/"),"school-data")
        p=Programme.objects.get(code=SAMPLE["programme"])
        photo=BytesIO()
        Image.new("RGB",(8,8)).save(photo,"PNG")
        c=p.college
        data=model_to_dict(c)
        data["photo"]=SimpleUploadedFile("test.png",photo.getvalue())
        self.assertEqual(self.client.post(admin_url("admissions_college_change",c.pk),data).status_code,302)
        self.assertEqual(self.client.get(reverse("college-photo",args=[c.code]))["Content-Type"],"image/webp")
        data=model_to_dict(p)
        data.update(pdf=SimpleUploadedFile("course.pdf",b"%PDF-1.7 %%EOF"),fees="Test amount")
        self.assertEqual(self.client.post(admin_url("admissions_programme_change",p.pk),data).status_code,302)
        self.client.logout()
        self.assertContains(self.client.get("/"),"Test amount")
        link=self.submit(brochure=True).json()["brochure"]
        self.assertEqual(self.client.get(link)["Content-Type"],"application/pdf")
        self.assertEqual(self.client.get(link.replace(":",":x",1)).status_code,404)
        Programme.objects.filter(pk=p.pk).update(published=False)
        self.assertEqual(self.client.get(link).status_code,404)
        self.assertEqual(self.submit().status_code,400)

    def test_excel(self):
        def upload(second):
            book=Workbook()
            book.active.append(COLUMNS)
            for phone in ("9000000000",second):
                book.active.append(["A Student",phone,"a@example.org","City","MBA","Meta","","Yes"])
            blob=BytesIO()
            book.save(blob)
            return self.client.post(admin_url("crm_import"),{"sheet":SimpleUploadedFile("leads.xlsx",blob.getvalue())})
        self.assertContains(upload("bad"),"Row 3")
        self.assertFalse(Lead.objects.exists())
        self.assertEqual(upload("+91 9000000000").status_code,302)
        self.assertEqual(Lead.objects.count(),1)
        self.assertEqual(upload("9000000000").status_code,302)
        self.assertEqual(Enquiry.objects.count(),1)
        for term,count in (("Student",2),("missing",1)):
            r=self.client.get(admin_url("crm_export"),{"q":term})
            self.assertEqual(load_workbook(BytesIO(r.content)).active.max_row,count)

    def test_parallel_slots_and_reschedule(self):
        starts=(timezone.now()+timedelta(days=1)).replace(minute=0,second=0,microsecond=0)
        a=Slot.objects.create(starts=starts,counsellor=self.staff)
        b=Slot.objects.create(starts=starts,counsellor=self.other)
        times=self.client.get(reverse("enquiries")).json()["slots"]
        self.assertEqual(len(times),1)
        key=times[0]["id"]
        Lead.objects.create(phone="9000000000",assigned_to=self.other)
        self.assertEqual(self.submit(slot=key).status_code,201)
        b.refresh_from_db()
        self.assertEqual(b.state,"Booked")
        self.assertEqual(self.submit(slot=key).status_code,409)
        a.starts+=timedelta(hours=1)
        a.save()
        self.assertEqual(self.submit(phone="9000000001",slot=key).status_code,409)
        self.assertEqual(self.submit(phone="9000000001",slot=str(int(a.starts.timestamp()))).status_code,201)

    def test_team_and_analytics(self):
        response=self.client.post(admin_url("crm_counsellor"),dict(username="newagent",
            password1="Example-testing!12345",password2="Example-testing!12345"))
        self.assertEqual(response.status_code,302)
        staff=get_user_model().objects.get(username="newagent")
        self.assertTrue(staff.is_staff)
        self.assertFalse(staff.is_superuser)
        from .templatetags.crm import overview
        for source in ("Instagram","YouTube","whatsapp","Facebook","Website"):
            self.assertEqual(self.submit(utm_source=source).status_code,201)
        result=overview(self.manager)
        self.assertEqual(result["total"],1)
        self.assertEqual(result["today"],5)
        self.assertEqual([n for label,n,p in result["bars"]],[1,2,1,1,0])
        self.assertEqual(overview(staff)["today"],0)

    def test_unsafe_file_and_brochure(self):
        self.assertEqual(self.submit(programme=[],brochure=True).status_code,400)
        self.assertEqual(self.submit(brochure=True).status_code,400)
        self.assertFalse(Lead.objects.exists())
        with self.assertRaises(ValueError):
            from .sheets import rows_from
            rows_from(SimpleUploadedFile("test.xlsx",b"invalid"))

    def test_leads_board_filters_match_export(self):
        self.submit(utm_source="Meta")
        self.submit(utm_source="YouTube", name="Latest Student", city="Bhimtal")
        self.submit(phone="9999900001", utm_source="Meta", name="Another Student")
        board = admin_url("admissions_lead_changelist")
        response = self.client.get(board, {"enquiries__utm_source": "Meta"})
        self.assertContains(response, "Another Student")
        self.assertNotContains(response, "Latest Student")
        self.assertContains(self.client.get(board, {"q": "+91 90000 00000"}), "Latest Student")
        filters = {"enquiries__utm_source": "YouTube", "q": "Bhimtal", "status__exact": "New"}
        result = self.client.get(board, filters)
        self.assertContains(result, "Latest Student")
        self.assertContains(result, "Clear filters")
        self.assertNotContains(result, "Another Student")
        response = self.client.get(admin_url("crm_export"), filters)
        sheet = load_workbook(BytesIO(response.content)).active
        self.assertEqual(sheet.max_row, 2)
        self.assertEqual(sheet["A2"].value, "Latest Student")
        self.assertEqual(sheet["F2"].value, "YouTube")
        self.assertEqual(sheet.freeze_panes, "B2")
        self.assertEqual(sheet.auto_filter.ref, "A1:L2")

    def test_excel_selection_is_scoped_and_safe(self):
        self.submit(name="=1+2")
        first = Lead.objects.get()
        second = Lead.objects.create(phone="9000000001", status="Closed")
        export = admin_url("crm_export")
        response = self.client.post(export + "?status__exact=New", {"lead": [first.pk, second.pk]})
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertIn("no-store", response["Cache-Control"])
        sheet = load_workbook(BytesIO(response.content)).active
        self.assertEqual(sheet.max_row, 2)
        self.assertEqual(sheet["B2"].value, first.phone)
        self.assertEqual(sheet["A2"].value, "=1+2")
        self.assertEqual(sheet["A2"].data_type, "s")
        for ids in [[], ["invalid"], ["1"] * 31]:
            self.assertEqual(self.client.post(export, {"lead": ids}).status_code, 400)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.post(export, {"lead": [first.pk]}).status_code, 403)
        self.assertNotContains(self.client.get(admin_url("admissions_lead_changelist")), "Export Excel")

    def test_export_includes_all_matching_pages(self):
        leads = Lead.objects.bulk_create([Lead(phone=str(9000000000+i)) for i in range(33)])
        Enquiry.objects.bulk_create([
            Enquiry(lead=lead, name="Student " + str(i), course="MBA", city="Delhi",
                    email="student@example.org", consent=True, kind="Enquiry", utm_source="Website")
            for i, lead in enumerate(leads)
        ])
        result = self.client.get(admin_url("admissions_lead_changelist"), {"p": 2, "q":"MBA"})
        self.assertContains(result, "31–33 of 33")
        export = self.client.get(admin_url("crm_export"), {"q":"MBA"})
        sheet = load_workbook(BytesIO(export.content)).active
        self.assertEqual(sheet.max_row, 34)
        self.assertEqual({c.value for c in sheet["B"][1:]}, {lead.phone for lead in leads})

    def test_follow_up_order_and_owner_filter(self):
        self.submit()
        lead = Lead.objects.get()
        lead.follow_up = timezone.now() - timedelta(hours=1)
        lead.assigned_to = self.staff
        lead.save()
        self.submit(phone="9000000001")
        board = admin_url("admissions_lead_changelist")
        response = self.client.get(board, {"o":"6"})
        self.assertEqual(response.context["cl"].result_list[0].pk, lead.pk)
        response = self.client.get(board, {"assigned_to__isnull":"True"})
        self.assertNotContains(response, lead.phone)
        self.assertContains(response, "9000000001")
        self.client.force_login(self.staff)
        response = self.client.get(board, {"follow":"due"})
        self.assertContains(response, lead.phone)
        self.assertNotContains(response, "9000000001")
        self.assertNotContains(response, "Export selected")
        self.assertNotContains(response, "Import Excel")
