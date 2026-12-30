from django.conf import settings
from django.contrib import admin
from django.contrib.staticfiles.views import serve
from django.urls import path
from admissions import views

urlpatterns = [
    path("", views.home, name="home"),
    path("api/enquiries/", views.enquiries, name="enquiries"),
]

if settings.ENVIRONMENT == "preview":
    urlpatterns += [path("static/<path:path>", serve, {"insecure": True})]
else:
    from admissions import catalog
    urlpatterns += [
        path("college-photo/<slug:code>/", catalog.photo, name="college-photo"),
        path("brochure/<str:token>/", catalog.brochure, name="brochure"),
        path("admin/", admin.site.urls),
    ]
