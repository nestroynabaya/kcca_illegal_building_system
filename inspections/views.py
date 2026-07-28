from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import ListView, DetailView

from accounts.models import User
from complaints.models import Complaint
from complaints.services import record_status_change
from notifications.services import notify_supervisor_recommendation_ready
from .forms import InspectionReportForm


class PlannerRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    login_url = "accounts:login"

    def test_func(self):
        return self.request.user.role == User.Role.PHYSICAL_PLANNER


def supervisors_for_division(division):
    return User.objects.filter(role=User.Role.SUPERVISOR).filter(Q(division=division) | Q(division__isnull=True))


class MyAssignedComplaintsView(PlannerRequiredMixin, ListView):
    template_name = "inspections/my_queue.html"
    context_object_name = "complaints"

    def get_queryset(self):
        return Complaint.objects.filter(
            assigned_officer=self.request.user,
            status__in=[Complaint.Status.ASSIGNED, Complaint.Status.UNDER_REVIEW],
        ).select_related("category", "division")


class SubmitRecommendationView(PlannerRequiredMixin, DetailView):
    model = Complaint
    pk_url_kwarg = "pk"
    template_name = "inspections/submit_recommendation.html"
    context_object_name = "complaint"

    def get_queryset(self):
        return Complaint.objects.filter(assigned_officer=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["form"] = kwargs.get("form") or InspectionReportForm()
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = InspectionReportForm(request.POST)
        if not form.is_valid():
            messages.error(request, "Please fix the highlighted field(s) below.")
            return self.render_to_response(self.get_context_data(form=form))

        if self.object.status == Complaint.Status.ASSIGNED:
            record_status_change(self.object, Complaint.Status.UNDER_REVIEW, changed_by=request.user,
                                  notes="Physical Planner began review.")

        report = form.save(commit=False)
        report.complaint = self.object
        report.officer = request.user
        report.save()

        record_status_change(
            self.object, Complaint.Status.RECOMMENDATION_SUBMITTED, changed_by=request.user,
            notes=f"Recommendation submitted: {report.get_recommendation_display()}"
        )

        for supervisor in supervisors_for_division(self.object.division):
            notify_supervisor_recommendation_ready(self.object, supervisor)

        messages.success(request, f"Your recommendation for {self.object.reference_number} has been sent to the Supervisor.")
        return redirect(reverse("inspections:my_queue"))
