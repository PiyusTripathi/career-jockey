from django.core import signing
from django.db.models import Prefetch, BooleanField, ExpressionWrapper, Q
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.cache import patch_cache_control
from django.views.decorators.http import require_safe
from django.urls import reverse
from .models import College, Programme


def available():
    return Programme.objects.filter(published=True, college__published=True)


def catalogue():
    courses = Programme.objects.filter(published=True).defer("brochure").annotate(
        has_pdf=ExpressionWrapper(Q(brochure__isnull=False), output_field=BooleanField())).order_by("pk")
    schools = College.objects.filter(published=True).defer("image").annotate(
        has_photo=ExpressionWrapper(Q(image__isnull=False),output_field=BooleanField())
    ).prefetch_related(Prefetch("programmes",queryset=courses,to_attr="items")).order_by("pk")
    for school in schools:
        if not school.items:
            continue
        photo = school.original_image
        if school.has_photo:
            photo = reverse("college-photo",args=[school.code])+"?v="+str(int(school.updated.timestamp()*1000000))
        yield {"id":school.code,"name":school.name,"city":school.city,"image":photo,
               "keywords":school.keywords,"programmes":[
                   dict(id=p.code, title=p.title,stream=p.stream,mode=p.mode,duration=p.duration,
                        about=p.about,keywords=p.keywords,source=p.source,fees=p.fees,
                        eligibility=p.eligibility,brochure=p.has_pdf) for p in school.items]}


@require_safe
def photo(request, code):
    item = get_object_or_404(College.objects.only("image"), code=code, published=True, image__isnull=False)
    response = HttpResponse(bytes(item.image),content_type="image/webp")
    patch_cache_control(response, public=True, max_age=3600)
    return response


def brochure_url(code):
    token = signing.dumps(code, salt="course-pdf")
    return reverse("brochure",args=[token])


@require_safe
def brochure(request, token):
    try:
        code = signing.loads(token, salt="course-pdf", max_age=900)
    except signing.BadSignature:
        raise Http404
    item = get_object_or_404(available().only("brochure"), code=code, brochure__isnull=False)
    response = HttpResponse(bytes(item.brochure),content_type="application/pdf")
    response["Content-Disposition"] = 'attachment; filename="course-brochure.pdf"'
    response["Cache-Control"] = "private, no-store"
    return response
