from django import forms
from django.http import HttpResponseBadRequest
from django.contrib.admin.options import IncorrectLookupParameters
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db.models import F, OuterRef, Subquery
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html

from . import cms
from .models import Lead, Enquiry, Note, Slot

admin.site.site_header = "Career Jockey"
admin.site.site_title = "Career Jockey CRM"
admin.site.index_template = "admin/overview.html"
admin.site.empty_value_display = "—"


def scope(query, user, field="assigned_to"):
    return query if user.is_superuser else query.filter(**{field:user})


class Scoped(admin.ModelAdmin):
    list_per_page = 30
    show_full_result_count = False
    owner = "assigned_to"

    def get_queryset(self, request):
        return scope(super().get_queryset(request), request.user, self.owner)

    def get_object(self,request,object_id,from_field=None):
        # Admin wraps change POSTs in an atomic transaction. Lock before validation.
        if request.method=="POST" and not from_field and object_id.isdecimal() and len(object_id)<=18:
            return self.get_queryset(request).select_related(None).select_for_update().filter(pk=object_id).first()
        return super().get_object(request,object_id,from_field)

    def has_module_permission(self,request):
        return request.user.is_active and request.user.is_staff

    def has_view_permission(self,request,obj=None):
        if not self.has_module_permission(request):
            return False
        if request.user.is_superuser or obj is None:
            return True
        return self.get_queryset(request).filter(pk=obj.pk).exists()

    def has_add_permission(self,request):
        return False

    def has_delete_permission(self,request,obj=None):
        return False

    def has_change_permission(self,request,obj=None):
        return False


class DueFilter(admin.SimpleListFilter):
    title = "Next contact"
    parameter_name = "follow"

    def lookups(self,request,model_admin):
        return [("due","Due now"),("today","Today"),("later","Upcoming"),("none","Not scheduled")]

    def queryset(self,request,qs):
        if self.value()=="due":
            return qs.filter(follow_up__lte=timezone.now())
        if self.value()=="today":
            return qs.filter(follow_up__date=timezone.localdate())
        if self.value()=="later":
            return qs.filter(follow_up__gt=timezone.now())
        if self.value()=="none":
            return qs.filter(follow_up__isnull=True)
        return qs


class SourceFilter(admin.SimpleListFilter):
    title = "Source"
    parameter_name = "enquiries__utm_source"

    def lookups(self, request, model_admin):
        sources = (model_admin.get_queryset(request).order_by("last_source")
                   .values_list("last_source", flat=True).distinct())
        return [(source, source) for source in sources if source]

    def queryset(self, request, qs):
        return qs.filter(last_source=self.value()) if self.value() else qs


class LeadForm(forms.ModelForm):
    follow_up = forms.SplitDateTimeField(
        required=False, label="Next follow-up (IST)",
        widget=forms.SplitDateTimeWidget(
            date_attrs={"type": "date", "aria-label": "Follow-up date"},
            time_attrs={"type": "time", "step": "1", "aria-label": "Follow-up time in India"},
            date_format="%Y-%m-%d", time_format="%H:%M:%S",
        ),
    )
    new_note = forms.CharField(required=False, max_length=2000, widget=forms.Textarea(attrs={"rows":3}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if "assigned_to" in self.fields:
            staff = self.fields["assigned_to"]
            staff.empty_label = "Unassigned"
            staff.widget = forms.Select(choices=staff.choices)

    def clean(self):
        data=super().clean()
        if "assigned_to" in data:
            booking = Slot.objects.filter(enquiry__lead=self.instance,state="Booked").first()
            if booking and booking.counsellor != data["assigned_to"]:
                self.add_error("assigned_to","Reassign or close the active appointment first.")
        return data


@admin.register(Lead)
class LeadAdmin(Scoped):
    form = LeadForm
    change_list_template = "admin/admissions/lead/board.html"
    change_form_template = "admin/admissions/lead/profile.html"
    show_facets = admin.ShowFacets.NEVER
    actions = None
    list_max_show_all = 0
    list_display = ("student", "phone", "interest", "source", "status", "assigned_to",
                    "next_contact", "created_at")
    search_fields = ("phone", "enquiries__name", "enquiries__email", "enquiries__reference",
                     "enquiries__college", "enquiries__course", "enquiries__city")
    list_filter = ("status", DueFilter, SourceFilter, "created_at")
    ordering = ("-created_at",)
    readonly_fields = ("phone","created_at")

    def get_search_results(self, request, queryset, search_term):
        # A pasted phone number should work as displayed on the student card.
        import re
        compact = re.sub(r"[ ().+-]", "", search_term)
        if re.fullmatch(r"(?:91|0)?[6-9][0-9]{9}", compact):
            search_term = compact[-10:]
        return super().get_search_results(request, queryset, search_term)

    def get_list_filter(self,request):
        if request.user.is_superuser:
            return (*self.list_filter, "assigned_to")
        return self.list_filter

    def get_queryset(self,request):
        last = Enquiry.objects.filter(lead=OuterRef("pk")).order_by("-created_at","-pk")
        return super().get_queryset(request).select_related("assigned_to").annotate(
            last_name=Subquery(last.values("name")[:1]), last_course=Subquery(last.values("course")[:1]),
            last_source=Subquery(last.values("utm_source")[:1]),
            last_city=Subquery(last.values("city")[:1]))

    @admin.display(ordering="last_name")
    def student(self,obj):
        return obj.last_name or obj.phone

    @admin.display(ordering=F("follow_up").asc(nulls_last=True))
    def next_contact(self, obj):
        return obj.follow_up

    def interest(self,obj):
        return obj.last_course

    def source(self,obj):
        return obj.last_source

    def has_change_permission(self,request,obj=None):
        return self.has_view_permission(request,obj)

    def get_fields(self,request,obj=None):
        fields=["phone","created_at","status","follow_up","new_note"]
        if request.user.is_superuser:
            fields.insert(2,"assigned_to")
        return fields

    def save_model(self,request,obj,form,change):
        previous=self.get_queryset(request).select_related(None).select_for_update().get(pk=obj.pk)
        fields=[f for f in ("assigned_to","status","follow_up") if f in form.changed_data]
        changes=[]
        for field in fields:
            changes.append(f"{field.replace('_',' ').title()}: {getattr(previous,field) or '—'} → {getattr(obj,field) or '—'}")
        if fields:
            obj.save(update_fields=fields)
        if changes:
            Note.objects.create(lead=obj,author=request.user,text="; ".join(changes))
        if form.cleaned_data["new_note"]:
            Note.objects.create(lead=obj,author=request.user,text=form.cleaned_data["new_note"])

    def get_urls(self):
        return [path("team/add/",self.admin_site.admin_view(self.team),name="crm_counsellor"),
                path("import/",self.admin_site.admin_view(self.upload),name="crm_import"),
                path("export/",self.admin_site.admin_view(self.export),name="crm_export")]+super().get_urls()

    def team(self,request):
        if not request.user.is_superuser:
            raise PermissionDenied
        from django.contrib.auth.forms import UserCreationForm
        form=UserCreationForm(request.POST if request.method=="POST" else None)
        if request.method=="POST" and form.is_valid():
            user=form.save(commit=False)
            user.is_staff=True
            user.save()
            messages.success(request,"Counsellor added. Assign leads from the leads page.")
            return redirect("admin:admissions_lead_changelist")
        return TemplateResponse(request,"admin/team.html",{**self.admin_site.each_context(request),
            "form":form,"title":"Add counsellor"})

    def export(self,request):
        if not request.user.is_superuser:
            raise PermissionDenied
        from .sheets import export_leads
        try:
            qs = self.get_changelist_instance(request).queryset
        except IncorrectLookupParameters:
            return HttpResponseBadRequest("Invalid lead filters.")
        if request.method == "POST":
            selected = request.POST.getlist("lead")
            if (not 1 <= len(selected) <= self.list_per_page or
                    any(not pk.isascii() or not pk.isdigit() or len(pk) > 18 for pk in selected)):
                return HttpResponseBadRequest("Choose leads from a single page.")
            qs = qs.filter(pk__in=selected)
        elif request.method != "GET":
            from django.http import HttpResponseNotAllowed
            return HttpResponseNotAllowed(["GET", "POST"])
        return export_leads(qs)

    def upload(self,request):
        if not request.user.is_superuser:
            raise PermissionDenied
        from .sheets import import_leads, export_leads
        if request.GET.get("template"):
            return export_leads(None)
        if request.method=="POST":
            try:
                count,skipped=import_leads(request.FILES.get("sheet"),request.user)
            except ValueError as exc:
                messages.error(request,str(exc))
            else:
                messages.success(request,f"Imported {count} leads. Skipped {skipped} duplicate numbers.")
                return redirect("admin:admissions_lead_changelist")
        return TemplateResponse(request,"admin/import.html",{**self.admin_site.each_context(request),"title":"Import leads"})


@admin.register(Enquiry)
class EnquiryAdmin(Scoped):
    owner="lead__assigned_to"
    list_display=("reference","name","lead","course","college","kind","utm_source","created_at")
    list_filter=("kind","created_at")
    search_fields=("reference","lead__phone","name","email","college","course","utm_source")
    ordering=("-created_at",)
    list_select_related=("lead",)
    readonly_fields=tuple(f.name for f in Enquiry._meta.fields)

    def get_list_filter(self,request):
        return (*self.list_filter,"course","utm_source") if request.user.is_superuser else self.list_filter


@admin.register(Slot)
class SlotAdmin(Scoped):
    owner="counsellor"
    list_display=("starts","counsellor","state","student")
    list_filter=("state","starts")
    list_select_related=("counsellor","enquiry__lead")
    readonly_fields=("enquiry",)
    ordering=("-starts",)

    def get_queryset(self,request):
        qs=super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        from django.db.models import Q
        return qs.filter(Q(enquiry=None)|Q(enquiry__lead__assigned_to=request.user))

    def student(self,obj):
        if obj.enquiry_id:
            return format_html('<a href="{}">{}</a>',reverse("admin:admissions_lead_change",
                args=[obj.enquiry.lead_id]),obj.enquiry.name)

    def has_add_permission(self,request):
        return request.user.is_superuser

    def has_change_permission(self,request,obj=None):
        return self.has_view_permission(request,obj) and (
            obj is None or obj.state=="Booked" or (request.user.is_superuser and not obj.enquiry_id))

    def get_readonly_fields(self,request,obj=None):
        return self.readonly_fields if request.user.is_superuser else ("starts","counsellor","enquiry")

    def save_model(self,request,obj,form,change):
        if change:
            old=self.get_queryset(request).select_related(None).select_for_update().get(pk=obj.pk)
            if old.enquiry_id!=obj.enquiry_id or (not request.user.is_superuser and old.state!="Booked"):
                raise PermissionDenied
            if old.state in ("Cancelled","Completed") and old.enquiry_id and obj.state!="Booked":
                raise PermissionDenied
        super().save_model(request,obj,form,change)
        if obj.enquiry_id:
            lead=Lead.objects.select_for_update().get(pk=obj.enquiry.lead_id)
            if obj.state=="Booked":
                lead.assigned_to=obj.counsellor
                if lead.status not in ("Admitted","Closed"):
                    lead.status="Counselling booked"
            elif lead.status=="Counselling booked" and not Slot.objects.filter(enquiry__lead=lead,state="Booked").exists():
                lead.status="Called" if obj.state=="Completed" else "Interested"
            lead.save(update_fields=["assigned_to","status"])
            Note.objects.create(lead=lead,author=request.user,text=f"{obj.state} · {obj} · {obj.counsellor}")
