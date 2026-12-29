from django.contrib import admin
from .models import Enquiry, Lead

admin.site.site_header = "Career Jockey admissions"


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ("phone", "created_at", "status")
    search_fields = ("phone", "enquiries__name", "enquiries__reference")
    list_filter = ("status",)
    readonly_fields = ("phone", "created_at")

    def has_add_permission(self, request):
        return False


@admin.register(Enquiry)
class EnquiryAdmin(admin.ModelAdmin):
    list_display = ("reference", "name", "lead", "course", "college", "kind", "utm_source", "created_at")
    list_filter = ("kind", "course", "created_at", "utm_source")
    search_fields = ("reference", "lead__phone", "name", "email")
    ordering = ("-created_at",)
    list_select_related = ("lead",)
    readonly_fields = tuple(f.name for f in Enquiry._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
