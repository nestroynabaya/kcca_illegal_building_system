from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView
from complaints.models import Complaint


class StaffDashboardView(LoginRequiredMixin, TemplateView):
    template_name = "dashboard/home.html"
    login_url = "accounts:login"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        qs = Complaint.objects.select_related("category", "division")

        if user.role == user.Role.PHYSICAL_PLANNER:
            qs = qs.filter(assigned_officer=user)
        elif user.role in (user.Role.SUPERVISOR, user.Role.DIRECTOR) and user.division:
            qs = qs.filter(division=user.division)
        # System Admin sees everything.

        context["complaints"] = qs[:50]
        context["total_open"] = qs.exclude(
            status__in=[Complaint.Status.RESOLVED, Complaint.Status.CLOSED]
        ).count()
        return context
