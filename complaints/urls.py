from django.urls import path
from . import views

app_name = "complaints"

urlpatterns = [
    path("", views.LandingPageView.as_view(), name="landing"),
    path("report/", views.ReportComplaintView.as_view(), name="report"),
    path("confirmation/<str:reference_number>/", views.ConfirmationView.as_view(), name="confirmation"),
    path("track/", views.track_complaint, name="track"),
]
