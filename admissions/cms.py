from io import BytesIO

from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError

from .models import College, Programme


class CollegeForm(forms.ModelForm):
    photo = forms.FileField(required=False, help_text="PNG, JPEG or WebP up to 5 MB. Optimised automatically.")
    remove_photo = forms.BooleanField(required=False)

    def clean_photo(self):
        from PIL import Image, ImageOps
        upload = self.cleaned_data.get("photo")
        if not upload:
            return
        if upload.size > 5*1024*1024:
            raise ValidationError("Choose a file up to 5 MB.")
        try:
            with Image.open(upload, formats=["JPEG","PNG","WEBP"]) as image:
                if image.width * image.height > 20000000:
                    raise ValidationError("Maximum image size is 20 megapixels.")
                frame = ImageOps.exif_transpose(image).convert("RGB")
                frame.thumbnail((1000,750))
                out = BytesIO()
                frame.save(out,"WEBP",quality=80)
                return out.getvalue()
        except (OSError, ValueError, Image.DecompressionBombError):
            raise ValidationError("Please use a readable PNG, JPEG or WebP.")

    def save(self,commit=True):
        if self.cleaned_data["photo"]:
            self.instance.image = self.cleaned_data["photo"]
        elif self.cleaned_data["remove_photo"]:
            self.instance.image = None
            self.instance.original_image = ""
        return super().save(commit)


class ProgrammeForm(forms.ModelForm):
    pdf = forms.FileField(label="PDF brochure",required=False,help_text="Up to 5 MB. Available after enquiry.")
    remove_pdf = forms.BooleanField(required=False)

    def clean_pdf(self):
        upload = self.cleaned_data.get("pdf")
        if not upload:
            return
        if upload.size > 5*1024*1024 or not upload.name.lower().endswith(".pdf"):
            raise ValidationError("Upload a PDF up to 5 MB.")
        data = upload.read()
        if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-1024:]:
            raise ValidationError("Invalid PDF.")
        return data

    def save(self,commit=True):
        if self.cleaned_data["pdf"]:
            self.instance.brochure = self.cleaned_data["pdf"]
        elif self.cleaned_data["remove_pdf"]:
            self.instance.brochure = None
        return super().save(commit)


class ManagerOnly(admin.ModelAdmin):
    def allowed(self,request,obj=None):
        return request.user.is_superuser
    has_view_permission = has_change_permission = has_add_permission = has_delete_permission = allowed


@admin.register(College)
class CollegeAdmin(ManagerOnly):
    form = CollegeForm
    list_display = ("name","city","published","updated")
    list_filter = ("published","city")
    search_fields = ("name","city","keywords")
    list_per_page = 30

    def get_queryset(self,request):
        return super().get_queryset(request).defer("image")


@admin.register(Programme)
class ProgrammeAdmin(ManagerOnly):
    form = ProgrammeForm
    list_display = ("title","college","stream","mode","fees","published","has_brochure")
    list_filter = ("published","stream","mode")
    search_fields = ("title","college__name","keywords")
    autocomplete_fields = ("college",)
    list_per_page = 30

    def get_queryset(self,request):
        from django.db.models import Q, BooleanField, ExpressionWrapper
        return super().get_queryset(request).select_related("college").defer("brochure","college__image").annotate(
            attached=ExpressionWrapper(Q(brochure__isnull=False),output_field=BooleanField()))

    @admin.display(boolean=True)
    def has_brochure(self,obj):
        return obj.attached
