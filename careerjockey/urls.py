from django.contrib import admin
from django.urls import path
from admissions import views

urlpatterns = [
    path("", views.home, name="home"),
    path("api/enquiries/", views.enquiries, name="enquiries"),
    path("admin/", admin.site.urls),
]
