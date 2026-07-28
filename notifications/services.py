"""
Thin wrapper around sending notifications. Logs to console (dev) via
Django's console email backend and saves a Notification record either way.
Swap send_sms's internals for a real gateway (e.g. Africa's Talking) when ready.
"""
import logging
from django.utils import timezone
from .models import Notification

logger = logging.getLogger(__name__)


def send_sms(complaint, phone_number, message):
    notification = Notification.objects.create(
        complaint=complaint, channel=Notification.Channel.SMS,
        recipient=phone_number, message=message,
    )
    try:
        # TODO: integrate a real SMS gateway (e.g. Africa's Talking) here.
        logger.info("[SMS to %s] %s", phone_number, message)
        notification.status = Notification.Status.SENT
        notification.sent_at = timezone.now()
    except Exception:
        notification.status = Notification.Status.FAILED
        logger.exception("Failed to send SMS for %s", complaint.reference_number)
    notification.save(update_fields=["status", "sent_at"])
    return notification


def send_email(complaint, email_address, subject, message):
    notification = Notification.objects.create(
        complaint=complaint, channel=Notification.Channel.EMAIL,
        recipient=email_address, message=message,
    )
    try:
        from django.core.mail import send_mail
        from django.conf import settings as dj_settings
        send_mail(subject, message, dj_settings.DEFAULT_FROM_EMAIL, [email_address], fail_silently=False)
        notification.status = Notification.Status.SENT
        notification.sent_at = timezone.now()
    except Exception:
        notification.status = Notification.Status.FAILED
        logger.exception("Failed to send email for %s", complaint.reference_number)
    notification.save(update_fields=["status", "sent_at"])
    return notification


def notify_complaint_submitted(complaint):
    message = (
        f"Thank you for your report to KCCA Physical Planning. "
        f"Your reference number is {complaint.reference_number}. "
        f"You can track its status anytime at the Illegal Building Complaint System tracking page."
    )
    if complaint.citizen_phone:
        send_sms(complaint, complaint.citizen_phone, message)
    if complaint.citizen_email:
        send_email(complaint, complaint.citizen_email, "Your Illegal Building Complaint System reference", message)


def notify_planner_assigned(complaint, planner):
    message = (
        f"New complaint {complaint.reference_number} ({complaint.category}) has been assigned to you "
        f"in {complaint.division}. Please review and submit your recommendation."
    )
    if planner.phone_number:
        send_sms(complaint, planner.phone_number, message)
    if planner.email:
        send_email(complaint, planner.email, f"New complaint assigned: {complaint.reference_number}", message)


def notify_supervisor_recommendation_ready(complaint, supervisor):
    message = (
        f"Complaint {complaint.reference_number} has a recommendation from "
        f"{complaint.assigned_officer} ready for your review."
    )
    if supervisor.phone_number:
        send_sms(complaint, supervisor.phone_number, message)
    if supervisor.email:
        send_email(complaint, supervisor.email, f"Recommendation ready for review: {complaint.reference_number}", message)


def notify_director_go_ahead_requested(complaint, director, report, sender, notes=""):
    message = (
        f"Complaint {complaint.reference_number} ({complaint.category}) needs your go-ahead before the "
        f"Supervisor can approve it.\n\n"
        f"Location: {complaint.location_description}\n"
        f"Physical Planner's recommendation: {report.get_recommendation_display()}\n"
        f"Findings: {report.findings}\n\n"
        f"Sent by: {sender}\n"
        f"Note: {notes or '-'}"
    )
    if director.phone_number:
        send_sms(complaint, director.phone_number, message)
    if director.email:
        send_email(complaint, director.email, f"Go-ahead needed: {complaint.reference_number}", message)


def notify_hierarchy_cc(complaint, report, recipients, sender, notes=""):
    """FYI-only email to Manager/Deputy Director-style contacts - no action required from them."""
    subject = f"For your information: {complaint.reference_number} ({complaint.category})"
    message = (
        f"Complaint {complaint.reference_number} has been sent to the Director for a go-ahead by {sender}.\n\n"
        f"Category: {complaint.category}\n"
        f"Division: {complaint.division}\n"
        f"Location: {complaint.location_description}\n"
        f"Physical Planner's recommendation: {report.get_recommendation_display()}\n"
        f"Note: {notes or '-'}\n\n"
        f"No action is required from you."
    )
    return [send_email(complaint, r.email, subject, message) for r in recipients]


def notify_supervisor_go_ahead_decision(complaint, supervisor, go_ahead_request):
    if go_ahead_request.decision == go_ahead_request.Decision.GO_AHEAD:
        message = f"The Director has given the go-ahead on {complaint.reference_number}. You may now approve it."
    else:
        message = (
            f"The Director has put {complaint.reference_number} on hold. "
            f"Comments: {go_ahead_request.decision_comments or '-'}"
        )
    if supervisor.phone_number:
        send_sms(complaint, supervisor.phone_number, message)
    if supervisor.email:
        send_email(complaint, supervisor.email, f"Director's decision on {complaint.reference_number}", message)


def notify_citizen_resolved(complaint, citizen_message=""):
    message = (
        f"Update on your report {complaint.reference_number}: a decision has been made and action has "
        f"been taken. Thank you for helping keep Kampala's developments compliant."
    )
    if citizen_message:
        message += f"\n\nHow it was resolved: {citizen_message}"
    if complaint.citizen_phone:
        send_sms(complaint, complaint.citizen_phone, message)
    if complaint.citizen_email:
        send_email(complaint, complaint.citizen_email, f"Update on your report {complaint.reference_number}", message)
