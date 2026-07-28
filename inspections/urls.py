from django.urls import path
from . import views

app_name = "inspections"

urlpatterns = [
    path("my-queue/", views.MyAssignedComplaintsView.as_view(), name="my_queue"),
    path("review/<int:pk>/", views.SubmitRecommendationView.as_view(), name="submit_recommendation"),
]
