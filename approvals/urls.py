from django.urls import path
from . import views

app_name = "approvals"

urlpatterns = [
    # Supervisor
    path("supervisor/queue/", views.SupervisorQueueView.as_view(), name="supervisor_queue"),
    path("supervisor/send-to-director/<int:pk>/", views.SendToDirectorView.as_view(), name="send_to_director"),
    path("supervisor/approve/<int:pk>/", views.FinalApprovalView.as_view(), name="final_approval"),
    # Director
    path("director/queue/", views.DirectorQueueView.as_view(), name="director_queue"),
    path("director/decide/<int:pk>/", views.DirectorDecisionView.as_view(), name="director_decision"),
]
