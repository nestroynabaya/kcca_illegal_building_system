from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.views.generic import TemplateView, FormView

from .forms import ComplaintForm, ComplaintAttachmentForm, ComplaintTrackingForm
from .models import Complaint, Attachment
from .services import find_possible_duplicate, record_status_change, auto_assign_to_division_planner, get_default_category
from notifications.services import notify_complaint_submitted, notify_planner_assigned


class LandingPageView(TemplateView):
    template_name = "complaints/landing.html"


class ReportComplaintView(FormView):
    """
    Citizen complaint submission - inline, field-specific errors on invalid
    input. Two forms are validated together: the complaint details form and
    the (now mandatory) formal-letter upload form.
    """
    template_name = "complaints/complaint_form.html"
    form_class = ComplaintForm

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["attachment_form"] = kwargs.get("attachment_form") or ComplaintAttachmentForm()
        return context

    def post(self, request, *args, **kwargs):
        form = self.get_form()
        attachment_form = ComplaintAttachmentForm(request.POST, request.FILES)

        if form.is_valid() and attachment_form.is_valid():
            return self.forms_valid(form, attachment_form)

        messages.error(request, "Please fix the highlighted field(s) below and resubmit.")
        return self.render_to_response(self.get_context_data(form=form, attachment_form=attachment_form))

    def forms_valid(self, form, attachment_form):
        default_category = get_default_category()

        possible_duplicate = find_possible_duplicate(
            category=default_category,
            division=form.cleaned_data["division"],
            location_description=form.cleaned_data["location_description"],
        )

        complaint = form.save(commit=False)
        complaint.category = default_category
        if possible_duplicate:
            messages.info(
                self.request,
                f"Heads up: we found a similar, still-open report at this location "
                f"(reference {possible_duplicate.reference_number}). We've still logged your "
                f"report separately so your details aren't lost, and both will be reviewed together."
            )
        complaint.save()

        Attachment.objects.create(
            complaint=complaint, file=attachment_form.cleaned_data["letter"],
            attachment_type=Attachment.AttachmentType.FORMAL_LETTER,
        )

        record_status_change(complaint, Complaint.Status.SUBMITTED, notes="Citizen submitted complaint via web application.")
        notify_complaint_submitted(complaint)

        planner = auto_assign_to_division_planner(complaint)
        if planner:
            notify_planner_assigned(complaint, planner)

        return redirect(reverse("complaints:confirmation", kwargs={"reference_number": complaint.reference_number}))


class ConfirmationView(TemplateView):
    template_name = "complaints/confirmation.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["complaint"] = get_object_or_404(Complaint, reference_number=kwargs["reference_number"])
        return context


def track_complaint(request):
    """
    Public status lookup by reference number - no login required. When
    resolved, also shows the Supervisor's optional message explaining how it
    was resolved.
    """
    complaint = None
    resolution_message = None
    form = ComplaintTrackingForm(request.GET or None)
    if request.GET and form.is_valid():
        ref = form.cleaned_data["reference_number"].strip().upper()
        try:
            complaint = Complaint.objects.get(reference_number=ref)
            if complaint.status in (Complaint.Status.RESOLVED, Complaint.Status.CLOSED):
                approved_action = complaint.approval_actions.filter(decision="approved").order_by("-decided_at").first()
                if approved_action and approved_action.citizen_message:
                    resolution_message = approved_action.citizen_message
        except Complaint.DoesNotExist:
            messages.error(request, f"No complaint found with reference number \u201c{ref}\u201d. "
                                     f"Please double-check and try again.")
    return render(request, "complaints/track.html", {
        "form": form, "complaint": complaint, "resolution_message": resolution_message,
    })
