from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import ListView, DetailView

from accounts.models import User
from complaints.models import Complaint
from complaints.services import record_status_change
from notifications.services import (
    notify_citizen_resolved, notify_director_go_ahead_requested,
    notify_hierarchy_cc, notify_supervisor_go_ahead_decision,
)
from .forms import SendToDirectorForm, DirectorDecisionForm, ApprovalDecisionForm
from .models import DirectorGoAheadRequest, ApprovalAction


class SupervisorRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    login_url = "accounts:login"

    def test_func(self):
        return self.request.user.role == User.Role.SUPERVISOR


class DirectorRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    login_url = "accounts:login"

    def test_func(self):
        return self.request.user.role == User.Role.DIRECTOR


def directors_for_division(division):
    return User.objects.filter(role=User.Role.DIRECTOR).filter(Q(division=division) | Q(division__isnull=True))


# ---------------------------------------------------------------- Supervisor

class SupervisorQueueView(SupervisorRequiredMixin, ListView):
    """
    Complaints needing Supervisor attention:
      - RECOMMENDATION_SUBMITTED / ON_HOLD -> need to (re)send to the Director
      - GO_AHEAD_GIVEN -> ready for the Supervisor's final approval
    """
    template_name = "approvals/supervisor_queue.html"
    context_object_name = "complaints"

    def get_queryset(self):
        qs = Complaint.objects.filter(
            status__in=[
                Complaint.Status.RECOMMENDATION_SUBMITTED,
                Complaint.Status.ON_HOLD,
                Complaint.Status.GO_AHEAD_GIVEN,
            ]
        ).select_related("category", "division", "assigned_officer")
        if self.request.user.division:
            qs = qs.filter(division=self.request.user.division)
        return qs


class SendToDirectorView(SupervisorRequiredMixin, DetailView):
    """Supervisor sends the complaint + recommendation to the Director for a go-ahead."""
    model = Complaint
    pk_url_kwarg = "pk"
    template_name = "approvals/send_to_director.html"
    context_object_name = "complaint"

    def get_queryset(self):
        return Complaint.objects.filter(
            status__in=[Complaint.Status.RECOMMENDATION_SUBMITTED, Complaint.Status.ON_HOLD]
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["form"] = kwargs.get("form") or SendToDirectorForm()
        context["latest_report"] = self.object.inspection_reports.first()
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = SendToDirectorForm(request.POST)
        if not form.is_valid():
            messages.error(request, "Please fix the highlighted field(s) below.")
            return self.render_to_response(self.get_context_data(form=form))

        report = self.object.inspection_reports.first()
        directors = list(directors_for_division(self.object.division))
        if not directors:
            messages.error(request, "No Director is currently configured for this division. Contact your System Administrator.")
            return self.render_to_response(self.get_context_data(form=form))

        go_ahead_request = DirectorGoAheadRequest.objects.create(
            complaint=self.object, sent_by=request.user,
            sent_notes=form.cleaned_data["sent_notes"],
        )
        go_ahead_request.cc_recipients.set(form.cleaned_data["cc_recipients"])

        for director in directors:
            notify_director_go_ahead_requested(self.object, director, report, request.user, form.cleaned_data["sent_notes"])
        if form.cleaned_data["cc_recipients"]:
            notify_hierarchy_cc(self.object, report, form.cleaned_data["cc_recipients"], request.user, form.cleaned_data["sent_notes"])

        record_status_change(
            self.object, Complaint.Status.AWAITING_DIRECTOR_GO_AHEAD, changed_by=request.user,
            notes=f"Sent to Director for go-ahead by {request.user}."
        )
        messages.success(request, f"{self.object.reference_number} sent to the Director for a go-ahead.")
        return redirect(reverse("approvals:supervisor_queue"))


class FinalApprovalView(SupervisorRequiredMixin, DetailView):
    """
    Supervisor's final approval - only reachable once the Director has given
    the go-ahead (enforced by the queryset below, not just hidden in the UI).
    """
    model = Complaint
    pk_url_kwarg = "pk"
    template_name = "approvals/final_approval.html"
    context_object_name = "complaint"

    def get_queryset(self):
        return Complaint.objects.filter(status=Complaint.Status.GO_AHEAD_GIVEN)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["form"] = kwargs.get("form") or ApprovalDecisionForm()
        context["latest_report"] = self.object.inspection_reports.first()
        context["go_ahead"] = self.object.go_ahead_requests.first()
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = ApprovalDecisionForm(request.POST)
        if not form.is_valid():
            messages.error(request, "Please fix the highlighted field(s) below.")
            return self.render_to_response(self.get_context_data(form=form))

        action = form.save(commit=False)
        action.complaint = self.object
        action.approver = request.user
        action.save()

        if action.decision == ApprovalAction.Decision.APPROVED:
            record_status_change(self.object, Complaint.Status.APPROVED, changed_by=request.user,
                                  notes="Supervisor approved the recommendation, per Director's go-ahead.")
            record_status_change(self.object, Complaint.Status.RESOLVED, changed_by=request.user,
                                  notes="Action taken per approved recommendation.")
            notify_citizen_resolved(self.object, citizen_message=action.citizen_message)
            messages.success(request, f"{self.object.reference_number} approved and marked resolved.")
        else:
            record_status_change(self.object, Complaint.Status.UNDER_REVIEW, changed_by=request.user,
                                  notes=f"Returned to Physical Planner: {action.comments or 'no comments provided'}")
            messages.info(request, f"{self.object.reference_number} returned to the Physical Planner.")

        return redirect(reverse("approvals:supervisor_queue"))


# ------------------------------------------------------------------ Director

class DirectorQueueView(DirectorRequiredMixin, ListView):
    template_name = "approvals/director_queue.html"
    context_object_name = "requests"

    def get_queryset(self):
        qs = DirectorGoAheadRequest.objects.filter(
            decision=DirectorGoAheadRequest.Decision.PENDING
        ).select_related("complaint", "complaint__category", "complaint__division", "sent_by")
        if self.request.user.division:
            qs = qs.filter(complaint__division=self.request.user.division)
        return qs


class DirectorDecisionView(DirectorRequiredMixin, DetailView):
    model = DirectorGoAheadRequest
    pk_url_kwarg = "pk"
    template_name = "approvals/director_decision.html"
    context_object_name = "go_ahead_request"

    def get_queryset(self):
        return DirectorGoAheadRequest.objects.filter(decision=DirectorGoAheadRequest.Decision.PENDING)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["form"] = kwargs.get("form") or DirectorDecisionForm()
        context["latest_report"] = self.object.complaint.inspection_reports.first()
        return context

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = DirectorDecisionForm(request.POST, instance=self.object)
        if not form.is_valid():
            messages.error(request, "Please fix the highlighted field(s) below.")
            return self.render_to_response(self.get_context_data(form=form))

        from django.utils import timezone
        go_ahead_request = form.save(commit=False)
        go_ahead_request.decided_by = request.user
        go_ahead_request.decided_at = timezone.now()
        go_ahead_request.save()

        complaint = go_ahead_request.complaint
        supervisor = go_ahead_request.sent_by

        if go_ahead_request.decision == DirectorGoAheadRequest.Decision.GO_AHEAD:
            record_status_change(complaint, Complaint.Status.GO_AHEAD_GIVEN, changed_by=request.user,
                                  notes="Director gave the go-ahead.")
            messages.success(request, f"Go-ahead given for {complaint.reference_number}.")
        else:
            record_status_change(complaint, Complaint.Status.ON_HOLD, changed_by=request.user,
                                  notes=f"Director put on hold: {go_ahead_request.decision_comments}")
            messages.info(request, f"{complaint.reference_number} put on hold.")

        notify_supervisor_go_ahead_decision(complaint, supervisor, go_ahead_request)
        return redirect(reverse("approvals:director_queue"))
